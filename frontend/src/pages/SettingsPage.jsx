// Settings page — links to change password, delete account, etc.
import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { api } from "../api/client";
import { useAuth } from "../context/AuthContext";

export default function SettingsPage() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const [showDeleteConfirm, setShowDeleteConfirm] = useState(false);
  const [deleting, setDeleting] = useState(false);

  async function handleDeleteAccount() {
    setDeleting(true);
    try {
      await api("/auth/delete-account/", { method: "DELETE" });
      await logout();
      navigate("/login");
    } catch {
      alert("Could not delete account. Please try again.");
      setDeleting(false);
    }
  }

  const Section = ({ title, children }) => (
    <div className="card mb-4 overflow-hidden">
      <div className="border-b border-gray-100 px-5 py-3">
        <h2 className="text-xs font-bold uppercase tracking-widest text-gray-400">{title}</h2>
      </div>
      <div className="divide-y divide-gray-50">{children}</div>
    </div>
  );

  const Row = ({ to, label, icon, red = false, onClick }) => {
    const cls = `flex items-center gap-3 px-5 py-3.5 text-sm ${red ? "text-red-600 hover:bg-red-50" : "text-gray-700 hover:bg-gray-50"} transition-colors`;
    if (onClick) return (
      <button type="button" onClick={onClick} className={`w-full text-left ${cls}`}>
        <span className="text-lg">{icon}</span> {label}
      </button>
    );
    return (
      <Link to={to} className={cls}>
        <span className="text-lg">{icon}</span> {label}
        <span className="ml-auto text-gray-300">›</span>
      </Link>
    );
  };

  return (
    <div className="mx-auto max-w-sm">
      <h1 className="mb-5 text-xl font-bold text-gray-900">Settings</h1>

      <Section title="Account">
        <Row to="/profile/edit" icon="✏️" label="Edit Profile" />
        <Row to="/change-password" icon="🔑" label="Change Password" />
      </Section>

      <Section title="Content">
        <Row to="/posts/saved" icon="🔖" label="Saved Posts" />
      </Section>

      <Section title="Danger Zone">
        <Row icon="🗑️" label="Delete Account" red onClick={() => setShowDeleteConfirm(true)} />
      </Section>

      {/* Delete confirmation modal */}
      {showDeleteConfirm && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 px-4">
          <div className="card w-full max-w-sm p-6">
            <div className="text-center mb-4">
              <div className="text-4xl mb-2">⚠️</div>
              <h3 className="font-bold text-gray-900">Delete Account?</h3>
              <p className="text-sm text-gray-500 mt-1">
                This will permanently delete your account, all posts, and all data.
                This cannot be undone.
              </p>
            </div>
            <div className="flex gap-3">
              <button onClick={() => setShowDeleteConfirm(false)}
                className="flex-1 rounded-xl border border-gray-200 py-2.5 text-sm font-semibold text-gray-600 hover:bg-gray-50">
                Cancel
              </button>
              <button onClick={handleDeleteAccount} disabled={deleting}
                className="flex-1 rounded-xl bg-red-500 py-2.5 text-sm font-semibold text-white hover:bg-red-600 disabled:opacity-50">
                {deleting ? "Deleting…" : "Yes, Delete"}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
