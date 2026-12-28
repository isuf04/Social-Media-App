// Registration screen. Password rules are mirrored from the backend
// (minimum length and the shared secret format hints) so most mistakes are
// caught before a request is even sent.

import { useState } from "react";
import { Link, Navigate, useNavigate } from "react-router-dom";

import { useAuth } from "../context/AuthContext";

export default function RegisterPage() {
  const { user, loading, register } = useAuth();
  const navigate = useNavigate();

  const [form, setForm] = useState({
    username: "",
    email: "",
    password: "",
    confirmPassword: "",
  });
  const [error, setError] = useState(null);
  const [submitting, setSubmitting] = useState(false);

  if (!loading && user) {
    return <Navigate to="/" replace />;
  }

  function updateField(field) {
    return (event) =>
      setForm((current) => ({ ...current, [field]: event.target.value }));
  }

  async function handleSubmit(event) {
    event.preventDefault();
    setError(null);

    if (form.password !== form.confirmPassword) {
      setError("The two passwords do not match.");
      return;
    }
    if (form.password.length < 8) {
      setError("The password needs at least 8 characters.");
      return;
    }

    setSubmitting(true);
    try {
      await register({
        username: form.username,
        email: form.email,
        password: form.password,
      });
      navigate("/");
    } catch (requestError) {
      const details = requestError.data;
      if (details && details.username) {
        setError("That username is already taken.");
      } else if (details && details.email) {
        setError("That email is already registered.");
      } else if (details && details.password) {
        setError(details.password[0]);
      } else {
        setError("Registration failed. Please check your details.");
      }
    } finally {
      setSubmitting(false);
    }
  }

  const inputClass =
    "mt-1 w-full rounded-md border border-gray-300 px-3 py-2 text-sm focus:outline-none focus:ring-1 focus:ring-blue-500";

  return (
    <section className="mx-auto max-w-sm rounded-lg border border-gray-200 bg-white p-6">
      <h1 className="text-xl font-semibold text-gray-900">
        Create your MiniSocial account
      </h1>

      <form onSubmit={handleSubmit} className="mt-4 space-y-3">
        <label className="block text-sm font-medium text-gray-700">
          Username
          <input
            type="text"
            value={form.username}
            onChange={updateField("username")}
            required
            className={inputClass}
          />
        </label>

        <label className="block text-sm font-medium text-gray-700">
          Email
          <input
            type="email"
            value={form.email}
            onChange={updateField("email")}
            required
            className={inputClass}
          />
        </label>

        <label className="block text-sm font-medium text-gray-700">
          Password
          <input
            type="password"
            value={form.password}
            onChange={updateField("password")}
            required
            className={inputClass}
          />
        </label>

        <label className="block text-sm font-medium text-gray-700">
          Confirm password
          <input
            type="password"
            value={form.confirmPassword}
            onChange={updateField("confirmPassword")}
            required
            className={inputClass}
          />
        </label>

        {error && <p className="text-sm text-red-600">{error}</p>}

        <button
          type="submit"
          disabled={submitting}
          className="w-full rounded-md bg-blue-600 px-3 py-2 text-sm font-semibold text-white disabled:opacity-50"
        >
          {submitting ? "Creating account…" : "Register"}
        </button>
      </form>

      <p className="mt-4 text-center text-sm text-gray-600">
        Already registered?{" "}
        <Link to="/login" className="font-medium text-blue-600">
          Log in
        </Link>
      </p>
    </section>
  );
}
