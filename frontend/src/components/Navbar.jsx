import { useState } from "react";
import { Link, NavLink, useNavigate } from "react-router-dom";

import { useAuth } from "../context/AuthContext";
import Avatar from "./Avatar";

/* SVG icon helpers — inline to keep dependencies minimal */
function HomeIcon({ active }) {
  return (
    <svg viewBox="0 0 24 24" className="h-6 w-6" fill={active ? "currentColor" : "none"} stroke="currentColor" strokeWidth={active ? 0 : 2}>
      <path strokeLinecap="round" strokeLinejoin="round" d="M3 12l9-9 9 9M5 10v9a1 1 0 001 1h4v-5h4v5h4a1 1 0 001-1v-9" />
    </svg>
  );
}
function SearchIcon() {
  return (
    <svg viewBox="0 0 24 24" className="h-6 w-6" fill="none" stroke="currentColor" strokeWidth={2}>
      <circle cx="11" cy="11" r="8" /><path strokeLinecap="round" d="M21 21l-4.35-4.35" />
    </svg>
  );
}
function PlusIcon() {
  return (
    <svg viewBox="0 0 24 24" className="h-6 w-6" fill="none" stroke="currentColor" strokeWidth={2}>
      <rect x="3" y="3" width="18" height="18" rx="3" /><path strokeLinecap="round" d="M12 8v8M8 12h8" />
    </svg>
  );
}
function BellIcon({ active }) {
  return (
    <svg viewBox="0 0 24 24" className="h-6 w-6" fill={active ? "currentColor" : "none"} stroke="currentColor" strokeWidth={active ? 0 : 2}>
      <path strokeLinecap="round" strokeLinejoin="round" d="M15 17h5l-1.405-1.405A2.032 2.032 0 0118 14.158V11a6.002 6.002 0 00-4-5.659V5a2 2 0 10-4 0v.341C7.67 6.165 6 8.388 6 11v3.159c0 .538-.214 1.055-.595 1.436L4 17h5m6 0v1a3 3 0 11-6 0v-1m6 0H9" />
    </svg>
  );
}

export default function Navbar() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const [menuOpen, setMenuOpen] = useState(false);

  async function handleLogout() {
    setMenuOpen(false);
    await logout();
    navigate("/login");
  }

  return (
    <header className="sticky top-0 z-20 border-b border-gray-100 bg-white/95 backdrop-blur-sm">
      <nav className="mx-auto flex h-14 max-w-3xl items-center justify-between px-4">

        {/* Brand */}
        <Link to="/" className="gradient-text text-xl font-black tracking-tight">
          MiniSocial
        </Link>

        {user ? (
          <div className="flex items-center gap-1">
            {/* Nav icons */}
            <NavLink to="/" end title="Home"
              className={({ isActive }) => `flex items-center justify-center rounded-xl p-2 transition-colors ${isActive ? "text-pink-500" : "text-gray-500 hover:text-gray-900 hover:bg-gray-100"}`}>
              {({ isActive }) => <HomeIcon active={isActive} />}
            </NavLink>

            <NavLink to="/search" title="Search"
              className={({ isActive }) => `flex items-center justify-center rounded-xl p-2 transition-colors ${isActive ? "text-pink-500" : "text-gray-500 hover:text-gray-900 hover:bg-gray-100"}`}>
              <SearchIcon />
            </NavLink>

            <NavLink to="/posts/new" title="Create post"
              className={({ isActive }) => `flex items-center justify-center rounded-xl p-2 transition-colors ${isActive ? "text-pink-500" : "text-gray-500 hover:text-gray-900 hover:bg-gray-100"}`}>
              <PlusIcon />
            </NavLink>

            <NavLink to="/notifications" title="Notifications"
              className={({ isActive }) => `flex items-center justify-center rounded-xl p-2 transition-colors ${isActive ? "text-pink-500" : "text-gray-500 hover:text-gray-900 hover:bg-gray-100"}`}>
              {({ isActive }) => <BellIcon active={isActive} />}
            </NavLink>

            {/* Avatar menu */}
            <div className="relative ml-1">
              <button
                type="button"
                onClick={() => setMenuOpen((o) => !o)}
                className="flex items-center rounded-full focus:outline-none focus:ring-2 focus:ring-pink-400 focus:ring-offset-1"
              >
                <Avatar user={user} className="h-8 w-8" ring />
              </button>

              {menuOpen && (
                <div className="absolute right-0 mt-2 w-44 card overflow-hidden shadow-lg z-30">
                  <Link
                    to={`/users/${user.id}`}
                    onClick={() => setMenuOpen(false)}
                    className="flex items-center gap-2 px-4 py-2.5 text-sm text-gray-700 hover:bg-gray-50"
                  >
                    <Avatar user={user} className="h-7 w-7" />
                    <span className="font-medium truncate">{user.username}</span>
                  </Link>
                  <div className="border-t border-gray-100" />
                  <Link
                    to="/profile/edit"
                    onClick={() => setMenuOpen(false)}
                    className="block px-4 py-2.5 text-sm text-gray-700 hover:bg-gray-50"
                  >
                    Edit Profile
                  </Link>
                  <div className="border-t border-gray-100" />
                  <button
                    type="button"
                    onClick={handleLogout}
                    className="w-full px-4 py-2.5 text-left text-sm text-red-600 hover:bg-red-50"
                  >
                    Log out
                  </button>
                </div>
              )}
            </div>
          </div>
        ) : (
          <div className="flex items-center gap-3">
            <Link to="/login" className="text-sm font-medium text-gray-700 hover:text-gray-900">
              Log in
            </Link>
            <Link to="/register" className="btn-gradient rounded-lg px-4 py-1.5 text-sm font-semibold">
              Sign up
            </Link>
          </div>
        )}
      </nav>
    </header>
  );
}
