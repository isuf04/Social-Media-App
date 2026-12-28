// User search by username. Typing updates the query after a short delay so
// the API is not called for every single keystroke.

import { useEffect, useState } from "react";

import UserCard from "../components/UserCard";
import { usePaginatedList } from "../hooks/usePaginatedList";

export default function SearchPage() {
  const [term, setTerm] = useState("");
  const [debouncedTerm, setDebouncedTerm] = useState("");

  useEffect(() => {
    const timer = setTimeout(() => setDebouncedTerm(term.trim()), 300);
    return () => clearTimeout(timer);
  }, [term]);

  const searchPath = `/users/search/?q=${encodeURIComponent(debouncedTerm)}`;
  const results = usePaginatedList(searchPath);

  return (
    <section>
      <h1 className="mb-4 text-lg font-semibold text-gray-900">Search users</h1>

      <input
        type="search"
        value={term}
        onChange={(event) => setTerm(event.target.value)}
        placeholder="Search by username…"
        className="w-full rounded-md border border-gray-300 px-3 py-2 text-sm focus:outline-none focus:ring-1 focus:ring-blue-500"
      />

      {results.error && (
        <p className="mt-4 rounded-lg border border-red-200 bg-red-50 p-4 text-sm text-red-700">
          The search failed.
        </p>
      )}

      {!results.loading && results.items.length === 0 && debouncedTerm && (
        <p className="mt-4 text-center text-sm text-gray-500">
          No users match “{debouncedTerm}”.
        </p>
      )}

      <div className="mt-4">
        {results.items.map((foundUser) => (
          <UserCard key={foundUser.id} user={foundUser} />
        ))}
      </div>

      {results.loading && (
        <p className="text-center text-sm text-gray-400">Loading…</p>
      )}
      {results.hasMore && (
        <button
          type="button"
          onClick={results.loadMore}
          className="w-full rounded-md border border-gray-300 bg-white py-2 text-sm font-medium text-gray-700"
        >
          Load more users
        </button>
      )}
    </section>
  );
}
