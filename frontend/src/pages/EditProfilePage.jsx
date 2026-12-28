// Edit screen for the visitor's own bio and avatar. Sends multipart form
// data so the image file travels to Django, which forwards it to Cloudinary.

import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";

import { api } from "../api/client";
import Avatar from "../components/Avatar";
import { useAuth } from "../context/AuthContext";

export default function EditProfilePage() {
  const navigate = useNavigate();
  const { user } = useAuth();

  const [bio, setBio] = useState("");
  const [file, setFile] = useState(null);
  const [previewUrl, setPreviewUrl] = useState(null);
  const [error, setError] = useState(null);
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    let cancelled = false;

    api("/users/me/")
      .then((profile) => {
        if (!cancelled) setBio(profile.bio || "");
      })
      .catch(() => {
        if (!cancelled) setError("Your profile could not be loaded.");
      });

    return () => {
      cancelled = true;
    };
  }, []);

  function onFileChange(event) {
    const selected = event.target.files?.[0] || null;
    setFile(selected);
    setPreviewUrl(selected ? URL.createObjectURL(selected) : null);
  }

  async function handleSubmit(event) {
    event.preventDefault();
    setError(null);

    const formData = new FormData();
    formData.append("bio", bio);
    if (file) formData.append("avatar", file);

    setSubmitting(true);
    try {
      await api("/users/me/", { method: "PATCH", form: formData });
      navigate(`/users/${user.id}`);
    } catch (requestError) {
      const details = requestError.data;
      setError(
        details && details.avatar
          ? details.avatar[0]
          : "The profile could not be updated."
      );
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <section className="rounded-lg border border-gray-200 bg-white p-6">
      <h1 className="text-xl font-semibold text-gray-900">Edit profile</h1>

      <div className="mt-4 flex items-center gap-4">
        <Avatar user={previewUrl ? { username: user.username, avatar_url: previewUrl } : user} className="h-16 w-16" />
        <p className="text-sm text-gray-500">
          {file ? "New avatar selected" : "Current avatar"}
        </p>
      </div>

      <form onSubmit={handleSubmit} className="mt-4 space-y-4">
        <label className="block text-sm font-medium text-gray-700">
          Bio
          <textarea
            value={bio}
            onChange={(event) => setBio(event.target.value)}
            rows={4}
            maxLength={500}
            placeholder="Tell people about yourself…"
            className="mt-1 w-full rounded-md border border-gray-300 px-3 py-2 text-sm focus:outline-none focus:ring-1 focus:ring-blue-500"
          />
        </label>

        <label className="block text-sm font-medium text-gray-700">
          Avatar (JPEG, PNG or WebP, max 5 MB)
          <input
            type="file"
            accept="image/jpeg,image/png,image/webp"
            onChange={onFileChange}
            className="mt-1 block w-full text-sm text-gray-600 file:mr-3 file:rounded-md file:border-0 file:bg-gray-100 file:px-3 file:py-2 file:text-sm"
          />
        </label>

        {error && <p className="text-sm text-red-600">{error}</p>}

        <button
          type="submit"
          disabled={submitting}
          className="rounded-md bg-blue-600 px-4 py-2 text-sm font-semibold text-white disabled:opacity-50"
        >
          {submitting ? "Saving…" : "Save changes"}
        </button>
      </form>
    </section>
  );
}
