// Shared page for a user's followers and following lists. The `mode` prop
// decides which endpoint is used; both lists render the same UserCard rows.

import { Link, useParams } from "react-router-dom";

import UserCard from "../components/UserCard";
import { usePaginatedList } from "../hooks/usePaginatedList";

export default function FollowListPage({ mode }) {
  const { userId } = useParams();
  const list = usePaginatedList(`/users/${userId}/${mode}/`);

  const heading = mode === "followers" ? "Followers" : "Following";

  return (
    <section>
      <div className="mb-4 flex items-center gap-3">
        <Link
          to={`/users/${userId}`}
          className="text-sm font-medium text-blue-600"
        >
          ← Back to profile
        </Link>
        <h1 className="text-lg font-semibold text-gray-900">{heading}</h1>
      </div>

      {list.error && (
        <p className="rounded-lg border border-red-200 bg-red-50 p-4 text-sm text-red-700">
          The list could not be loaded.
        </p>
      )}

      {!list.loading && list.items.length === 0 && (
        <div className="rounded-lg border border-gray-200 bg-white p-8 text-center text-sm text-gray-600">
          Nobody {mode === "followers" ? "follows this user yet" : "is followed yet"}.
        </div>
      )}

      {list.items.map((listUser) => (
        <UserCard key={listUser.id} user={listUser} />
      ))}

      {list.loading && <p className="text-center text-sm text-gray-400">Loading…</p>}
      {list.hasMore && (
        <button
          type="button"
          onClick={list.loadMore}
          className="w-full rounded-md border border-gray-300 bg-white py-2 text-sm font-medium text-gray-700"
        >
          Load more users
        </button>
      )}
    </section>
  );
}
