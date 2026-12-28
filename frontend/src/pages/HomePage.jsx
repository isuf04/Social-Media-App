// The home feed: posts from followed users plus the visitor's own, newest
// first, with endless "Load more" pagination.

import { Link } from "react-router-dom";

import PostCard from "../components/PostCard";
import { useAuth } from "../context/AuthContext";
import { usePaginatedList } from "../hooks/usePaginatedList";

export default function HomePage() {
  const { user } = useAuth();
  const feed = usePaginatedList("/feed/");

  return (
    <section>
      <div className="mb-4 flex items-center justify-between">
        <h1 className="text-lg font-semibold text-gray-900">Home feed</h1>
        <Link
          to="/posts/new"
          className="rounded-md bg-blue-600 px-3 py-1 text-sm font-medium text-white"
        >
          Create post
        </Link>
      </div>

      {feed.error && (
        <p className="rounded-lg border border-red-200 bg-red-50 p-4 text-sm text-red-700">
          The feed could not be loaded.
        </p>
      )}

      {!feed.loading && feed.items.length === 0 && (
        <div className="rounded-lg border border-gray-200 bg-white p-8 text-center">
          <p className="text-sm text-gray-600">
            Your feed is empty. Find people to follow in search, or create your
            first post.
          </p>
          <div className="mt-3 flex justify-center gap-3 text-sm font-medium text-blue-600">
            <Link to="/search">Search users</Link>
            <Link to="/posts/new">Create a post</Link>
          </div>
        </div>
      )}

      {feed.items.map((post) => (
        <PostCard
          key={post.id}
          post={post}
          currentUser={user}
          onPostRemoved={() => feed.reload()}
        />
      ))}

      {feed.loading && <p className="text-center text-sm text-gray-400">Loading…</p>}
      {feed.hasMore && (
        <button
          type="button"
          onClick={feed.loadMore}
          className="w-full rounded-md border border-gray-300 bg-white py-2 text-sm font-medium text-gray-700"
        >
          Load more posts
        </button>
      )}
    </section>
  );
}
