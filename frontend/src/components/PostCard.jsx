// PostCard — multiple images, pin indicator, views counter, comment likes, share, report
import { useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../api/client";
import Avatar from "./Avatar";
import CommentSection from "./CommentSection";
import LikeButton from "./LikeButton";
import SaveButton from "./SaveButton";

function DotsIcon() {
  return (
    <svg viewBox="0 0 24 24" className="h-5 w-5" fill="currentColor">
      <circle cx="5" cy="12" r="1.5" />
      <circle cx="12" cy="12" r="1.5" />
      <circle cx="19" cy="12" r="1.5" />
    </svg>
  );
}
function CommentIcon() {
  return (
    <svg viewBox="0 0 24 24" className="h-5 w-5" fill="none" stroke="currentColor" strokeWidth={1.8}>
      <path strokeLinecap="round" strokeLinejoin="round" d="M8 12h.01M12 12h.01M16 12h.01M21 12c0 4.418-4.03 8-9 8a9.863 9.863 0 01-4.255-.949L3 20l1.395-3.72C3.512 15.042 3 13.574 3 12c0-4.418 4.03-8 9-8s9 3.582 9 8z" />
    </svg>
  );
}
function ShareIcon() {
  return (
    <svg viewBox="0 0 24 24" className="h-5 w-5" fill="none" stroke="currentColor" strokeWidth={1.8}>
      <path strokeLinecap="round" strokeLinejoin="round" d="M8.684 13.342C8.886 12.938 9 12.482 9 12c0-.482-.114-.938-.316-1.342m0 2.684a3 3 0 110-2.684m0 2.684l6.632 3.316m-6.632-6l6.632-3.316m0 0a3 3 0 105.367-2.684 3 3 0 00-5.367 2.684zm0 9.316a3 3 0 105.368 2.684 3 3 0 00-5.368-2.684z" />
    </svg>
  );
}
function EyeIcon() {
  return (
    <svg viewBox="0 0 24 24" className="h-4 w-4" fill="none" stroke="currentColor" strokeWidth={1.5}>
      <path strokeLinecap="round" strokeLinejoin="round" d="M15 12a3 3 0 11-6 0 3 3 0 016 0z" />
      <path strokeLinecap="round" strokeLinejoin="round" d="M2.458 12C3.732 7.943 7.523 5 12 5c4.478 0 8.268 2.943 9.542 7-1.274 4.057-5.064 7-9.542 7-4.477 0-8.268-2.943-9.542-7z" />
    </svg>
  );
}

function timeAgo(d) {
  const s = (Date.now() - new Date(d)) / 1000;
  if (s < 60) return "just now";
  if (s < 3600) return `${Math.floor(s / 60)}m`;
  if (s < 86400) return `${Math.floor(s / 3600)}h`;
  if (s < 604800) return `${Math.floor(s / 86400)}d`;
  return new Date(d).toLocaleDateString();
}

function CaptionText({ text }) {
  if (!text) return null;
  return (
    <>
      {text.split(/(#\w+|@\w+)/g).map((p, i) => {
        if (p.startsWith("#"))
          return (
            <Link key={i} to={`/hashtag/${p.slice(1)}`} className="font-medium text-pink-500 hover:underline">
              {p}
            </Link>
          );
        if (p.startsWith("@"))
          return <span key={i} className="font-medium text-blue-500">{p}</span>;
        return <span key={i}>{p}</span>;
      })}
    </>
  );
}

function ImageCarousel({ images, imageUrl }) {
  const [current, setCurrent] = useState(0);
  const list =
    images && images.length > 0
      ? images
      : imageUrl
      ? [{ url: imageUrl }]
      : [];
  if (list.length === 0) return null;
  if (list.length === 1)
    return (
      <img
        src={list[0].url}
        alt="Post"
        className="max-h-[560px] w-full bg-gray-100 object-cover"
        loading="lazy"
      />
    );
  return (
    <div className="relative">
      <img
        src={list[current].url}
        alt={`Image ${current + 1}`}
        className="max-h-[560px] w-full bg-gray-100 object-cover"
        loading="lazy"
      />
      {current > 0 && (
        <button
          onClick={() => setCurrent((c) => c - 1)}
          className="absolute left-2 top-1/2 -translate-y-1/2 rounded-full bg-black/50 p-2 text-white hover:bg-black/70"
        >
          ‹
        </button>
      )}
      {current < list.length - 1 && (
        <button
          onClick={() => setCurrent((c) => c + 1)}
          className="absolute right-2 top-1/2 -translate-y-1/2 rounded-full bg-black/50 p-2 text-white hover:bg-black/70"
        >
          ›
        </button>
      )}
      <div className="absolute bottom-2 left-1/2 flex -translate-x-1/2 gap-1">
        {list.map((_, i) => (
          <button
            key={i}
            onClick={() => setCurrent(i)}
            className={`h-1.5 rounded-full transition-all ${
              i === current ? "w-3 bg-white" : "w-1.5 bg-white/50"
            }`}
          />
        ))}
      </div>
      <span className="absolute right-3 top-3 rounded-full bg-black/50 px-2 py-0.5 text-xs font-medium text-white">
        {current + 1}/{list.length}
      </span>
    </div>
  );
}

function ReportModal({ postId, onClose }) {
  const reasons = ["spam", "hate", "violence", "nudity", "harassment", "other"];
  const [reason, setReason]       = useState("spam");
  const [details, setDetails]     = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [done, setDone]           = useState(false);

  async function submit(e) {
    e.preventDefault();
    setSubmitting(true);
    try {
      await api(`/posts/${postId}/report/`, { method: "POST", json: { reason, details } });
      setDone(true);
      setTimeout(onClose, 1500);
    } catch {
      alert("Could not submit report.");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 px-4">
      <div className="card w-full max-w-sm p-5">
        {done ? (
          <div className="py-4 text-center">
            <div className="mb-2 text-3xl">✅</div>
            <p className="font-semibold text-green-600">Report submitted</p>
          </div>
        ) : (
          <form onSubmit={submit} className="space-y-4">
            <h3 className="font-bold text-gray-900">Report Post</h3>
            <div>
              <label className="mb-1.5 block text-xs font-semibold uppercase text-gray-500">
                Reason
              </label>
              <select
                value={reason}
                onChange={(e) => setReason(e.target.value)}
                className="input-field"
              >
                {reasons.map((r) => (
                  <option key={r} value={r}>
                    {r.charAt(0).toUpperCase() + r.slice(1)}
                  </option>
                ))}
              </select>
            </div>
            <textarea
              value={details}
              onChange={(e) => setDetails(e.target.value)}
              rows={2}
              placeholder="Additional details (optional)…"
              className="input-field resize-none"
            />
            <div className="flex gap-2">
              <button
                type="button"
                onClick={onClose}
                className="flex-1 rounded-xl border border-gray-200 py-2 text-sm font-semibold text-gray-600"
              >
                Cancel
              </button>
              <button
                type="submit"
                disabled={submitting}
                className="flex-1 rounded-xl bg-red-500 py-2 text-sm font-semibold text-white hover:bg-red-600 disabled:opacity-50"
              >
                {submitting ? "Sending…" : "Submit"}
              </button>
            </div>
          </form>
        )}
      </div>
    </div>
  );
}

export default function PostCard({ post, currentUser, onPostRemoved }) {
  const [caption, setCaption]         = useState(post.caption);
  const [editing, setEditing]         = useState(false);
  const [draft, setDraft]             = useState(post.caption);
  const [showComments, setShowComments] = useState(false);
  const [menuOpen, setMenuOpen]       = useState(false);
  const [saving, setSaving]           = useState(false);
  const [showReport, setShowReport]   = useState(false);
  const [copied, setCopied]           = useState(false);
  const [pinned, setPinned]           = useState(Boolean(post.is_pinned));

  const isOwner = currentUser && post.author.id === currentUser.id;

  async function saveCaption() {
    setSaving(true);
    try {
      await api(`/posts/${post.id}/`, { method: "PATCH", json: { caption: draft } });
      setCaption(draft);
      setEditing(false);
    } catch {
      alert("Could not update.");
    } finally {
      setSaving(false);
    }
  }

  async function deletePost() {
    if (!window.confirm("Delete this post?")) return;
    setMenuOpen(false);
    try {
      await api(`/posts/${post.id}/`, { method: "DELETE" });
      onPostRemoved(post.id);
    } catch {
      alert("Could not delete.");
    }
  }

  async function togglePin() {
    setMenuOpen(false);
    try {
      if (pinned) {
        await api(`/posts/${post.id}/pin/`, { method: "DELETE" });
        setPinned(false);
      } else {
        await api(`/posts/${post.id}/pin/`, { method: "POST" });
        setPinned(true);
      }
    } catch {
      alert("Could not update pin.");
    }
  }

  function sharePost() {
    const url = `${window.location.origin}/post/${post.id}`;
    navigator.clipboard.writeText(url).then(() => {
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    });
    setMenuOpen(false);
  }

  function copyCaption() {
    if (caption) {
      navigator.clipboard.writeText(caption);
      setMenuOpen(false);
      alert("Caption copied!");
    }
  }

  return (
    <article className="card mb-4 overflow-hidden">
      {/* Pin banner */}
      {pinned && (
        <div className="flex items-center gap-1.5 bg-yellow-50 px-4 py-1.5 text-xs font-medium text-yellow-700 border-b border-yellow-100">
          📌 Pinned post
        </div>
      )}

      {/* Header */}
      <div className="flex items-center gap-3 px-4 py-3">
        <Link to={`/users/${post.author.id}`}>
          <div className="relative">
            <Avatar user={post.author} className="h-10 w-10" ring />
            {post.author.is_online && (
              <span className="absolute bottom-0 right-0 h-2.5 w-2.5 rounded-full border-2 border-white bg-green-400" />
            )}
          </div>
        </Link>
        <div className="min-w-0 flex-1">
          <Link
            to={`/users/${post.author.id}`}
            className="block font-semibold text-sm text-gray-900 hover:underline"
          >
            {post.author.username}
          </Link>
          <p className="text-xs text-gray-400">{timeAgo(post.created_at)}</p>
        </div>

        {/* Options menu */}
        <div className="relative">
          <button
            type="button"
            onClick={() => setMenuOpen((o) => !o)}
            className="rounded-full p-1 text-gray-400 hover:bg-gray-100 hover:text-gray-600"
          >
            <DotsIcon />
          </button>
          {menuOpen && (
            <div className="absolute right-0 mt-1 w-44 card z-10 overflow-hidden shadow-lg">
              {isOwner ? (
                <>
                  <button
                    type="button"
                    onClick={() => { setDraft(caption); setEditing(true); setMenuOpen(false); }}
                    className="w-full px-4 py-2.5 text-left text-sm text-gray-700 hover:bg-gray-50"
                  >
                    ✏️ Edit caption
                  </button>
                  <button
                    type="button"
                    onClick={togglePin}
                    className="w-full px-4 py-2.5 text-left text-sm text-gray-700 hover:bg-gray-50"
                  >
                    {pinned ? "📌 Unpin post" : "📌 Pin to profile"}
                  </button>
                  <button
                    type="button"
                    onClick={deletePost}
                    className="w-full px-4 py-2.5 text-left text-sm text-red-600 hover:bg-red-50"
                  >
                    🗑️ Delete post
                  </button>
                </>
              ) : (
                <button
                  type="button"
                  onClick={() => { setShowReport(true); setMenuOpen(false); }}
                  className="w-full px-4 py-2.5 text-left text-sm text-red-600 hover:bg-red-50"
                >
                  🚩 Report post
                </button>
              )}
              {caption && (
                <button
                  type="button"
                  onClick={copyCaption}
                  className="w-full px-4 py-2.5 text-left text-sm text-gray-700 hover:bg-gray-50"
                >
                  📋 Copy caption
                </button>
              )}
              <button
                type="button"
                onClick={sharePost}
                className="w-full px-4 py-2.5 text-left text-sm text-gray-700 hover:bg-gray-50"
              >
                🔗 {copied ? "Link copied!" : "Copy link"}
              </button>
            </div>
          )}
        </div>
      </div>

      {/* Images */}
      <ImageCarousel images={post.images} imageUrl={post.image_url} />

      {/* Caption */}
      {editing ? (
        <div className="px-4 pb-2 pt-3">
          <textarea
            value={draft}
            onChange={(e) => setDraft(e.target.value)}
            rows={3}
            autoFocus
            className="w-full resize-none rounded-xl border border-gray-200 px-3 py-2 text-sm focus:border-pink-400 focus:outline-none"
          />
          <div className="mt-2 flex gap-2">
            <button
              onClick={saveCaption}
              disabled={saving}
              className="btn-gradient rounded-lg px-3 py-1 text-xs font-semibold"
            >
              {saving ? "Saving…" : "Save"}
            </button>
            <button
              onClick={() => setEditing(false)}
              className="rounded-lg border border-gray-200 px-3 py-1 text-xs font-medium text-gray-600"
            >
              Cancel
            </button>
          </div>
        </div>
      ) : caption ? (
        <p className="px-4 pb-1 pt-3 text-sm leading-snug text-gray-800">
          <Link
            to={`/users/${post.author.id}`}
            className="mr-1 font-semibold hover:underline"
          >
            {post.author.username}
          </Link>
          <CaptionText text={caption} />
        </p>
      ) : null}

      {/* Hashtags */}
      {post.hashtags?.length > 0 && (
        <div className="flex flex-wrap gap-1 px-4 pb-2 pt-1">
          {post.hashtags.map((tag) => (
            <Link
              key={tag}
              to={`/hashtag/${tag}`}
              className="rounded-full bg-pink-50 px-2 py-0.5 text-xs font-medium text-pink-500 hover:bg-pink-100"
            >
              #{tag}
            </Link>
          ))}
        </div>
      )}

      {/* Views counter */}
      {post.views_count > 0 && (
        <div className="flex items-center gap-1 px-4 pb-1 text-xs text-gray-400">
          <EyeIcon />
          <span>{post.views_count} {post.views_count === 1 ? "view" : "views"}</span>
        </div>
      )}

      {/* Action bar */}
      <div className="flex items-center gap-1 border-t border-gray-50 px-3 py-1.5">
        <LikeButton postId={post.id} likedByMe={post.liked_by_me} likeCount={post.like_count} />
        <button
          type="button"
          onClick={() => setShowComments((v) => !v)}
          className="flex items-center gap-1.5 rounded-full px-2 py-1 text-sm font-semibold text-gray-500 hover:text-gray-700"
        >
          <CommentIcon />
          <span>{post.comments_count}</span>
        </button>
        <button
          type="button"
          onClick={sharePost}
          className={`flex items-center gap-1 rounded-full px-2 py-1 text-sm font-medium transition-colors ${
            copied ? "text-green-500" : "text-gray-400 hover:text-gray-700"
          }`}
        >
          <ShareIcon />
          {copied && <span className="text-xs">Copied!</span>}
        </button>
        <div className="flex-1" />
        <SaveButton postId={post.id} savedByMe={post.saved_by_me} />
      </div>

      {showComments && <CommentSection postId={post.id} />}
      {showReport && (
        <ReportModal postId={post.id} onClose={() => setShowReport(false)} />
      )}
    </article>
  );
}
