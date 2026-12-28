// Follow/unfollow toggle shown on profile headers.

import { useState } from "react";

import { api } from "../api/client";

export default function FollowButton({ userId, initialFollowing }) {
  const [following, setFollowing] = useState(Boolean(initialFollowing));
  const [busy, setBusy] = useState(false);

  async function toggleFollow() {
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
    } catch (error) {
      if (error.status === 400) {
        setFollowing(!following);
      } else {
        alert("The follow action failed. Please try again.");
      }
    } finally {
      setBusy(false);
    }
  }

  return (
    <button
      type="button"
      onClick={toggleFollow}
      disabled={busy}
      className={`rounded-md px-4 py-1 text-sm font-medium disabled:opacity-50 ${
        following
          ? "border border-gray-300 bg-white text-gray-800"
          : "bg-blue-600 text-white"
      }`}
    >
      {following ? "Following" : "Follow"}
    </button>
  );
}
