// Pending follow requests — approve or reject
import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../api/client";
import Avatar from "../components/Avatar";

export default function FollowRequestsPage() {
  const [requests, setRequests] = useState([]);
  const [loading, setLoading]   = useState(true);

  useEffect(() => {
    api("/follow-requests/").then(d => { setRequests(d.results || []); setLoading(false); }).catch(() => setLoading(false));
  }, []);

  async function action(requestId, act, senderId) {
    try {
      await api(`/follow-requests/${requestId}/${act}/`, { method: "PATCH" });
      setRequests(prev => prev.filter(r => r.request_id !== requestId));
    } catch { alert("Action failed."); }
  }

  return (
    <div className="mx-auto max-w-sm">
      <h1 className="mb-5 text-xl font-bold text-gray-900">Follow Requests</h1>
      {loading && <div className="flex justify-center py-16"><div className="h-8 w-8 animate-spin rounded-full border-4 border-pink-200 border-t-pink-500" /></div>}
      {!loading && requests.length === 0 && (
        <div className="card p-10 text-center"><div className="text-4xl mb-3">👥</div><p className="text-gray-500 text-sm">No pending requests</p></div>
      )}
      {requests.map(req => (
        <div key={req.request_id} className="card mb-2 flex items-center gap-3 p-3">
          <Link to={`/users/${req.id}`}><Avatar user={req} className="h-11 w-11" ring /></Link>
          <div className="flex-1 min-w-0">
            <Link to={`/users/${req.id}`} className="font-semibold text-sm text-gray-900 hover:underline">{req.username}</Link>
            <p className="text-xs text-gray-400">wants to follow you</p>
          </div>
          <div className="flex gap-2">
            <button onClick={() => action(req.request_id, "accept", req.id)}
              className="btn-gradient rounded-lg px-3 py-1.5 text-xs font-semibold">Accept</button>
            <button onClick={() => action(req.request_id, "reject", req.id)}
              className="rounded-lg border border-gray-200 px-3 py-1.5 text-xs font-semibold text-gray-600 hover:bg-gray-50">Decline</button>
          </div>
        </div>
      ))}
    </div>
  );
}
