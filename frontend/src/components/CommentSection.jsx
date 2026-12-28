// Loads one post's comments, lets the user add their own, and paginates the
// thread with the shared list hook.

import { useState } from "react";

import { api } from "../api/client";
import { usePaginatedList } from "../hooks/usePaginatedList";
import Avatar from "./Avatar";

export default function CommentSection({ postId }) {
  const comments = usePaginatedList(`/posts/${postId}/comments/`);
  const [content, setContent] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState(null);

  async function submitComment(event) {
    event.preventDefault();
    if (!content.trim()) return;
    setSubmitting(true);
    setError(null);
    try {
      await api(`/posts/${postId}/comments/`, {
        method: "POST",
        json: { content: content.trim() },
      });
      setContent("");
      comments.reload();
    } catch (requestError) {
      setError("The comment could not be posted.");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="border-t border-gray-100 px-4 pb-4 pt-3">
      <form onSubmit={submitComment} className="mb-3 flex gap-2">
        <input
          value={content}
          onChange={(event) => setContent(event.target.value)}
          placeholder="Add a comment…"
          className="flex-1 rounded-md border border-gray-300 px-3 py-1 text-sm focus:outline-none focus:ring-1 focus:ring-blue-500"
        />
        <button
          type="submit"
          disabled={submitting}
          className="rounded-md bg-blue-600 px-3 py-1 text-sm font-medium text-white disabled:opacity-50"
        >
          Post
        </button>
      </form>

      {error && <p className="mb-2 text-sm text-red-600">{error}</p>}
      {comments.error && (
        <p className="text-sm text-red-600">Comments could not be loaded.</p>
      )}

      <ul className="space-y-3">
        {comments.items.map((comment) => (
          <li key={comment.id} className="flex gap-2 text-sm">
            <Avatar user={comment.author} className="h-8 w-8" />
            <p className="flex-1">
              <span className="font-medium">{comment.author.username}</span>{" "}
              {comment.content}
            </p>
          </li>
        ))}
      </ul>

      {comments.loading && <p className="mt-2 text-xs text-gray-400">Loading…</p>}
      {comments.hasMore && (
        <button
          type="button"
          onClick={comments.loadMore}
          className="mt-2 text-xs font-medium text-blue-600"
        >
          Load more comments
        </button>
      )}
    </div>
  );
}
