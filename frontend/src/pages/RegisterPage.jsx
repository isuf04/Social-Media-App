import { useState } from "react";
import { Link, Navigate, useNavigate } from "react-router-dom";

import { useAuth } from "../context/AuthContext";

export default function RegisterPage() {
  const { user, loading, register } = useAuth();
  const navigate = useNavigate();

  const [form, setForm] = useState({ username: "", email: "", password: "", confirm: "" });
  const [showPass, setShowPass] = useState(false);
  const [error, setError] = useState(null);
  const [submitting, setSubmitting] = useState(false);

  if (!loading && user) return <Navigate to="/" replace />;

  const set = (key) => (e) => setForm((f) => ({ ...f, [key]: e.target.value }));

  async function handleSubmit(e) {
    e.preventDefault();
    setError(null);
    if (form.password !== form.confirm) return setError("Passwords don't match.");
    if (form.password.length < 8) return setError("Password needs at least 8 characters.");
    setSubmitting(true);
    try {
      await register({ username: form.username, email: form.email, password: form.password });
      navigate("/");
    } catch (err) {
      const d = err.data;
      if (d?.username) setError("That username is already taken.");
      else if (d?.email) setError("That email is already registered.");
      else if (d?.password) setError(d.password[0]);
      else setError("Registration failed. Please check your details.");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="flex min-h-[80vh] items-center justify-center px-4">
      <div className="w-full max-w-sm">

        <div className="mb-8 text-center">
          <h1 className="gradient-text text-4xl font-black tracking-tight">MiniSocial</h1>
          <p className="mt-2 text-sm text-gray-500">Sign up to see photos from your friends</p>
        </div>

        <div className="card p-8">
          <form onSubmit={handleSubmit} className="space-y-4">
            {[
              { label: "Username", key: "username", type: "text", placeholder: "choose_a_username" },
              { label: "Email", key: "email", type: "email", placeholder: "you@email.com" },
            ].map(({ label, key, type, placeholder }) => (
              <div key={key}>
                <label className="mb-1.5 block text-xs font-semibold uppercase tracking-wide text-gray-500">
                  {label}
                </label>
                <input
                  type={type}
                  value={form[key]}
                  onChange={set(key)}
                  placeholder={placeholder}
                  required
                  className="input-field"
                />
              </div>
            ))}

            {["password", "confirm"].map((key) => (
              <div key={key}>
                <label className="mb-1.5 block text-xs font-semibold uppercase tracking-wide text-gray-500">
                  {key === "password" ? "Password" : "Confirm Password"}
                </label>
                <div className="relative">
                  <input
                    type={showPass ? "text" : "password"}
                    value={form[key]}
                    onChange={set(key)}
                    placeholder="••••••••"
                    required
                    className="input-field pr-10"
                  />
                  {key === "password" && (
                    <button
                      type="button"
                      onClick={() => setShowPass((v) => !v)}
                      className="absolute right-3 top-1/2 -translate-y-1/2 text-xs text-gray-400"
                    >
                      {showPass ? "Hide" : "Show"}
                    </button>
                  )}
                </div>
              </div>
            ))}

            {error && (
              <div className="rounded-lg bg-red-50 px-3 py-2 text-sm text-red-600 border border-red-100">
                {error}
              </div>
            )}

            <button
              type="submit"
              disabled={submitting}
              className="btn-gradient w-full rounded-lg py-2.5 font-semibold text-sm mt-2"
            >
              {submitting ? "Creating account…" : "Create Account"}
            </button>
          </form>
        </div>

        <div className="card mt-4 p-4 text-center text-sm text-gray-600">
          Already have an account?{" "}
          <Link to="/login" className="font-semibold text-pink-500 hover:text-pink-600">
            Log in
          </Link>
        </div>
      </div>
    </div>
  );
}
