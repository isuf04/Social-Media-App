import { Link } from "react-router-dom";
import Avatar from "./Avatar";
import FollowButton from "./FollowButton";

export default function ProfileHeader({ profile }) {
  return (
    <div className="card mb-4 overflow-hidden">
      {/* Gradient banner */}
      <div
        className="h-28 w-full"
        style={{ background: "linear-gradient(135deg, #f97316 0%, #ec4899 50%, #a855f7 100%)" }}
      />

      <div className="px-5 pb-5">
        {/* Avatar overlapping banner */}
        <div className="flex items-end justify-between -mt-10 mb-3">
          <div className="avatar-ring">
            <Avatar
              user={profile}
              className="h-20 w-20 border-4 border-white"
            />
          </div>
          <div className="flex gap-2 items-center">
            {profile.is_self ? (
              <Link
                to="/profile/edit"
                className="rounded-lg border border-gray-300 bg-white px-4 py-1.5 text-sm font-semibold text-gray-800 hover:bg-gray-50"
              >
                Edit Profile
              </Link>
            ) : (
              <FollowButton userId={profile.id} initialFollowing={profile.is_following} />
            )}
          </div>
        </div>

        {/* Name + bio */}
        <h1 className="text-lg font-bold text-gray-900">{profile.username}</h1>
        {(profile.first_name || profile.last_name) && (
          <p className="text-sm text-gray-600">{profile.first_name} {profile.last_name}</p>
        )}
        {profile.bio && (
          <p className="mt-1.5 text-sm text-gray-700 leading-snug">{profile.bio}</p>
        )}

        {/* Stats */}
        <div className="mt-4 flex gap-6">
          {[
            { label: "Posts", value: profile.posts_count },
            {
              label: "Followers",
              value: profile.followers_count,
              to: `/users/${profile.id}/followers`,
            },
            {
              label: "Following",
              value: profile.following_count,
              to: `/users/${profile.id}/following`,
            },
          ].map(({ label, value, to }) =>
            to ? (
              <Link key={label} to={to} className="flex flex-col items-center hover:opacity-80">
                <span className="text-lg font-bold text-gray-900">{value}</span>
                <span className="text-xs text-gray-500">{label}</span>
              </Link>
            ) : (
              <div key={label} className="flex flex-col items-center">
                <span className="text-lg font-bold text-gray-900">{value}</span>
                <span className="text-xs text-gray-500">{label}</span>
              </div>
            )
          )}
        </div>
      </div>
    </div>
  );
}
