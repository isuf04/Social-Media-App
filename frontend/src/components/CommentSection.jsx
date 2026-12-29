import { useState } from "react";
import { Link } from "react-router-dom";

import { api } from "../api/client";
import { usePaginatedList } from "../hooks/usePaginatedList";
import { useAuth } from "../context/AuthContext";
import Avatar from "./Avatar";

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
      {/* Input row */}
      <form onSubmit={submit} className="mb-3 flex items-center gap-2">
        <Avatar user={user} className="h-7 w-7 flex-shrink-0" />
        <input
          value={content}
          onChange={(e) => setContent(e.target.value)}
          placeholder="Add a comment…"
          className="flex-1 rounded-full border border-gray-200 bg-gray-50 px-4 py-1.5 text-sm outline-none focus:border-pink-400 focus:bg-white transition-colors"
        />
        <button
          type="submit"
          disabled={!content.trim() || submitting}
          className="text-sm font-semibold text-pink-500 disabled:text-gray-300 hover:text-pink-600"
        >
          Post
        </button>
      </form>

      {/* Comment list */}
      <ul className="space-y-2.5">
        {comments.items.map((c) => (
          <li key={c.id} className="flex items-start gap-2 text-sm">
            <Link to={`/users/${c.author.id}`} className="flex-shrink-0 mt-0.5">
              <Avatar user={c.author} className="h-7 w-7" />
            </Link>
            <div className="rounded-2xl bg-gray-50 px-3 py-1.5 leading-snug flex-1">
              <Link to={`/users/${c.author.id}`} className="font-semibold text-gray-800 hover:underline mr-1">
                {c.author.username}
              </Link>
              <span className="text-gray-700">{c.content}</span>
            </div>
          </li>
        ))}
      </ul>

      {comments.loading && (
        <p className="mt-2 text-center text-xs text-gray-400">Loading…</p>
      )}
      {comments.hasMore && (
        <button
          type="button"
          onClick={comments.loadMore}
          className="mt-2 text-xs font-medium text-pink-500 hover:text-pink-600"
        >
          Load more comments
        </button>
      )}
    </div>
  );
}
