// The top block of a profile page: avatar, name, bio, live counts, links to
// the follower lists, and either an edit button (own profile) or a follow
// button (someone else's profile).

import { Link } from "react-router-dom";

import Avatar from "./Avatar";
import FollowButton from "./FollowButton";

export default function ProfileHeader({ profile }) {
  return (
    <section className="mb-6 rounded-lg border border-gray-200 bg-white p-6">
      <div className="flex items-start gap-6">
        <Avatar user={profile} className="h-20 w-20" />
        <div className="flex-1">
          <div className="flex flex-wrap items-center gap-3">
            <h1 className="text-xl font-semibold text-gray-900">
              {profile.username}
            </h1>
            {profile.is_self ? (
              <Link
                to="/profile/edit"
                className="rounded-md border border-gray-300 px-3 py-1 text-sm font-medium text-gray-800"
              >
                Edit profile
              </Link>
            ) : (
              <FollowButton
                userId={profile.id}
                initialFollowing={profile.is_following}
              />
            )}
          </div>

          <div className="mt-2 flex gap-6 text-sm text-gray-600">
            <span>
              <strong className="text-gray-900">{profile.posts_count}</strong>{" "}
              posts
            </span>
            <span>
              <strong className="text-gray-900">{profile.followers_count}</strong>{" "}
              followers
            </span>
            <span>
              <strong className="text-gray-900">{profile.following_count}</strong>{" "}
              following
            </span>
          </div>

          {profile.bio && <p className="mt-3 text-sm">{profile.bio}</p>}

          <div className="mt-3 flex gap-4 text-xs font-medium text-blue-600">
            <Link to={`/users/${profile.id}/followers`}>View followers</Link>
            <Link to={`/users/${profile.id}/following`}>View following</Link>
          </div>
        </div>
      </div>
    </section>
  );
}
