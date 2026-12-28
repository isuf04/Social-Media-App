// Toggles the current user's like for one post and updates its own counter.

import { useState } from "react";

import { api } from "../api/client";

export default function LikeButton({ postId, likedByMe, likeCount }) {
  const [liked, setLiked] = useState(Boolean(likedByMe));
  const [count, setCount] = useState(likeCount ?? 0);
  const [busy, setBusy] = useState(false);

  async function toggleLike() {
    if (busy) return;
    setBusy(true);
    try {
      if (liked) {
        await api(`/posts/${postId}/like/`, { method: "DELETE" });
        setLiked(false);
        setCount((current) => current - 1);
      } else {
        await api(`/posts/${postId}/like/`, { method: "POST" });
        setLiked(true);
        setCount((current) => current + 1);
      }
    } catch (error) {
      if (error.status === 400) {
        // Already liked / not liked: trust the server's truth.
        setLiked(!liked);
      } else {
        alert("The like action failed. Please try again.");
      }
    } finally {
      setBusy(false);
    }
  }

  return (
    <button
      type="button"
      onClick={toggleLike}
      className={`rounded-md px-2 py-1 text-sm font-medium ${
        liked ? "text-red-600" : "text-gray-600 hover:text-gray-900"
      }`}
    >
      {liked ? "♥" : "♡"} {count}
    </button>
  );
}
