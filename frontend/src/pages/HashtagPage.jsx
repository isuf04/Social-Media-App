// All posts for a hashtag — /hashtag/:tag
import { useParams } from "react-router-dom";
import PostCard from "../components/PostCard";
import { useAuth } from "../context/AuthContext";
import { usePaginatedList } from "../hooks/usePaginatedList";

export default function HashtagPage() {
  const { tag } = useParams();
  const { user } = useAuth();
  const posts = usePaginatedList(`/hashtags/${tag}/posts/`);

  return (
    <div>
      <div className="mb-5">
        <h1 className="text-2xl font-black gradient-text">#{tag}</h1>
        {!posts.loading && (
          <p className="text-xs text-gray-400">{posts.items.length} posts</p>
        )}
      </div>

      {posts.loading && posts.items.length === 0 && (
        <div className="flex justify-center py-16">
          <div className="h-8 w-8 animate-spin rounded-full border-4 border-pink-200 border-t-pink-500" />
        </div>
      )}

      {!posts.loading && posts.items.length === 0 && (
        <div className="card p-10 text-center">
          <div className="text-4xl mb-3">🏷️</div>
          <p className="font-semibold text-gray-700">No posts for #{tag}</p>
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
