// Create-post screen. The caption is optional and the image is optional,
// but one of the two is required — the same rule the backend enforces.

import { useState } from "react";
import { useNavigate } from "react-router-dom";

import { api } from "../api/client";

export default function CreatePostPage() {
  const navigate = useNavigate();

  const [caption, setCaption] = useState("");
  const [file, setFile] = useState(null);
  const [previewUrl, setPreviewUrl] = useState(null);
  const [error, setError] = useState(null);
  const [submitting, setSubmitting] = useState(false);

  function onFileChange(event) {
    const selected = event.target.files?.[0] || null;
    setFile(selected);
    setPreviewUrl(selected ? URL.createObjectURL(selected) : null);
  }

  async function handleSubmit(event) {
    event.preventDefault();
    setError(null);

    if (!caption.trim() && !file) {
      setError("Write a caption or choose an image.");
      return;
    }

    const formData = new FormData();
    if (caption.trim()) formData.append("caption", caption.trim());
    if (file) formData.append("image", file);

    setSubmitting(true);
    try {
      await api("/posts/", { method: "POST", form: formData });
      navigate("/");
    } catch (requestError) {
      const details = requestError.data;
      setError(
        details && details.image
          ? details.image[0]
          : details && details.non_field_errors
            ? details.non_field_errors[0]
            : "The post could not be created."
      );
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <section className="rounded-lg border border-gray-200 bg-white p-6">
      <h1 className="text-xl font-semibold text-gray-900">Create a post</h1>

      <form onSubmit={handleSubmit} className="mt-4 space-y-4">
        <label className="block text-sm font-medium text-gray-700">
          Caption
          <textarea
            value={caption}
            onChange={(event) => setCaption(event.target.value)}
            rows={3}
            placeholder="Say something…"
            className="mt-1 w-full rounded-md border border-gray-300 px-3 py-2 text-sm focus:outline-none focus:ring-1 focus:ring-blue-500"
          />
        </label>

        <label className="block text-sm font-medium text-gray-700">
          Image (JPEG, PNG or WebP, max 5 MB)
          <input
            type="file"
            accept="image/jpeg,image/png,image/webp"
            onChange={onFileChange}
            className="mt-1 block w-full text-sm text-gray-600 file:mr-3 file:rounded-md file:border-0 file:bg-gray-100 file:px-3 file:py-2 file:text-sm"
          />
        </label>

        {previewUrl && (
          <img
            src={previewUrl}
            alt="Selected preview"
            className="max-h-64 rounded-md object-cover"
          />
        )}

        {error && <p className="text-sm text-red-600">{error}</p>}

        <button
          type="submit"
          disabled={submitting}
          className="rounded-md bg-blue-600 px-4 py-2 text-sm font-semibold text-white disabled:opacity-50"
        >
          {submitting ? "Publishing…" : "Publish post"}
        </button>
      </form>
    </section>
  );
}
