import { Link } from "react-router-dom";
import Avatar from "./Avatar";

const VERB_TEXT = {
  like: "❤️ liked your post",
  comment: "💬 commented on your post",
  follow: "👤 started following you",
};

export default function NotificationCard({ notification, onRead }) {
  const text = VERB_TEXT[notification.verb] || notification.verb;

  return (
    <div
      className={`card mb-2 flex items-center gap-3 p-3 transition-colors ${
        notification.is_read ? "" : "border-l-4 border-l-pink-400 bg-pink-50/40"
      }`}
    >
      <Link to={`/users/${notification.actor.id}`} className="flex-shrink-0">
        <Avatar user={notification.actor} className="h-10 w-10" />
      </Link>
      <div className="flex-1 min-w-0 text-sm">
        <p className="text-gray-800 leading-snug">
          <Link to={`/users/${notification.actor.id}`} className="font-semibold hover:underline">
            {notification.actor.username}
          </Link>
          {"  "}{text}
        </p>
        {notification.post?.caption && (
          <p className="mt-0.5 text-xs text-gray-400 truncate">
            "{notification.post.caption.slice(0, 60)}"
          </p>
        )}
      </div>
      {!notification.is_read && (
        <button
          type="button"
          onClick={() => onRead(notification.id)}
          className="flex-shrink-0 rounded-full bg-pink-100 px-3 py-1 text-xs font-semibold text-pink-600 hover:bg-pink-200"
        >
          Mark read
        </button>
      )}
    </div>
  );
}
