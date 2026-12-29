// Comments with likes, replies, and copy
import { useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../api/client";
import { usePaginatedList } from "../hooks/usePaginatedList";
import { useAuth } from "../context/AuthContext";
import Avatar from "./Avatar";

function timeAgo(d) {
  const s = (Date.now() - new Date(d)) / 1000;
  if (s < 60) return "just now";
  if (s < 3600) return `${Math.floor(s/60)}m`;
  if (s < 86400) return `${Math.floor(s/3600)}h`;
  return `${Math.floor(s/86400)}d`;
}

function CommentLikeBtn({ commentId, initialLiked, initialCount }) {
  const [liked, setLiked]   = useState(Boolean(initialLiked));
  const [count, setCount]   = useState(initialCount || 0);
  const [busy, setBusy]     = useState(false);

  async function toggle() {
    if (busy) return;
    setBusy(true);
    try {
      if (liked) {
        await api(`/comments/${commentId}/like/`, { method: "DELETE" });
        setLiked(false); setCount(c => c - 1);
      } else {
        await api(`/comments/${commentId}/like/`, { method: "POST" });
        setLiked(true); setCount(c => c + 1);
      }
    } catch { /* ignore */ } finally { setBusy(false); }
  }

  return (
    <button onClick={toggle} className={`ml-auto flex items-center gap-0.5 text-xs font-medium ${liked ? "text-red-500" : "text-gray-400 hover:text-red-400"}`}>
      {liked ? "❤️" : "🤍"} {count > 0 && count}
    </button>
  );
}

function ReplyBox({ postId, parentId, parentUsername, onDone }) {
  const { user } = useAuth();
  const [content, setContent] = useState(`@${parentUsername} `);
  const [submitting, setSubmitting] = useState(false);

  async function submit(e) {
    e.preventDefault();
    if (!content.trim()) return;
    setSubmitting(true);
    try {
      await api(`/posts/${postId}/comments/`, { method: "POST", json: { content: content.trim(), parent_id: parentId } });
      onDone();
    } finally { setSubmitting(false); }
  }

  return (
    <form onSubmit={submit} className="mt-2 flex items-center gap-2">
      <Avatar user={user} className="h-6 w-6 flex-shrink-0" />
      <input value={content} onChange={e => setContent(e.target.value)} autoFocus
        className="flex-1 rounded-full border border-gray-200 bg-gray-50 px-3 py-1 text-xs outline-none focus:border-pink-400" />
      <button type="submit" disabled={submitting} className="text-xs font-semibold text-pink-500 disabled:text-gray-300">Reply</button>
      <button type="button" onClick={onDone} className="text-xs text-gray-400">✕</button>
    </form>
  );
}

function CommentItem({ comment, postId, onReload }) {
  const [showReply, setShowReply]       = useState(false);
  const [showAllReplies, setShowAllReplies] = useState(false);
  const [allReplies, setAllReplies]     = useState(null);
  const [loadingReplies, setLoadingReplies] = useState(false);
  const [copied, setCopied]             = useState(false);

  async function loadReplies() {
    setLoadingReplies(true);
    try {
      const data = await api(`/comments/${comment.id}/replies/`);
      setAllReplies(data.results || data);
      setShowAllReplies(true);
    } finally { setLoadingReplies(false); }
  }

  function copyComment() {
    navigator.clipboard.writeText(comment.content);
    setCopied(true);
    setTimeout(() => setCopied(false), 1500);
  }

  const displayReplies = showAllReplies ? (allReplies || comment.replies) : comment.replies;

  return (
    <li className="text-sm">
      <div className="flex items-start gap-2">
        <Link to={`/users/${comment.author.id}`} className="flex-shrink-0 mt-0.5">
          <Avatar user={comment.author} className="h-7 w-7" />
        </Link>
        <div className="flex-1 rounded-2xl bg-gray-50 px-3 py-2">
          <div className="flex items-center gap-2">
            <Link to={`/users/${comment.author.id}`} className="font-semibold text-gray-800 hover:underline text-xs">{comment.author.username}</Link>
            <span className="text-xs text-gray-300">{timeAgo(comment.created_at)}</span>
            {/* Copy button */}
            <button onClick={copyComment} className="ml-auto text-xs text-gray-300 hover:text-gray-500" title="Copy">
              {copied ? "✅" : "📋"}
            </button>
          </div>
          <p className="text-gray-700 mt-0.5">{comment.content}</p>
          <div className="mt-1 flex items-center gap-3">
            <button onClick={() => setShowReply(v => !v)} className="text-xs text-gray-400 hover:text-pink-500 font-medium">Reply</button>
            <CommentLikeBtn commentId={comment.id} initialLiked={comment.liked_by_me} initialCount={comment.like_count} />
          </div>
        </div>
      </div>

      {showReply && (
        <div className="ml-9 mt-1">
          <ReplyBox postId={postId} parentId={comment.id} parentUsername={comment.author.username}
            onDone={() => { setShowReply(false); onReload(); }} />
        </div>
      )}

      {displayReplies?.length > 0 && (
        <ul className="ml-9 mt-1.5 space-y-1.5">
          {displayReplies.map(reply => (
            <li key={reply.id} className="flex items-start gap-2">
              <Link to={`/users/${reply.author.id}`} className="flex-shrink-0 mt-0.5">
                <Avatar user={reply.author} className="h-6 w-6" />
              </Link>
              <div className="flex-1 rounded-2xl bg-pink-50 px-3 py-1.5">
                <div className="flex items-center gap-2">
                  <Link to={`/users/${reply.author.id}`} className="font-semibold text-gray-800 text-xs hover:underline">{reply.author.username}</Link>
                  <span className="text-xs text-gray-300">{timeAgo(reply.created_at)}</span>
                  <CommentLikeBtn commentId={reply.id} initialLiked={reply.liked_by_me} initialCount={reply.like_count} />
                </div>
                <p className="text-gray-700 text-xs mt-0.5">{reply.content}</p>
              </div>
            </li>
          ))}
        </ul>
      )}

      {!showAllReplies && comment.replies_count > 2 && (
        <button onClick={loadReplies} disabled={loadingReplies}
          className="ml-9 mt-1 text-xs font-medium text-pink-500 hover:text-pink-600">
          {loadingReplies ? "Loading…" : `View all ${comment.replies_count} replies`}
        </button>
      )}
    </li>
  );
}

export default function CommentSection({ postId }) {
  const { user } = useAuth();
  const comments = usePaginatedList(`/posts/${postId}/comments/`);
  const [content, setContent]   = useState("");
  const [submitting, setSubmitting] = useState(false);

  async function submit(e) {
    e.preventDefault();
    if (!content.trim()) return;
    setSubmitting(true);
    try {
      await api(`/posts/${postId}/comments/`, { method: "POST", json: { content: content.trim() } });
      setContent("");
      comments.reload();
    } finally { setSubmitting(false); }
  }

  return (
    <div className="border-t border-gray-100 px-4 pb-4 pt-3">
      <form onSubmit={submit} className="mb-3 flex items-center gap-2">
        <Avatar user={user} className="h-7 w-7 flex-shrink-0" />
        <input value={content} onChange={e => setContent(e.target.value)} placeholder="Add a comment…"
          className="flex-1 rounded-full border border-gray-200 bg-gray-50 px-4 py-1.5 text-sm outline-none focus:border-pink-400 focus:bg-white transition-colors" />
        <button type="submit" disabled={!content.trim() || submitting}
          className="text-sm font-semibold text-pink-500 disabled:text-gray-300">Post</button>
      </form>

      <ul className="space-y-3">
        {comments.items.map(c => (
          <CommentItem key={c.id} comment={c} postId={postId} onReload={comments.reload} />
        ))}
      </ul>

      {comments.loading && <p className="mt-2 text-center text-xs text-gray-400">Loading…</p>}
      {!comments.loading && comments.hasMore && (
        <button onClick={comments.loadMore} className="mt-2 text-xs font-medium text-pink-500">Load more</button>
      )}
    </div>
  );
}
