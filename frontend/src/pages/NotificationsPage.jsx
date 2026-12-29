import NotificationCard from "../components/NotificationCard";
import { api } from "../api/client";
import { usePaginatedList } from "../hooks/usePaginatedList";

export default function NotificationsPage() {
  const notifications = usePaginatedList("/notifications/");

  const unreadCount = notifications.items.filter((n) => !n.is_read).length;

  async function markRead(id) {
    try {
      const updated = await api(`/notifications/${id}/read/`, { method: "PATCH" });
      notifications.setItems((prev) =>
        prev.map((n) => (n.id === updated.id ? updated : n))
      );
    } catch {
      alert("Could not mark as read.");
    }
  }

  async function markAllRead() {
    const unread = notifications.items.filter((n) => !n.is_read);
    await Promise.allSettled(
      unread.map((n) =>
        api(`/notifications/${n.id}/read/`, { method: "PATCH" }).then((updated) =>
          notifications.setItems((prev) =>
            prev.map((item) => (item.id === updated.id ? updated : item))
          )
        )
      )
    );
  }

  return (
    <div>
      {/* Header */}
      <div className="mb-5 flex items-center justify-between">
        <div>
          <h1 className="text-xl font-bold text-gray-900">Notifications</h1>
          {unreadCount > 0 && (
            <p className="text-xs text-pink-500 font-medium">{unreadCount} unread</p>
          )}
        </div>
        {unreadCount > 0 && (
          <button
            type="button"
            onClick={markAllRead}
            className="rounded-full border border-gray-200 px-3 py-1.5 text-xs font-semibold text-gray-600 hover:bg-gray-50"
          >
            Mark all read
          </button>
        )}
      </div>

      {/* Loading */}
      {notifications.loading && notifications.items.length === 0 && (
        <div className="flex justify-center py-16">
          <div className="h-8 w-8 animate-spin rounded-full border-4 border-pink-200 border-t-pink-500" />
        </div>
      )}

      {/* Error */}
      {notifications.error && (
        <div className="card border-red-100 bg-red-50 p-4 text-sm text-red-600">
          Could not load notifications.
        </div>
      )}

      {/* Empty */}
      {!notifications.loading && !notifications.error && notifications.items.length === 0 && (
        <div className="card p-12 text-center">
          <div className="mx-auto mb-3 text-4xl">🔔</div>
          <p className="font-semibold text-gray-700">All caught up!</p>
          <p className="mt-1 text-sm text-gray-400">
            Likes, comments and new followers will appear here.
          </p>
        </div>
      )}

      {/* List */}
      {notifications.items.map((n) => (
        <NotificationCard key={n.id} notification={n} onRead={markRead} />
      ))}

      {notifications.loading && notifications.items.length > 0 && (
        <div className="flex justify-center py-4">
          <div className="h-6 w-6 animate-spin rounded-full border-4 border-pink-200 border-t-pink-500" />
        </div>
      )}

      {!notifications.loading && notifications.hasMore && (
        <button
          type="button"
          onClick={notifications.loadMore}
          className="card mt-2 w-full py-3 text-sm font-semibold text-pink-500 hover:bg-pink-50"
        >
          Load more ↓
        </button>
      )}
    </div>
  );
}
