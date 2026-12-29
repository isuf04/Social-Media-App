import { useState } from "react";
import { api } from "../api/client";

export default function LikeButton({ postId, likedByMe, likeCount }) {
  const [liked, setLiked] = useState(Boolean(likedByMe));
  const [count, setCount] = useState(likeCount ?? 0);
  const [busy, setBusy] = useState(false);
  const [popped, setPopped] = useState(false);

  async function toggle() {
    if (busy) return;
    setBusy(true);
    try {
      if (liked) {
        await api(`/posts/${postId}/like/`, { method: "DELETE" });
        setLiked(false);
        setCount((c) => c - 1);
      } else {
        await api(`/posts/${postId}/like/`, { method: "POST" });
        setLiked(true);
        setCount((c) => c + 1);
        setPopped(true);
        setTimeout(() => setPopped(false), 600);
      }
    } catch (err) {
      if (err.status === 400) setLiked(!liked);
    } finally {
      setBusy(false);
    }
  }

  return (
    <button
      type="button"
      onClick={toggle}
      className="flex items-center gap-1.5 rounded-full px-2 py-1 text-sm font-semibold transition-all"
    >
      <span
        className={`text-xl transition-transform duration-150 ${popped ? "scale-150" : "scale-100"} ${liked ? "text-red-500" : "text-gray-400 hover:text-red-400"}`}
      >
        {liked ? "❤️" : "🤍"}
      </span>
      <span className={liked ? "text-red-500" : "text-gray-500"}>{count}</span>
    </button>
  );
}
