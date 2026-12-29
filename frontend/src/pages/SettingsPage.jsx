import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { api } from "../api/client";
import { useAuth } from "../context/AuthContext";

export default function SettingsPage() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const [profile, setProfile] = useState(null);
  const [showDeleteConfirm, setShowDeleteConfirm] = useState(false);
  const [deleting, setDeleting] = useState(false);

  useEffect(() => {
    api("/users/me/").then(setProfile).catch(() => {});
  }, []);

  async function handleDeleteAccount() {
    setDeleting(true);
    try { await api("/auth/delete-account/", { method: "DELETE" }); await logout(); navigate("/login"); }
    catch { alert("Could not delete account."); setDeleting(false); }
  }

  const Section = ({ title, children }) => (
    <div className="card mb-4 overflow-hidden">
      <div className="border-b border-gray-100 px-5 py-3">
        <h2 className="text-xs font-bold uppercase tracking-widest text-gray-400">{title}</h2>
      </div>
      <div className="divide-y divide-gray-50">{children}</div>
    </div>
  );

  const Row = ({ to, label, icon, red = false, onClick, badge }) => {
    const cls = `flex items-center gap-3 px-5 py-3.5 text-sm transition-colors w-full text-left ${red ? "text-red-600 hover:bg-red-50" : "text-gray-700 hover:bg-gray-50"}`;
    const content = <><span className="text-lg">{icon}</span><span className="flex-1">{label}</span>{badge && <span className="rounded-full bg-pink-500 px-2 py-0.5 text-xs font-bold text-white">{badge}</span>}{!onClick && <span className="text-gray-300">›</span>}</>;
    if (onClick) return <button type="button" onClick={onClick} className={cls}>{content}</button>;
    return <Link to={to} className={cls}>{content}</Link>;
  };

  return (
    <div className="mx-auto max-w-sm">
      <h1 className="mb-5 text-xl font-bold text-gray-900">Settings</h1>

      <Section title="Account">
        <Row to="/profile/edit"    icon="✏️"  label="Edit Profile" />
        <Row to="/change-password" icon="🔑"  label="Change Password" />
        {profile?.is_private !== undefined && (
          <div className="flex items-center gap-3 px-5 py-3.5 text-sm text-gray-700">
            <span className="text-lg">🔒</span>
            <span className="flex-1">Private Account</span>
            <PrivateToggle isPrivate={profile?.is_private} />
          </div>
        )}
      </Section>

      <Section title="Security">
        <Row to="/2fa-setup"       icon="🛡️"  label={profile?.totp_enabled ? "2FA Enabled ✅" : "Enable Two-Factor Auth"} />
        <Row to="/follow-requests" icon="👥"  label="Follow Requests" />
      </Section>

      <Section title="Content">
        <Row to="/posts/saved"       icon="🔖" label="Saved Posts" />
        <Row to="/recently-viewed"   icon="👁️" label="Recently Viewed" />
        <Row to="/suggestions"       icon="🤝" label="Suggestions for You" />
      </Section>

      <Section title="Danger Zone">
        <Row icon="🗑️" label="Delete Account" red onClick={() => setShowDeleteConfirm(true)} />
      </Section>

      {showDeleteConfirm && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 px-4">
          <div className="card w-full max-w-sm p-6">
            <div className="text-center mb-4">
              <div className="text-4xl mb-2">⚠️</div>
              <h3 className="font-bold text-gray-900">Delete Account?</h3>
              <p className="text-sm text-gray-500 mt-1">This will permanently delete everything. Cannot be undone.</p>
            </div>
            <div className="flex gap-3">
              <button onClick={() => setShowDeleteConfirm(false)} className="flex-1 rounded-xl border border-gray-200 py-2.5 text-sm font-semibold text-gray-600">Cancel</button>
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

function PrivateToggle({ isPrivate }) {
  const [value, setValue] = useState(Boolean(isPrivate));
  const [saving, setSaving] = useState(false);

  async function toggle() {
    setSaving(true);
    try {
      const form = new FormData();
      form.append("is_private", !value ? "true" : "false");
      await api("/users/me/", { method: "PATCH", form });
      setValue(v => !v);
    } catch { alert("Could not update."); } finally { setSaving(false); }
  }

  return (
    <button type="button" onClick={toggle} disabled={saving}
      className={`relative h-6 w-11 rounded-full transition-colors disabled:opacity-50 ${value ? "bg-pink-500" : "bg-gray-300"}`}>
      <div className={`absolute top-0.5 h-5 w-5 rounded-full bg-white shadow transition-transform ${value ? "translate-x-5" : "translate-x-0.5"}`} />
    </button>
  );
}
