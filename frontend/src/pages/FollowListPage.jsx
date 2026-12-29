import { Link, useParams } from "react-router-dom";
import UserCard from "../components/UserCard";
import { usePaginatedList } from "../hooks/usePaginatedList";

export default function FollowListPage({ mode }) {
  const { userId } = useParams();
  const list = usePaginatedList(`/users/${userId}/${mode}/`);
  const heading = mode === "followers" ? "Followers" : "Following";
  const emptyMsg = mode === "followers" ? "No followers yet" : "Not following anyone yet";

  return (
    <div>
      {/* Header */}
      <div className="mb-5 flex items-center gap-3">
        <Link
          to={`/users/${userId}`}
          className="flex items-center gap-1 rounded-full border border-gray-200 bg-white px-3 py-1.5 text-sm font-medium text-gray-600 hover:bg-gray-50"
        >
          ← Back
        </Link>
        <h1 className="text-xl font-bold text-gray-900">{heading}</h1>
      </div>

      {/* Loading */}
      {list.loading && list.items.length === 0 && (
        <div className="flex justify-center py-16">
          <div className="h-8 w-8 animate-spin rounded-full border-4 border-pink-200 border-t-pink-500" />
        </div>
      )}

      {/* Error */}
      {list.error && (
        <div className="card border-red-100 bg-red-50 p-4 text-sm text-red-600">
          Could not load list.
        </div>
      )}

      {/* Empty */}
      {!list.loading && !list.error && list.items.length === 0 && (
        <div className="card p-10 text-center">
          <div className="mx-auto mb-3 text-3xl">👥</div>
          <p className="font-semibold text-gray-700">{emptyMsg}</p>
        </div>
      )}

      {/* List */}
      {list.items.map((u) => (
        <UserCard key={u.id} user={u} />
      ))}

      {!list.loading && list.hasMore && (
        <button
          type="button"
          onClick={list.loadMore}
          className="card mt-2 w-full py-3 text-sm font-semibold text-pink-500 hover:bg-pink-50"
        >
          Load more ↓
        </button>
      )}
    </div>
  );
}
