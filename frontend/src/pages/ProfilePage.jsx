import { useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import { api } from "../api/client";
import PostCard from "../components/PostCard";
import ProfileHeader from "../components/ProfileHeader";
import { useAuth } from "../context/AuthContext";
import { usePaginatedList } from "../hooks/usePaginatedList";

export default function ProfilePage() {
  const { userId } = useParams();
  const { user } = useAuth();
  const [profile, setProfile] = useState(null);
  const [profileError, setProfileError] = useState(null);
  const posts = usePaginatedList(`/users/${userId}/posts/`);

  useEffect(() => {
    let cancelled = false;
    setProfile(null);
    setProfileError(null);
    api(`/users/${userId}/`)
      .then((data) => { if (!cancelled) setProfile(data); })
      .catch(() => { if (!cancelled) setProfileError("Profile not found."); });
    return () => { cancelled = true; };
  }, [userId]);

  if (profileError) {
    return (
      <div className="card mt-8 p-10 text-center text-sm text-red-500">{profileError}</div>
    );
  }

  if (!profile) {
    return (
      <div className="flex justify-center py-16">
        <div className="h-8 w-8 animate-spin rounded-full border-4 border-pink-200 border-t-pink-500" />
      </div>
    );
  }

  return (
    <div>
      <ProfileHeader profile={profile} />

      {/* Posts grid header */}
      <div className="mb-3 flex items-center gap-2">
        <div className="flex-1 border-t border-gray-200" />
        <span className="text-xs font-semibold uppercase tracking-widest text-gray-400">Posts</span>
        <div className="flex-1 border-t border-gray-200" />
      </div>

      {/* Empty state */}
      {!posts.loading && posts.items.length === 0 && (
        <div className="card py-12 text-center">
          <div className="mx-auto mb-3 text-4xl">📷</div>
          <p className="font-semibold text-gray-700">No posts yet</p>
          {profile.is_self && (
            <p className="mt-1 text-sm text-gray-400">Share your first photo!</p>
          )}
        </div>
      )}

      {/* Posts list */}
      {posts.items.map((post) => (
        <PostCard
          key={post.id}
          post={post}
          currentUser={user}
          onPostRemoved={() => posts.reload()}
        />
      ))}

      {posts.loading && (
        <div className="flex justify-center py-8">
          <div className="h-8 w-8 animate-spin rounded-full border-4 border-pink-200 border-t-pink-500" />
        </div>
      )}

      {!posts.loading && posts.hasMore && (
        <button
          type="button"
          onClick={posts.loadMore}
          className="card w-full py-3 text-sm font-semibold text-pink-500 hover:bg-pink-50 transition-colors"
        >
          Load more posts ↓
        </button>
      )}
    </div>
  );
}
