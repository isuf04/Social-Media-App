// Shared list-loading behavior for every paginated endpoint: the feed,
// posts on a profile, comments, search results, notifications and follower
// lists. One hook instead of five copies of the same fetch/page state code.

import { useCallback, useEffect, useState } from "react";

import { api } from "../api/client";

export function usePaginatedList(path) {
  const [items, setItems] = useState([]);
  const [page, setPage] = useState(1);
  const [refreshKey, setRefreshKey] = useState(0);
  const [hasMore, setHasMore] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    let cancelled = false;

    async function load() {
      setLoading(true);
      setError(null);
      try {
        const separator = path.includes("?") ? "&" : "?";
        const data = await api(`${path}${separator}page=${page}`);
        if (cancelled) return;
        setItems((previous) =>
          page === 1 ? data.results : [...previous, ...data.results]
        );
        setHasMore(Boolean(data.next));
      } catch (requestError) {
        if (!cancelled) setError(requestError);
      } finally {
        if (!cancelled) setLoading(false);
      }
    }

    load();
    return () => {
      cancelled = true;
    };
  }, [path, page, refreshKey]);

  const loadMore = useCallback(() => setPage((current) => current + 1), []);

  const reload = useCallback(() => setRefreshKey((key) => key + 1), []);

  return { items, setItems, loading, error, hasMore, loadMore, reload };
}
