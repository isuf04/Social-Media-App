// Follow/unfollow button — handles public accounts and private (shows Requested)
import { useState } from "react";
import { api } from "../api/client";

export default function FollowButton({ userId, initialFollowing, initialPending = false }) {
  const [following, setFollowing] = useState(Boolean(initialFollowing));
  const [pending, setPending]     = useState(Boolean(initialPending));
  const [busy, setBusy]           = useState(false);

  async function toggle() {
    if (busy) return;
    setBusy(true);
    try {
      if (following || pending) {
        await api(`/users/${userId}/follow/`, { method: "DELETE" });
        setFollowing(false);
        setPending(false);
      } else {
        const res = await api(`/users/${userId}/follow/`, { method: "POST" });
        if (res.request_pending) { setPending(true); }
        else { setFollowing(true); }
      }
    } catch (err) {
      if (err.status === 400) { setFollowing(!following); setPending(false); }
    } finally { setBusy(false); }
  }

  let label = "Follow";
  let cls   = "btn-gradient";
  if (following) { label = "Following"; cls = "border border-gray-300 bg-white text-gray-800 hover:bg-gray-50"; }
  else if (pending) { label = "Requested"; cls = "border border-gray-300 bg-gray-50 text-gray-500"; }

  return (
    <button type="button" onClick={toggle} disabled={busy}
      className={`rounded-lg px-5 py-1.5 text-sm font-semibold transition-all disabled:opacity-60 ${cls}`}>
      {label}
    </button>
  );
}
