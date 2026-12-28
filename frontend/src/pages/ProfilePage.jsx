// One user's profile: header with counts and follow state, then their posts
// newest first. The same page serves own and other users' profiles.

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
  const [error, setError] = useState(null);
  const posts = usePaginatedList(`/users/${userId}/posts/`);

  useEffect(() => {
    let cancelled = false;

    api(`/users/${userId}/`)
      .then((data) => {
        if (!cancelled) setProfile(data);
      })
      .catch(() => {
        if (!cancelled) setError("This profile could not be loaded.");
      });

    return () => {
      cancelled = true;
    };
  }, [userId]);

  if (error) {
    return <p className="text-center text-sm text-red-600">{error}</p>;
  }
  if (!profile) {
    return <p className="text-center text-sm text-gray-400">Loading…</p>;
  }

  return (
    <section>
      <ProfileHeader profile={profile} />

      {!posts.loading && posts.items.length === 0 && (
        <div className="rounded-lg border border-gray-200 bg-white p-8 text-center text-sm text-gray-600">
          No posts yet.
        </div>
      )}

      {posts.items.map((post) => (
        <PostCard
          key={post.id}
          post={post}
          currentUser={user}
          onPostRemoved={() => posts.reload()}
        />
      ))}

      {posts.loading && <p className="text-center text-sm text-gray-400">Loading…</p>}
      {posts.hasMore && (
        <button
          type="button"
          onClick={posts.loadMore}
          className="w-full rounded-md border border-gray-300 bg-white py-2 text-sm font-medium text-gray-700"
        >
          Load more posts
        </button>
      )}
    </section>
  );
}
