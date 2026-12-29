// Change password page
import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { api } from "../api/client";

export default function ChangePasswordPage() {
  const navigate = useNavigate();
  const [form, setForm] = useState({ old_password: "", new_password: "", confirm: "" });
  const [showPass, setShowPass] = useState(false);
  const [error, setError] = useState(null);
  const [success, setSuccess] = useState(false);
  const [submitting, setSubmitting] = useState(false);

  const set = (k) => (e) => setForm((f) => ({ ...f, [k]: e.target.value }));

  async function handleSubmit(e) {
    e.preventDefault();
    setError(null);
    if (form.new_password !== form.confirm) return setError("New passwords don't match.");
    if (form.new_password.length < 8) return setError("New password needs at least 8 characters.");
    setSubmitting(true);
    try {
      await api("/auth/change-password/", {
        method: "POST",
        json: { old_password: form.old_password, new_password: form.new_password },
      });
      setSuccess(true);
      setTimeout(() => navigate("/"), 2000);
    } catch (err) {
      const d = err.data;
      if (d?.old_password) setError(d.old_password[0]);
      else if (d?.new_password) setError(d.new_password[0]);
      else setError("Could not change password. Try again.");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="mx-auto max-w-sm">
      <h1 className="mb-5 text-xl font-bold text-gray-900">Change Password</h1>

      <div className="card p-6">
        {success ? (
          <div className="text-center py-6">
            <div className="text-4xl mb-3">✅</div>
            <p className="font-semibold text-green-600">Password changed!</p>
            <p className="text-sm text-gray-400 mt-1">Redirecting…</p>
          </div>
        ) : (
          <form onSubmit={handleSubmit} className="space-y-4">
            {[
              { key: "old_password", label: "Current Password" },
              { key: "new_password", label: "New Password" },
              { key: "confirm", label: "Confirm New Password" },
            ].map(({ key, label }) => (
              <div key={key}>
                <label className="mb-1.5 block text-xs font-semibold uppercase tracking-wide text-gray-500">
                  {label}
                </label>
                <div className="relative">
                  <input
                    type={showPass ? "text" : "password"}
                    value={form[key]}
                    onChange={set(key)}
                    required
                    className="input-field pr-14"
                  />
                  {key === "old_password" && (
                    <button type="button" onClick={() => setShowPass(v => !v)}
                      className="absolute right-3 top-1/2 -translate-y-1/2 text-xs text-gray-400">
                      {showPass ? "Hide" : "Show"}
                    </button>
                  )}
                </div>
              </div>
            ))}

            {error && (
              <div className="rounded-xl bg-red-50 border border-red-100 px-4 py-2.5 text-sm text-red-600">
                {error}
              </div>
            )}

            <div className="flex gap-3 pt-1">
              <button type="button" onClick={() => navigate(-1)}
                className="flex-1 rounded-xl border border-gray-200 py-2.5 text-sm font-semibold text-gray-600 hover:bg-gray-50">
                Cancel
              </button>
              <button type="submit" disabled={submitting}
                className="flex-1 btn-gradient rounded-xl py-2.5 text-sm font-semibold">
                {submitting ? "Saving…" : "Change Password"}
              </button>
            </div>
          </form>
        )}
      </div>
    </div>
  );
}
