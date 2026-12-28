// One row in the search results and follower/following lists.

import { Link } from "react-router-dom";

import Avatar from "./Avatar";

export default function UserCard({ user }) {
  return (
    <div className="mb-2 flex items-center gap-3 rounded-lg border border-gray-200 bg-white p-4">
      <Link to={`/users/${user.id}`}>
        <Avatar user={user} className="h-12 w-12" />
      </Link>
      <div>
        <Link
          to={`/users/${user.id}`}
          className="font-medium text-gray-900 hover:underline"
        >
          {user.username}
        </Link>
        <p className="text-sm text-gray-500">View profile</p>
      </div>
    </div>
  );
}
