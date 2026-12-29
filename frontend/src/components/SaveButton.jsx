// Bookmark / save toggle button
import { useState } from "react";
import { api } from "../api/client";

function BookmarkIcon({ filled }) {
  return (
    <svg viewBox="0 0 24 24" className="h-5 w-5" fill={filled ? "currentColor" : "none"} stroke="currentColor" strokeWidth={1.8}>
      <path strokeLinecap="round" strokeLinejoin="round" d="M5 5a2 2 0 012-2h10a2 2 0 012 2v16l-7-3.5L5 21V5z" />
    </svg>
  );
}

export default function SaveButton({ postId, savedByMe }) {
  const [saved, setSaved] = useState(Boolean(savedByMe));
  const [busy, setBusy] = useState(false);

  async function toggle() {
    if (busy) return;
    setBusy(true);
    try {
      if (saved) {
        await api(`/posts/${postId}/save/`, { method: "DELETE" });
        setSaved(false);
      } else {
        await api(`/posts/${postId}/save/`, { method: "POST" });
        setSaved(true);
      }
    } catch (err) {
      if (err.status === 400) setSaved(!saved);
    } finally {
      setBusy(false);
    }
  }

  return (
    <button
      type="button"
      onClick={toggle}
      title={saved ? "Remove from saved" : "Save post"}
      className={`flex items-center justify-center rounded-full p-1.5 transition-colors ${
        saved ? "text-purple-500" : "text-gray-400 hover:text-gray-700"
      }`}
    >
      <BookmarkIcon filled={saved} />
    </button>
  );
}
