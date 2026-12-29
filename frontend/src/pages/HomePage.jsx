import { Link } from "react-router-dom";
import PostCard from "../components/PostCard";
import { useAuth } from "../context/AuthContext";
import { usePaginatedList } from "../hooks/usePaginatedList";

function PlusIcon() {
  return (
    <svg viewBox="0 0 24 24" className="h-5 w-5" fill="none" stroke="currentColor" strokeWidth={2.5}>
      <path strokeLinecap="round" strokeLinejoin="round" d="M12 4v16m8-8H4" />
    </svg>
  );
}

export default function HomePage() {
  const { user } = useAuth();
  const feed = usePaginatedList("/feed/");

  return (
    <div>
      {/* Page header */}
      <div className="mb-5 flex items-center justify-between">
        <div>
          <h1 className="text-xl font-bold text-gray-900">Your Feed</h1>
          <p className="text-xs text-gray-400">Posts from people you follow</p>
        </div>
        <Link
          to="/posts/new"
          className="btn-gradient flex items-center gap-1.5 rounded-xl px-4 py-2 text-sm font-semibold"
        >
          <PlusIcon />
          New Post
        </Link>
      </div>

      {/* Error state */}
      {feed.error && (
        <div className="card mb-4 border-red-100 bg-red-50 p-4 text-sm text-red-600">
          Could not load feed. Please refresh.
        </div>
      )}

      {/* Empty state */}
      {!feed.loading && !feed.error && feed.items.length === 0 && (
        <div className="card p-10 text-center">
          <div className="mx-auto mb-4 flex h-16 w-16 items-center justify-center rounded-full bg-gradient-to-br from-orange-100 to-pink-100 text-3xl">
            📸
          </div>
          <h2 className="mb-1 font-semibold text-gray-800">Your feed is empty</h2>
          <p className="mb-5 text-sm text-gray-500">
            Follow people or share your first post to get started.
          </p>
          <div className="flex justify-center gap-3">
            <Link
              to="/search"
              className="rounded-lg border border-gray-300 px-4 py-2 text-sm font-semibold text-gray-700 hover:bg-gray-50"
            >
              Find people
            </Link>
            <Link
              to="/posts/new"
              className="btn-gradient rounded-lg px-4 py-2 text-sm font-semibold"
            >
              Create a post
            </Link>
          </div>
        </div>
      )}

      {/* Posts */}
      {feed.items.map((post) => (
        <PostCard
          key={post.id}
          post={post}
          currentUser={user}
          onPostRemoved={() => feed.reload()}
        />
      ))}

      {/* Loading spinner */}
      {feed.loading && (
        <div className="flex justify-center py-8">
          <div className="h-8 w-8 animate-spin rounded-full border-4 border-pink-200 border-t-pink-500" />
        </div>
      )}

      {/* Load more */}
      {!feed.loading && feed.hasMore && (
        <button
          type="button"
          onClick={feed.loadMore}
          className="card w-full py-3 text-sm font-semibold text-pink-500 hover:bg-pink-50 transition-colors"
        >
          Load more posts ↓
        </button>
      )}
    </div>
  );
}
