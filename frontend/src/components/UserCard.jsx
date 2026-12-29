import { Link } from "react-router-dom";
import Avatar from "./Avatar";

export default function UserCard({ user }) {
  return (
    <Link
      to={`/users/${user.id}`}
      className="card mb-2 flex items-center gap-3 p-3 hover:shadow-md transition-shadow"
    >
      <Avatar user={user} className="h-11 w-11" ring />
      <div className="min-w-0">
        <p className="font-semibold text-sm text-gray-900 truncate">{user.username}</p>
        <p className="text-xs text-gray-400">View profile →</p>
      </div>
    </Link>
  );
}
