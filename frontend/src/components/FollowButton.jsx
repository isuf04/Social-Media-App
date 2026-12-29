import { useState } from "react";
import { api } from "../api/client";

export default function FollowButton({ userId, initialFollowing }) {
  const [following, setFollowing] = useState(Boolean(initialFollowing));
  const [busy, setBusy] = useState(false);

  async function toggle() {
    if (busy) return;
    setBusy(true);
    try {
      if (following) {
        await api(`/users/${userId}/follow/`, { method: "DELETE" });
        setFollowing(false);
      } else {
        await api(`/users/${userId}/follow/`, { method: "POST" });
        setFollowing(true);
      }
    } catch (err) {
      if (err.status === 400) setFollowing(!following);
    } finally {
      setBusy(false);
    }
  }

  return (
    <button
      type="button"
      onClick={toggle}
      disabled={busy}
      className={`rounded-lg px-5 py-1.5 text-sm font-semibold transition-all disabled:opacity-60 ${
        following
          ? "border border-gray-300 bg-white text-gray-800 hover:bg-gray-50"
          : "btn-gradient"
      }`}
    >
      {following ? "Following" : "Follow"}
    </button>
  );
}
