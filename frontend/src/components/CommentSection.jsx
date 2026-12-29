import { useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../api/client";
import { usePaginatedList } from "../hooks/usePaginatedList";
import { useAuth } from "../context/AuthContext";
import Avatar from "./Avatar";

function timeAgo(dateStr) {
  const diff = (Date.now() - new Date(dateStr)) / 1000;
  if (diff < 60) return "just now";
  if (diff < 3600) return `${Math.floor(diff / 60)}m`;
  if (diff < 86400) return `${Math.floor(diff / 3600)}h`;
  return `${Math.floor(diff / 86400)}d`;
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
      await api(`/posts/${postId}/comments/`, {
        method: "POST",
        json: { content: content.trim(), parent_id: parentId },
      });
      onDone();
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <form onSubmit={submit} className="mt-2 flex items-center gap-2">
      <Avatar user={user} className="h-6 w-6 flex-shrink-0" />
      <input
        value={content}
        onChange={e => setContent(e.target.value)}
        autoFocus
        className="flex-1 rounded-full border border-gray-200 bg-gray-50 px-3 py-1 text-xs outline-none focus:border-pink-400"
      />
      <button type="submit" disabled={submitting}
        className="text-xs font-semibold text-pink-500 disabled:text-gray-300">
        Reply
      </button>
      <button type="button" onClick={onDone} className="text-xs text-gray-400">Cancel</button>
    </form>
  );
}

function CommentItem({ comment, postId, onReload }) {
  const [showReplyBox, setShowReplyBox] = useState(false);
  const [showAllReplies, setShowAllReplies] = useState(false);
  const [allReplies, setAllReplies] = useState(null);
  const [loadingReplies, setLoadingReplies] = useState(false);

  async function loadReplies() {
    setLoadingReplies(true);
    try {
      const data = await api(`/comments/${comment.id}/replies/`);
      setAllReplies(data.results || data);
      setShowAllReplies(true);
    } finally {
      setLoadingReplies(false);
    }
  }

  const displayedReplies = showAllReplies ? (allReplies || comment.replies) : comment.replies;

  return (
    <li className="text-sm">
      <div className="flex items-start gap-2">
        <Link to={`/users/${comment.author.id}`} className="flex-shrink-0 mt-0.5">
          <Avatar user={comment.author} className="h-7 w-7" />
        </Link>
        <div className="flex-1 rounded-2xl bg-gray-50 px-3 py-2">
          <div className="flex items-center gap-2">
            <Link to={`/users/${comment.author.id}`} className="font-semibold text-gray-800 hover:underline text-xs">
              {comment.author.username}
            </Link>
            <span className="text-xs text-gray-300">{timeAgo(comment.created_at)}</span>
          </div>
          <p className="text-gray-700 mt-0.5">{comment.content}</p>
          <button type="button" onClick={() => setShowReplyBox(v => !v)}
            className="mt-1 text-xs text-gray-400 hover:text-pink-500 font-medium">
            Reply
          </button>
        </div>
      </div>

      {/* Reply box */}
      {showReplyBox && (
        <div className="ml-9 mt-1">
          <ReplyBox
            postId={postId}
            parentId={comment.id}
            parentUsername={comment.author.username}
            onDone={() => { setShowReplyBox(false); onReload(); }}
          />
        </div>
      )}

      {/* Inline replies (first 2) */}
      {displayedReplies && displayedReplies.length > 0 && (
        <ul className="ml-9 mt-1.5 space-y-1.5">
          {displayedReplies.map(reply => (
            <li key={reply.id} className="flex items-start gap-2">
              <Link to={`/users/${reply.author.id}`} className="flex-shrink-0 mt-0.5">
                <Avatar user={reply.author} className="h-6 w-6" />
              </Link>
              <div className="flex-1 rounded-2xl bg-pink-50 px-3 py-1.5">
                <div className="flex items-center gap-2">
                  <Link to={`/users/${reply.author.id}`} className="font-semibold text-gray-800 text-xs hover:underline">
                    {reply.author.username}
                  </Link>
                  <span className="text-xs text-gray-300">{timeAgo(reply.created_at)}</span>
                </div>
                <p className="text-gray-700 text-xs mt-0.5">{reply.content}</p>
              </div>
            </li>
          ))}
        </ul>
      )}

      {/* Load all replies button */}
      {!showAllReplies && comment.replies_count > 2 && (
        <button type="button" onClick={loadReplies} disabled={loadingReplies}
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
  const [content, setContent] = useState("");
  const [submitting, setSubmitting] = useState(false);

  async function submit(e) {
    e.preventDefault();
    if (!content.trim()) return;
    setSubmitting(true);
    try {
      await api(`/posts/${postId}/comments/`, {
        method: "POST",
        json: { content: content.trim() },
      });
      setContent("");
      comments.reload();
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="border-t border-gray-100 px-4 pb-4 pt-3">
      {/* New comment input */}
      <form onSubmit={submit} className="mb-3 flex items-center gap-2">
        <Avatar user={user} className="h-7 w-7 flex-shrink-0" />
        <input
          value={content}
          onChange={e => setContent(e.target.value)}
          placeholder="Add a comment…"
          className="flex-1 rounded-full border border-gray-200 bg-gray-50 px-4 py-1.5 text-sm outline-none focus:border-pink-400 focus:bg-white transition-colors"
        />
        <button type="submit" disabled={!content.trim() || submitting}
          className="text-sm font-semibold text-pink-500 disabled:text-gray-300 hover:text-pink-600">
          Post
        </button>
      </form>

      {/* Comments list */}
      <ul className="space-y-3">
        {comments.items.map(comment => (
          <CommentItem
            key={comment.id}
            comment={comment}
            postId={postId}
            onReload={comments.reload}
          />
        ))}
      </ul>

      {comments.loading && (
        <p className="mt-2 text-center text-xs text-gray-400">Loading…</p>
      )}
      {!comments.loading && comments.hasMore && (
        <button type="button" onClick={comments.loadMore}
          className="mt-2 text-xs font-medium text-pink-500 hover:text-pink-600">
          Load more comments
        </button>
      )}
    </div>
  );
}
