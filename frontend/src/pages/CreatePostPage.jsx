import { useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import { api } from "../api/client";
import { useAuth } from "../context/AuthContext";
import Avatar from "../components/Avatar";

export default function CreatePostPage() {
  const navigate = useNavigate();
  const { user } = useAuth();
  const fileRef = useRef(null);

  const [caption, setCaption] = useState("");
  const [file, setFile] = useState(null);
  const [previewUrl, setPreviewUrl] = useState(null);
  const [error, setError] = useState(null);
  const [submitting, setSubmitting] = useState(false);

  function onFileChange(e) {
    const selected = e.target.files?.[0] || null;
    if (previewUrl) URL.revokeObjectURL(previewUrl);
    setFile(selected);
    setPreviewUrl(selected ? URL.createObjectURL(selected) : null);
    setError(null);
  }

  function removeImage() {
    if (previewUrl) URL.revokeObjectURL(previewUrl);
    setFile(null);
    setPreviewUrl(null);
    if (fileRef.current) fileRef.current.value = "";
  }

  async function handleSubmit(e) {
    e.preventDefault();
    setError(null);
    if (!caption.trim() && !file) {
      setError("Add a caption or choose a photo.");
      return;
    }
    const formData = new FormData();
    if (caption.trim()) formData.append("caption", caption.trim());
    if (file) formData.append("image", file);
    setSubmitting(true);
    try {
      await api("/posts/", { method: "POST", form: formData });
      navigate("/");
    } catch (err) {
      const d = err.data;
      if (d?.image) setError(d.image[0]);
      else if (d?.non_field_errors) setError(d.non_field_errors[0]);
      else if (err.status === 400 && d?.detail) setError(d.detail);
      else setError("Post could not be created. Please try again.");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="mx-auto max-w-lg">
      {/* Header */}
      <div className="card mb-4 flex items-center gap-3 p-4">
        <Avatar user={user} className="h-10 w-10" ring />
        <div>
          <p className="font-semibold text-sm text-gray-900">{user?.username}</p>
          <p className="text-xs text-gray-400">Create new post</p>
        </div>
      </div>

      <div className="card overflow-hidden">
        {/* Image picker area */}
        {previewUrl ? (
          <div className="relative">
            <img
              src={previewUrl}
              alt="Preview"
              className="max-h-80 w-full object-cover"
            />
            <button
              type="button"
              onClick={removeImage}
              className="absolute right-3 top-3 rounded-full bg-black/60 p-1.5 text-white hover:bg-black/80"
              title="Remove image"
            >
              <svg viewBox="0 0 24 24" className="h-4 w-4" fill="none" stroke="currentColor" strokeWidth={2.5}>
                <path strokeLinecap="round" d="M6 18L18 6M6 6l12 12" />
              </svg>
            </button>
          </div>
        ) : (
          <button
            type="button"
            onClick={() => fileRef.current?.click()}
            className="flex w-full flex-col items-center justify-center gap-3 py-12 bg-gradient-to-br from-gray-50 to-pink-50 hover:from-pink-50 hover:to-purple-50 transition-colors border-b border-dashed border-gray-200"
          >
            <div className="flex h-14 w-14 items-center justify-center rounded-full bg-white shadow-sm text-2xl">
              📷
            </div>
            <p className="text-sm font-medium text-gray-600">Click to add a photo</p>
            <p className="text-xs text-gray-400">JPEG, PNG or WebP · Max 5 MB</p>
          </button>
        )}

        <input
          ref={fileRef}
          type="file"
          accept="image/jpeg,image/png,image/webp"
          onChange={onFileChange}
          className="hidden"
        />

        {/* Caption input */}
        <div className="p-4">
          <textarea
            value={caption}
            onChange={(e) => setCaption(e.target.value)}
            placeholder="Write a caption…"
            rows={3}
            maxLength={1000}
            className="w-full resize-none text-sm text-gray-800 placeholder-gray-400 outline-none leading-relaxed"
          />
          <div className="mt-1 text-right text-xs text-gray-300">{caption.length}/1000</div>

          {!previewUrl && (
            <button
              type="button"
              onClick={() => fileRef.current?.click()}
              className="mt-1 text-xs font-medium text-pink-500 hover:text-pink-600"
            >
              + Add photo
            </button>
          )}
        </div>

        {/* Error */}
        {error && (
          <div className="mx-4 mb-3 rounded-xl bg-red-50 border border-red-100 px-4 py-2.5 text-sm text-red-600">
            {error}
          </div>
        )}

        {/* Submit */}
        <div className="border-t border-gray-100 p-4 flex gap-3">
          <button
            type="button"
            onClick={() => navigate(-1)}
            className="flex-1 rounded-xl border border-gray-200 py-2.5 text-sm font-semibold text-gray-600 hover:bg-gray-50"
          >
            Cancel
          </button>
          <button
            type="submit"
            onClick={handleSubmit}
            disabled={submitting || (!caption.trim() && !file)}
            className="flex-1 btn-gradient rounded-xl py-2.5 text-sm font-semibold disabled:opacity-50"
          >
            {submitting ? (
              <span className="flex items-center justify-center gap-2">
                <div className="h-4 w-4 animate-spin rounded-full border-2 border-white/40 border-t-white" />
                Sharing…
              </span>
            ) : "Share Post"}
          </button>
        </div>
      </div>
    </div>
  );
}
