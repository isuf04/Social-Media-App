import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { api } from "../api/client";
import { useAuth } from "../context/AuthContext";
import Avatar from "../components/Avatar";

// ── Private Account toggle ─────────────────────────────────────────────────
function PrivateToggle({ isPrivate }) {
  const [value, setValue] = useState(Boolean(isPrivate));
  const [saving, setSaving] = useState(false);

  async function toggle() {
    setSaving(true);
    try {
      const form = new FormData();
      form.append("is_private", !value ? "true" : "false");
      await api("/users/me/", { method: "PATCH", form });
      setValue((v) => !v);
    } catch {
      alert("Could not update.");
    } finally {
      setSaving(false);
    }
  }

  return (
    <button
      type="button"
      onClick={toggle}
      disabled={saving}
      className={`relative h-6 w-11 rounded-full transition-colors disabled:opacity-50 ${
        value ? "bg-pink-500" : "bg-gray-300"
      }`}
    >
      <div
        className={`absolute top-0.5 h-5 w-5 rounded-full bg-white shadow transition-transform ${
          value ? "translate-x-5" : "translate-x-0.5"
        }`}
      />
    </button>
  );
}

// ── Muted users list ───────────────────────────────────────────────────────
function MutedUsersList() {
  const [users, setUsers]   = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    // Fetch muted users (via user list endpoint won't work directly — we show
    // what we can track locally; a full muted list endpoint can be added later)
    setLoading(false);
  }, []);

  async function unmute(userId) {
    try {
      await api(`/users/${userId}/mute/`, { method: "DELETE" });
      setUsers((prev) => prev.filter((u) => u.id !== userId));
    } catch {
      alert("Could not unmute.");
    }
  }

  if (loading) return <p className="px-5 py-3 text-sm text-gray-400">Loading…</p>;
  if (users.length === 0)
    return <p className="px-5 py-3 text-sm text-gray-400">No muted users.</p>;

  return (
    <ul>
      {users.map((u) => (
        <li key={u.id} className="flex items-center gap-3 px-5 py-3">
          <Avatar user={u} className="h-9 w-9" />
          <Link to={`/users/${u.id}`} className="flex-1 text-sm font-medium text-gray-800">
            {u.username}
          </Link>
          <button
            onClick={() => unmute(u.id)}
            className="text-xs font-semibold text-orange-500 hover:text-orange-700"
          >
            Unmute
          </button>
        </li>
      ))}
    </ul>
  );
}

// ── Main page ──────────────────────────────────────────────────────────────
export default function SettingsPage() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const [profile, setProfile]           = useState(null);
  const [showDeleteConfirm, setShowDeleteConfirm] = useState(false);
  const [showMuted, setShowMuted]       = useState(false);
  const [deleting, setDeleting]         = useState(false);

  useEffect(() => {
    api("/users/me/").then(setProfile).catch(() => {});
  }, []);

  async function handleDeleteAccount() {
    setDeleting(true);
    try {
      await api("/auth/delete-account/", { method: "DELETE" });
      await logout();
      navigate("/login");
    } catch {
      alert("Could not delete account.");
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

  const Row = ({ to, label, icon, red = false, onClick, right }) => {
    const cls = `flex w-full items-center gap-3 px-5 py-3.5 text-left text-sm transition-colors ${
      red ? "text-red-600 hover:bg-red-50" : "text-gray-700 hover:bg-gray-50"
    }`;
    const content = (
      <>
        <span className="text-lg">{icon}</span>
        <span className="flex-1">{label}</span>
        {right || <span className="text-gray-300">›</span>}
      </>
    );
    if (onClick)
      return (
        <button type="button" onClick={onClick} className={cls}>
          {content}
        </button>
      );
    return (
      <Link to={to} className={cls}>
        {content}
      </Link>
    );
  };

  return (
    <div className="mx-auto max-w-sm">
      <h1 className="mb-5 text-xl font-bold text-gray-900">Settings</h1>

      <Section title="Account">
        <Row to="/profile/edit"   icon="✏️" label="Edit Profile" />
        <Row to="/change-password" icon="🔑" label="Change Password" />
        <div className="flex items-center gap-3 px-5 py-3.5 text-sm text-gray-700">
          <span className="text-lg">🔒</span>
          <span className="flex-1">Private Account</span>
          {profile && <PrivateToggle isPrivate={profile.is_private} />}
        </div>
      </Section>

      {/* Profile completion card */}
      {profile && profile.completion_percent < 100 && (
        <div className="card mb-4 p-4">
          <div className="mb-2 flex items-center justify-between">
            <p className="text-sm font-semibold text-gray-800">
              Profile {profile.completion_percent}% complete
            </p>
            <Link to="/profile/edit" className="text-xs font-semibold text-pink-500">
              Improve →
            </Link>
          </div>
          <div className="h-2 w-full overflow-hidden rounded-full bg-gray-100">
            <div
              className="h-2 rounded-full bg-gradient-to-r from-orange-400 to-pink-500 transition-all"
              style={{ width: `${profile.completion_percent}%` }}
            />
          </div>
          <p className="mt-1.5 text-xs text-gray-400">
            Add bio, avatar, website, first and last name to complete your profile.
          </p>
        </div>
      )}

      <Section title="Security">
        <Row
          to="/2fa-setup"
          icon="🛡️"
          label={profile?.totp_enabled ? "2FA Enabled ✅" : "Enable Two-Factor Auth"}
        />
        <Row to="/follow-requests" icon="👥" label="Follow Requests" />
      </Section>

      <Section title="Content">
        <Row to="/posts/saved"     icon="🔖" label="Saved Posts" />
        <Row to="/recently-viewed" icon="👁️" label="Recently Viewed" />
        <Row to="/suggestions"     icon="🤝" label="Suggestions for You" />
        <Row
          icon="🔇"
          label="Muted Users"
          onClick={() => setShowMuted((v) => !v)}
          right={<span className="text-gray-300">{showMuted ? "▲" : "▼"}</span>}
        />
        {showMuted && <MutedUsersList />}
      </Section>

      <Section title="Danger Zone">
        <Row
          icon="🗑️"
          label="Delete Account"
          red
          onClick={() => setShowDeleteConfirm(true)}
        />
      </Section>

      {/* Delete confirmation modal */}
      {showDeleteConfirm && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 px-4">
          <div className="card w-full max-w-sm p-6">
            <div className="mb-4 text-center">
              <div className="mb-2 text-4xl">⚠️</div>
              <h3 className="font-bold text-gray-900">Delete Account?</h3>
              <p className="mt-1 text-sm text-gray-500">
                This will permanently delete everything. Cannot be undone.
              </p>
            </div>
            <div className="flex gap-3">
              <button
                onClick={() => setShowDeleteConfirm(false)}
                className="flex-1 rounded-xl border border-gray-200 py-2.5 text-sm font-semibold text-gray-600"
              >
                Cancel
              </button>
              <button
                onClick={handleDeleteAccount}
                disabled={deleting}
                className="flex-1 rounded-xl bg-red-500 py-2.5 text-sm font-semibold text-white hover:bg-red-600 disabled:opacity-50"
              >
                {deleting ? "Deleting…" : "Yes, Delete"}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
