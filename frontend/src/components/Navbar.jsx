// Top navigation for the whole app. Reads the current user from the auth
// context and shows either the app menu or the login/register links.

import { Link, NavLink, useNavigate } from "react-router-dom";

import { useAuth } from "../context/AuthContext";
import Avatar from "./Avatar";

export default function Navbar() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  async function handleLogout() {
    await logout();
    navigate("/login");
  }

  const linkClass = ({ isActive }) =>
    `rounded-md px-3 py-1 text-sm font-medium hover:bg-gray-100 ${
      isActive ? "text-gray-900" : "text-gray-600"
    }`;

  return (
    <header className="sticky top-0 z-10 border-b border-gray-200 bg-white">
      <nav className="mx-auto flex h-14 max-w-3xl items-center justify-between px-4">
        <Link to="/" className="text-lg font-semibold tracking-tight">
          MiniSocial
        </Link>

        {user ? (
          <div className="flex items-center gap-1">
            <NavLink to="/" end className={linkClass}>
              Home
            </NavLink>
            <NavLink to="/search" className={linkClass}>
              Search
            </NavLink>
            <NavLink to="/notifications" className={linkClass}>
              Notifications
            </NavLink>
            <NavLink to="/posts/new" className={linkClass}>
              Create
            </NavLink>
            <Link to={`/users/${user.id}`} title="Your profile">
              <Avatar user={user} className="h-8 w-8" />
            </Link>
            <button
              type="button"
              onClick={handleLogout}
              className="px-2 py-1 text-sm text-gray-500 hover:text-gray-900"
            >
              Logout
            </button>
          </div>
        ) : (
          <div className="flex items-center gap-3 text-sm">
            <Link to="/login" className="font-medium text-blue-600">
              Login
            </Link>
            <Link
              to="/register"
              className="rounded-md bg-blue-600 px-3 py-1 font-medium text-white"
            >
              Register
            </Link>
          </div>
        )}
      </nav>
    </header>
  );
}
