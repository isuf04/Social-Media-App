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
      <circle cx="5" cy="12" r="1.5" /><circle cx="12" cy="12" r="1.5" /><circle cx="19" cy="12" r="1.5" />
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

function timeAgo(dateStr) {
  const diff = (Date.now() - new Date(dateStr)) / 1000;
  if (diff < 60) return "just now";
  if (diff < 3600) return `${Math.floor(diff / 60)}m`;
  if (diff < 86400) return `${Math.floor(diff / 3600)}h`;
  if (diff < 604800) return `${Math.floor(diff / 86400)}d`;
  return new Date(dateStr).toLocaleDateString();
}

// Render caption with clickable #hashtags and @mentions
function CaptionText({ text }) {
  if (!text) return null;
  const parts = text.split(/(#\w+|@\w+)/g);
  return (
    <>
      {parts.map((part, i) => {
        if (part.startsWith("#")) {
          const tag = part.slice(1);
          return <Link key={i} to={`/hashtag/${tag}`} className="text-pink-500 font-medium hover:underline">{part}</Link>;
        }
        if (part.startsWith("@")) {
          return <span key={i} className="text-blue-500 font-medium">{part}</span>;
        }
        return <span key={i}>{part}</span>;
      })}
    </>
  );
}

export default function PostCard({ post, currentUser, onPostRemoved }) {
  const [caption, setCaption] = useState(post.caption);
  const [editing, setEditing] = useState(false);
  const [draft, setDraft] = useState(post.caption);
  const [showComments, setShowComments] = useState(false);
  const [menuOpen, setMenuOpen] = useState(false);
  const [saving, setSaving] = useState(false);

  const isOwner = currentUser && post.author.id === currentUser.id;

  async function saveCaption() {
    setSaving(true);
    try {
      await api(`/posts/${post.id}/`, { method: "PATCH", json: { caption: draft } });
      setCaption(draft);
      setEditing(false);
    } catch {
      alert("Could not update post.");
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
      alert("Could not delete post.");
    }
  }

  return (
    <article className="card mb-4 overflow-hidden">
      {/* Header */}
      <div className="flex items-center gap-3 px-4 py-3">
        <Link to={`/users/${post.author.id}`}>
          <Avatar user={post.author} className="h-10 w-10" ring />
        </Link>
        <div className="flex-1 min-w-0">
          <Link to={`/users/${post.author.id}`} className="block font-semibold text-sm text-gray-900 hover:underline">
            {post.author.username}
          </Link>
          <p className="text-xs text-gray-400">{timeAgo(post.created_at)}</p>
        </div>
        {isOwner && (
          <div className="relative">
            <button type="button" onClick={() => setMenuOpen(o => !o)}
              className="rounded-full p-1 text-gray-400 hover:text-gray-600 hover:bg-gray-100">
              <DotsIcon />
            </button>
            {menuOpen && (
              <div className="absolute right-0 mt-1 w-36 card shadow-lg overflow-hidden z-10">
                <button type="button" onClick={() => { setDraft(caption); setEditing(true); setMenuOpen(false); }}
                  className="w-full px-4 py-2 text-left text-sm text-gray-700 hover:bg-gray-50">
                  ✏️ Edit caption
                </button>
                <button type="button" onClick={deletePost}
                  className="w-full px-4 py-2 text-left text-sm text-red-600 hover:bg-red-50">
                  🗑️ Delete post
                </button>
              </div>
            )}
          </div>
        )}
      </div>

      {/* Image */}
      {post.image_url && (
        <img src={post.image_url} alt="Post" className="w-full object-cover max-h-[560px] bg-gray-100" loading="lazy" />
      )}

      {/* Caption */}
      {editing ? (
        <div className="px-4 pt-3 pb-2">
          <textarea value={draft} onChange={e => setDraft(e.target.value)} rows={3} autoFocus
            className="w-full rounded-xl border border-gray-200 px-3 py-2 text-sm focus:outline-none focus:border-pink-400 resize-none" />
          <div className="mt-2 flex gap-2">
            <button onClick={saveCaption} disabled={saving}
              className="btn-gradient rounded-lg px-3 py-1 text-xs font-semibold">
              {saving ? "Saving…" : "Save"}
            </button>
            <button onClick={() => setEditing(false)}
              className="rounded-lg border border-gray-200 px-3 py-1 text-xs font-medium text-gray-600">
              Cancel
            </button>
          </div>
        </div>
      ) : caption ? (
        <p className="px-4 pt-3 pb-1 text-sm text-gray-800 leading-snug">
          <Link to={`/users/${post.author.id}`} className="font-semibold hover:underline mr-1">
            {post.author.username}
          </Link>
          <CaptionText text={caption} />
        </p>
      ) : null}

      {/* Hashtags */}
      {post.hashtags && post.hashtags.length > 0 && (
        <div className="flex flex-wrap gap-1 px-4 pb-2 pt-1">
          {post.hashtags.map(tag => (
            <Link key={tag} to={`/hashtag/${tag}`}
              className="rounded-full bg-pink-50 px-2 py-0.5 text-xs font-medium text-pink-500 hover:bg-pink-100">
              #{tag}
            </Link>
          ))}
        </div>
      )}

      {/* Actions */}
      <div className="flex items-center gap-1 px-3 py-1.5 border-t border-gray-50">
        <LikeButton postId={post.id} likedByMe={post.liked_by_me} likeCount={post.like_count} />
        <button type="button" onClick={() => setShowComments(v => !v)}
          className="flex items-center gap-1.5 rounded-full px-2 py-1 text-sm font-semibold text-gray-500 hover:text-gray-700">
          <CommentIcon />
          <span>{post.comments_count}</span>
        </button>
        {/* Spacer */}
        <div className="flex-1" />
        {/* Save button on the right */}
        <SaveButton postId={post.id} savedByMe={post.saved_by_me} />
      </div>

      {showComments && <CommentSection postId={post.id} />}
    </article>
  );
}
