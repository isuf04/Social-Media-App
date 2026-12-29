// Recently viewed posts
import { useState } from "react";
import PostCard from "../components/PostCard";
import { useAuth } from "../context/AuthContext";
import { usePaginatedList } from "../hooks/usePaginatedList";
import { api } from "../api/client";

export default function RecentlyViewedPage() {
  const { user } = useAuth();
  const posts = usePaginatedList("/posts/recently-viewed/");
  const [clearing, setClearing] = useState(false);

  async function clearHistory() {
    if (!window.confirm("Clear all recently viewed posts?")) return;
    setClearing(true);
    try {
      await api("/posts/recently-viewed/clear/", { method: "DELETE" });
      posts.reload();
    } catch { alert("Could not clear history."); }
    finally { setClearing(false); }
  }

  return (
    <div>
      <div className="mb-5 flex items-center justify-between">
        <div>
          <h1 className="text-xl font-bold text-gray-900">Recently Viewed</h1>
          <p className="text-xs text-gray-400">Posts you recently opened</p>
        </div>
        {posts.items.length > 0 && (
          <button onClick={clearHistory} disabled={clearing}
            className="rounded-full border border-gray-200 px-3 py-1.5 text-xs font-semibold text-gray-600 hover:bg-gray-50 disabled:opacity-50">
            {clearing ? "Clearing…" : "Clear all"}
          </button>
        )}
      </div>

      {posts.loading && posts.items.length === 0 && (
        <div className="flex justify-center py-16"><div className="h-8 w-8 animate-spin rounded-full border-4 border-pink-200 border-t-pink-500" /></div>
      )}
      {!posts.loading && posts.items.length === 0 && (
        <div className="card p-10 text-center"><div className="text-4xl mb-3">👁️</div><p className="font-semibold text-gray-700">Nothing here yet</p><p className="text-sm text-gray-400 mt-1">Posts you open will appear here.</p></div>
      )}
      {posts.items.map(post => (
        <PostCard key={post.id} post={post} currentUser={user} onPostRemoved={() => posts.reload()} />
      ))}
    </div>
  );
}
