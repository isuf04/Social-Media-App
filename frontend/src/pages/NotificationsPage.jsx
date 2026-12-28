// The visitor's own notifications with a per-item "mark read" action.

import NotificationCard from "../components/NotificationCard";
import { api } from "../api/client";
import { usePaginatedList } from "../hooks/usePaginatedList";

export default function NotificationsPage() {
  const notifications = usePaginatedList("/notifications/");

  async function markRead(notificationId) {
    try {
      const updated = await api(`/notifications/${notificationId}/read/`, {
        method: "PATCH",
      });
      notifications.setItems((current) =>
        current.map((item) => (item.id === updated.id ? updated : item))
      );
    } catch {
      alert("The notification could not be marked as read.");
    }
  }

  return (
    <section>
      <h1 className="mb-4 text-lg font-semibold text-gray-900">Notifications</h1>

      {notifications.error && (
        <p className="rounded-lg border border-red-200 bg-red-50 p-4 text-sm text-red-700">
          Notifications could not be loaded.
        </p>
      )}

      {!notifications.loading && notifications.items.length === 0 && (
        <div className="rounded-lg border border-gray-200 bg-white p-8 text-center text-sm text-gray-600">
          Nothing here yet. Likes, comments and new followers will appear in
          this list.
        </div>
      )}

      {notifications.items.map((notification) => (
        <NotificationCard
          key={notification.id}
          notification={notification}
          onRead={markRead}
        />
      ))}

      {notifications.loading && (
        <p className="text-center text-sm text-gray-400">Loading…</p>
      )}
      {notifications.hasMore && (
        <button
          type="button"
          onClick={notifications.loadMore}
          className="w-full rounded-md border border-gray-300 bg-white py-2 text-sm font-medium text-gray-700"
        >
          Load more notifications
        </button>
      )}
    </section>
  );
}
