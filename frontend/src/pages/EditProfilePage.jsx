import { useEffect, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import { api } from "../api/client";
import Avatar from "../components/Avatar";
import { useAuth } from "../context/AuthContext";

function CloudinaryNote() {
  return (
    <div className="rounded-xl border border-amber-200 bg-amber-50 px-4 py-3 text-xs text-amber-700 leading-relaxed">
      <strong>Photo uploads need Cloudinary.</strong> To enable them, add your
      Cloudinary Cloud Name, API Key, and API Secret to{" "}
      <code className="rounded bg-amber-100 px-1">backend/.env</code> and
      restart the backend server. Get free credentials at{" "}
      <a href="https://cloudinary.com" target="_blank" rel="noreferrer" className="underline">
        cloudinary.com
      </a>.
    </div>
  );
}

export default function EditProfilePage() {
  const navigate = useNavigate();
  const { user, setUser } = useAuth();
  const fileRef = useRef(null);

  const [bio, setBio] = useState("");
  const [file, setFile] = useState(null);
  const [previewUrl, setPreviewUrl] = useState(null);
  const [currentAvatar, setCurrentAvatar] = useState(null);
  const [error, setError] = useState(null);
  const [uploadWarning, setUploadWarning] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let cancelled = false;
    api("/users/me/")
      .then((p) => {
        if (cancelled) return;
        setBio(p.bio || "");
        setCurrentAvatar(p.avatar_url || null);
        setLoading(false);
      })
      .catch(() => {
        if (!cancelled) {
          setError("Could not load your profile.");
          setLoading(false);
        }
      });
    return () => { cancelled = true; };
  }, []);

  function onFileChange(e) {
    const selected = e.target.files?.[0] || null;
    if (previewUrl) URL.revokeObjectURL(previewUrl);
    setFile(selected);
    setPreviewUrl(selected ? URL.createObjectURL(selected) : null);
    setError(null);
  }

  async function handleSubmit(e) {
    e.preventDefault();
    setError(null);
    setUploadWarning(false);

    const formData = new FormData();
    formData.append("bio", bio);
    if (file) formData.append("avatar", file);

    setSubmitting(true);
    try {
      const updated = await api("/users/me/", { method: "PATCH", form: formData });
      // Refresh auth context so navbar avatar updates immediately
      if (setUser) setUser((u) => ({ ...u, ...updated }));
      navigate(`/users/${user.id}`);
    } catch (err) {
      const d = err.data;
      if (d?.avatar) {
        const msg = Array.isArray(d.avatar) ? d.avatar[0] : d.avatar;
        if (msg.toLowerCase().includes("cloudinary") || msg.toLowerCase().includes("not configured")) {
          setUploadWarning(true);
          setFile(null);
          setPreviewUrl(null);
          if (fileRef.current) fileRef.current.value = "";
        } else {
          setError(msg);
        }
      } else {
        setError("Could not save profile. Please try again.");
      }
    } finally {
      setSubmitting(false);
    }
  }

  if (loading) {
    return (
      <div className="flex justify-center py-16">
        <div className="h-8 w-8 animate-spin rounded-full border-4 border-pink-200 border-t-pink-500" />
      </div>
    );
  }

  const avatarForPreview = previewUrl
    ? { username: user?.username, avatar_url: previewUrl }
    : currentAvatar
      ? { username: user?.username, avatar_url: currentAvatar }
      : user;

  return (
    <div className="mx-auto max-w-lg">
      <h1 className="mb-4 text-xl font-bold text-gray-900">Edit Profile</h1>

      <div className="card overflow-hidden">
        {/* Avatar section */}
        <div
          className="relative flex flex-col items-center py-8"
          style={{ background: "linear-gradient(135deg, #fed7aa, #fbcfe8, #e9d5ff)" }}
        >
          <div className="avatar-ring">
            <Avatar user={avatarForPreview} className="h-24 w-24 border-4 border-white" />
          </div>
          <button
            type="button"
            onClick={() => fileRef.current?.click()}
            className="mt-3 rounded-full bg-white/90 px-4 py-1.5 text-sm font-semibold text-gray-700 shadow-sm hover:bg-white"
          >
            Change photo
          </button>
          <input
            ref={fileRef}
            type="file"
            accept="image/jpeg,image/png,image/webp"
            onChange={onFileChange}
            className="hidden"
          />
        </div>

        {/* Form */}
        <form onSubmit={handleSubmit} className="p-5 space-y-5">
          {/* Username (read-only) */}
          <div>
            <label className="mb-1.5 block text-xs font-semibold uppercase tracking-wide text-gray-400">
              Username
            </label>
            <input
              type="text"
              value={user?.username || ""}
              disabled
              className="input-field bg-gray-50 text-gray-400 cursor-not-allowed"
            />
          </div>

          {/* Bio */}
          <div>
            <label className="mb-1.5 block text-xs font-semibold uppercase tracking-wide text-gray-500">
              Bio
            </label>
            <textarea
              value={bio}
              onChange={(e) => setBio(e.target.value)}
              rows={4}
              maxLength={500}
              placeholder="Tell people a bit about yourself…"
              className="input-field resize-none"
            />
            <p className="mt-1 text-right text-xs text-gray-300">{bio.length}/500</p>
          </div>

          {/* File selection indicator */}
          {file && (
            <div className="flex items-center gap-2 rounded-xl bg-green-50 border border-green-200 px-3 py-2 text-sm text-green-700">
              <span>✅</span>
              <span className="truncate font-medium">{file.name}</span>
              <button
                type="button"
                onClick={() => { setFile(null); setPreviewUrl(null); if (fileRef.current) fileRef.current.value = ""; }}
                className="ml-auto text-green-500 hover:text-green-700 font-bold"
              >
                ✕
              </button>
            </div>
          )}

          {/* Cloudinary warning */}
          {uploadWarning && <CloudinaryNote />}

          {/* General error */}
          {error && (
            <div className="rounded-xl bg-red-50 border border-red-100 px-4 py-2.5 text-sm text-red-600">
              {error}
            </div>
          )}

          {/* Buttons */}
          <div className="flex gap-3 pt-1">
            <button
              type="button"
              onClick={() => navigate(-1)}
              className="flex-1 rounded-xl border border-gray-200 py-2.5 text-sm font-semibold text-gray-600 hover:bg-gray-50"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={submitting}
              className="flex-1 btn-gradient rounded-xl py-2.5 text-sm font-semibold"
            >
              {submitting ? (
                <span className="flex items-center justify-center gap-2">
                  <div className="h-4 w-4 animate-spin rounded-full border-2 border-white/40 border-t-white" />
                  Saving…
                </span>
              ) : "Save Changes"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
