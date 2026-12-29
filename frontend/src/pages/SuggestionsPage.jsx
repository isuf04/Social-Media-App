// User Suggestions — people you may know
import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../api/client";
import Avatar from "../components/Avatar";
import FollowButton from "../components/FollowButton";

export default function SuggestionsPage() {
  const [users, setUsers]   = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api("/users/suggestions/").then(d => { setUsers(d.results || d); setLoading(false); }).catch(() => setLoading(false));
  }, []);

  return (
    <div>
      <div className="mb-5">
        <h1 className="text-xl font-bold text-gray-900">Suggested for You</h1>
        <p className="text-xs text-gray-400">People you might want to follow</p>
      </div>

      {loading && <div className="flex justify-center py-16"><div className="h-8 w-8 animate-spin rounded-full border-4 border-pink-200 border-t-pink-500" /></div>}

      {!loading && users.length === 0 && (
        <div className="card p-10 text-center"><div className="text-4xl mb-3">🤝</div><p className="font-semibold text-gray-700">No suggestions yet</p><p className="text-sm text-gray-400 mt-1">Follow more people to get suggestions.</p></div>
      )}

      <div className="space-y-2">
        {users.map(u => (
          <div key={u.id} className="card flex items-center gap-3 p-4">
            <Link to={`/users/${u.id}`}><Avatar user={u} className="h-12 w-12" ring /></Link>
            <div className="flex-1 min-w-0">
              <Link to={`/users/${u.id}`} className="font-semibold text-sm text-gray-900 hover:underline block truncate">{u.username}</Link>
              <p className="text-xs text-gray-400">Suggested for you</p>
            </div>
            <FollowButton userId={u.id} initialFollowing={false} />
          </div>
        ))}
      </div>
    </div>
  );
}
