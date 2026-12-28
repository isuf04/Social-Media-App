// One row of the notifications page, colored blue while unread.

import { Link } from "react-router-dom";

import Avatar from "./Avatar";

const VERB_TEXT = {
  like: "liked your post",
  comment: "commented on your post",
  follow: "started following you",
};

export default function NotificationCard({ notification, onRead }) {
  const verbText = VERB_TEXT[notification.verb] || notification.verb;
  const postCaption = notification.post ? notification.post.caption : null;

  return (
    <div
      className={`mb-2 flex items-center gap-3 rounded-lg border p-4 ${
        notification.is_read
          ? "border-gray-200 bg-white"
          : "border-blue-200 bg-blue-50"
      }`}
    >
      <Avatar user={notification.actor} className="h-10 w-10" />
      <div className="flex-1 text-sm">
        <Link
          to={`/users/${notification.actor.id}`}
          className="font-medium text-gray-900 hover:underline"
        >
          {notification.actor.username}
        </Link>{" "}
        {verbText}
        {postCaption && (
          <span className="block truncate text-gray-500">
            “{postCaption.slice(0, 60)}”
          </span>
        )}
      </div>
      {!notification.is_read && (
        <button
          type="button"
          onClick={() => onRead(notification.id)}
          className="text-xs font-medium text-blue-600"
        >
          Mark read
        </button>
      )}
    </div>
  );
}
