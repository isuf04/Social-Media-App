// Explore — most liked posts from the last 7 days
import { Link } from "react-router-dom";
import PostCard from "../components/PostCard";
import { useAuth } from "../context/AuthContext";
import { usePaginatedList } from "../hooks/usePaginatedList";

export default function ExplorePage() {
  const { user } = useAuth();
  const posts = usePaginatedList("/explore/");

  return (
    <div>
      <div className="mb-5">
        <h1 className="text-xl font-bold text-gray-900">Explore</h1>
        <p className="text-xs text-gray-400">Trending posts this week</p>
      </div>

      {posts.loading && posts.items.length === 0 && (
        <div className="flex justify-center py-16">
          <div className="h-8 w-8 animate-spin rounded-full border-4 border-pink-200 border-t-pink-500" />
        </div>
      )}

      {!posts.loading && posts.items.length === 0 && (
        <div className="card p-10 text-center">
          <div className="text-4xl mb-3">🔥</div>
          <p className="font-semibold text-gray-700">No trending posts yet</p>
          <p className="text-sm text-gray-400 mt-1">Be the first to post something!</p>
          <Link to="/posts/new" className="btn-gradient mt-4 inline-block rounded-xl px-5 py-2 text-sm font-semibold">
            Create Post
          </Link>
        </div>
      )}

      {posts.items.map((post) => (
        <PostCard key={post.id} post={post} currentUser={user} onPostRemoved={() => posts.reload()} />
      ))}

      {!posts.loading && posts.hasMore && (
        <button type="button" onClick={posts.loadMore}
          className="card w-full py-3 text-sm font-semibold text-pink-500 hover:bg-pink-50">
          Load more ↓
        </button>
      )}
    </div>
  );
}
