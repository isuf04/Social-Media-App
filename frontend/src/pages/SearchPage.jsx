import { useEffect, useState } from "react";
import UserCard from "../components/UserCard";
import { usePaginatedList } from "../hooks/usePaginatedList";

function SearchIcon() {
  return (
    <svg viewBox="0 0 24 24" className="h-5 w-5 text-gray-400" fill="none" stroke="currentColor" strokeWidth={2}>
      <circle cx="11" cy="11" r="8" /><path strokeLinecap="round" d="M21 21l-4.35-4.35" />
    </svg>
  );
}

export default function SearchPage() {
  const [term, setTerm] = useState("");
  const [debouncedTerm, setDebouncedTerm] = useState("");

  useEffect(() => {
    const timer = setTimeout(() => setDebouncedTerm(term.trim()), 300);
    return () => clearTimeout(timer);
  }, [term]);

  const path = `/users/search/?q=${encodeURIComponent(debouncedTerm)}`;
  const results = usePaginatedList(path);

  return (
    <div>
      {/* Header */}
      <div className="mb-5">
        <h1 className="text-xl font-bold text-gray-900">Search</h1>
        <p className="text-xs text-gray-400">Find people to follow</p>
      </div>

      {/* Search box */}
      <div className="card mb-5 flex items-center gap-3 px-4 py-3">
        <SearchIcon />
        <input
          type="search"
          value={term}
          onChange={(e) => setTerm(e.target.value)}
          placeholder="Search by username…"
          autoFocus
          className="flex-1 bg-transparent text-sm text-gray-800 placeholder-gray-400 outline-none"
        />
        {term && (
          <button
            type="button"
            onClick={() => setTerm("")}
            className="text-gray-400 hover:text-gray-600"
          >
            ✕
          </button>
        )}
      </div>

      {/* Loading */}
      {results.loading && (
        <div className="flex justify-center py-8">
          <div className="h-8 w-8 animate-spin rounded-full border-4 border-pink-200 border-t-pink-500" />
        </div>
      )}

      {/* Error */}
      {results.error && (
        <div className="card border-red-100 bg-red-50 p-4 text-sm text-red-600">
          Search failed. Please try again.
        </div>
      )}

      {/* No results */}
      {!results.loading && !results.error && results.items.length === 0 && debouncedTerm && (
        <div className="card p-10 text-center">
          <div className="mx-auto mb-3 text-3xl">🔍</div>
          <p className="font-semibold text-gray-700">No results for "{debouncedTerm}"</p>
          <p className="mt-1 text-sm text-gray-400">Try a different username.</p>
        </div>
      )}

      {/* Empty prompt */}
      {!results.loading && !results.error && results.items.length === 0 && !debouncedTerm && (
        <div className="card p-10 text-center">
          <div className="mx-auto mb-3 text-3xl">👥</div>
          <p className="text-sm text-gray-500">Start typing to search for people</p>
        </div>
      )}

      {/* Results */}
      <div>
        {results.items.map((u) => (
          <UserCard key={u.id} user={u} />
        ))}
      </div>

      {!results.loading && results.hasMore && (
        <button
          type="button"
          onClick={results.loadMore}
          className="card mt-2 w-full py-3 text-sm font-semibold text-pink-500 hover:bg-pink-50"
        >
          Load more ↓
        </button>
      )}
    </div>
  );
}
