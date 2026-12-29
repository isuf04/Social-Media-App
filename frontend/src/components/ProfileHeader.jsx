// Profile header — online status, follow-back badge, completion bar, mute button
import { useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../api/client";
import Avatar from "./Avatar";
import FollowButton from "./FollowButton";

function OnlineDot({ isOnline }) {
  return (
    <span
      className={`inline-block h-2.5 w-2.5 rounded-full border-2 border-white ${isOnline ? "bg-green-400" : "bg-gray-300"}`}
      title={isOnline ? "Online" : "Offline"}
    />
  );
}

function CompletionBar({ percent }) {
  if (percent >= 100) return null;
  return (
    <div className="mt-3 rounded-xl bg-orange-50 border border-orange-100 px-3 py-2">
      <div className="mb-1 flex items-center justify-between">
        <span className="text-xs font-medium text-orange-700">Profile {percent}% complete</span>
        <Link to="/profile/edit" className="text-xs font-semibold text-orange-500 hover:text-orange-700">
          Complete →
        </Link>
      </div>
      <div className="h-1.5 w-full rounded-full bg-orange-100">
        <div
          className="h-1.5 rounded-full bg-gradient-to-r from-orange-400 to-pink-500 transition-all"
          style={{ width: `${percent}%` }}
        />
      </div>
    </div>
  );
}

function MuteButton({ userId, initialMuted }) {
  const [muted, setMuted] = useState(Boolean(initialMuted));
  const [busy, setBusy]   = useState(false);

  async function toggle() {
    if (busy) return;
    setBusy(true);
    try {
      if (muted) {
        await api(`/users/${userId}/mute/`, { method: "DELETE" });
        setMuted(false);
      } else {
        await api(`/users/${userId}/mute/`, { method: "POST" });
        setMuted(true);
      }
    } catch { /* ignore */ } finally { setBusy(false); }
  }

  return (
    <button
      onClick={toggle}
      disabled={busy}
      title={muted ? "Unmute" : "Mute"}
      className={`rounded-lg border px-3 py-1.5 text-xs font-semibold transition-colors disabled:opacity-50 ${
        muted
          ? "border-yellow-200 bg-yellow-50 text-yellow-700"
          : "border-gray-200 bg-white text-gray-600 hover:bg-gray-50"
      }`}
    >
      {muted ? "🔇 Muted" : "🔔 Mute"}
    </button>
  );
}

export default function ProfileHeader({ profile }) {
  return (
    <div className="card mb-4 overflow-hidden">
      {/* Gradient banner */}
      <div
        className="h-28 w-full"
        style={{ background: "linear-gradient(135deg,#f97316 0%,#ec4899 50%,#a855f7 100%)" }}
      />

      <div className="px-5 pb-5">
        {/* Avatar + action buttons */}
        <div className="flex items-end justify-between -mt-10 mb-3">
          <div className="relative">
            <div className="avatar-ring">
              <Avatar user={profile} className="h-20 w-20 border-4 border-white" />
            </div>
            <span className="absolute bottom-1 right-1">
              <OnlineDot isOnline={profile.is_online} />
            </span>
          </div>

          <div className="flex flex-wrap items-center justify-end gap-2">
            {profile.is_private && (
              <span className="rounded-full bg-gray-100 px-2 py-0.5 text-xs font-medium text-gray-500">
                🔒 Private
              </span>
            )}
            {!profile.is_self && profile.follows_you && (
              <span className="rounded-full border border-blue-200 bg-blue-50 px-2 py-0.5 text-xs font-medium text-blue-600">
                Follows you
              </span>
            )}
            {profile.is_self ? (
              <Link
                to="/profile/edit"
                className="rounded-lg border border-gray-300 bg-white px-4 py-1.5 text-sm font-semibold text-gray-800 hover:bg-gray-50"
              >
                Edit Profile
              </Link>
            ) : (
              <>
                <FollowButton
                  userId={profile.id}
                  initialFollowing={profile.is_following}
                  initialPending={profile.request_pending}
                />
                <MuteButton userId={profile.id} initialMuted={profile.is_muted} />
              </>
            )}
          </div>
        </div>

        {/* Name / bio / website */}
        <div className="flex items-center gap-2">
          <h1 className="text-lg font-bold text-gray-900">{profile.username}</h1>
          {profile.is_online && !profile.is_self && (
            <span className="text-xs font-medium text-green-500">● Active now</span>
          )}
        </div>
        {(profile.first_name || profile.last_name) && (
          <p className="text-sm text-gray-600">
            {profile.first_name} {profile.last_name}
          </p>
        )}
        {profile.bio && (
          <p className="mt-1.5 text-sm leading-snug text-gray-700">{profile.bio}</p>
        )}
        {profile.website && (
          <a
            href={profile.website}
            target="_blank"
            rel="noreferrer"
            className="mt-1 block truncate text-sm font-medium text-pink-500 hover:underline"
          >
            🔗 {profile.website.replace(/^https?:\/\//, "")}
          </a>
        )}

        {/* Stats */}
        <div className="mt-4 flex gap-6">
          {[
            { label: "Posts",     value: profile.posts_count },
            { label: "Followers", value: profile.followers_count, to: `/users/${profile.id}/followers` },
            { label: "Following", value: profile.following_count, to: `/users/${profile.id}/following` },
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

        {/* Profile completion — own profile only */}
        {profile.is_self && (
          <CompletionBar percent={profile.completion_percent || 0} />
        )}
      </div>
    </div>
  );
}
