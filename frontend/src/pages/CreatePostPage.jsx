// Create post — supports up to 5 images
import { useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import { api } from "../api/client";
import { useAuth } from "../context/AuthContext";
import Avatar from "../components/Avatar";

export default function CreatePostPage() {
  const navigate = useNavigate();
  const { user }  = useAuth();
  const fileRef   = useRef(null);

  const [caption, setCaption]     = useState("");
  const [files, setFiles]         = useState([]);
  const [previews, setPreviews]   = useState([]);
  const [error, setError]         = useState(null);
  const [submitting, setSubmitting] = useState(false);

  function onFileChange(e) {
    const selected = Array.from(e.target.files || []).slice(0, 5);
    if (selected.length + files.length > 5) { setError("Max 5 images per post."); return; }
    const newPreviews = selected.map(f => URL.createObjectURL(f));
    setFiles(prev => [...prev, ...selected]);
    setPreviews(prev => [...prev, ...newPreviews]);
    setError(null);
  }

  function removeImage(index) {
    URL.revokeObjectURL(previews[index]);
    setFiles(prev => prev.filter((_, i) => i !== index));
    setPreviews(prev => prev.filter((_, i) => i !== index));
  }

  async function handleSubmit(e) {
    e.preventDefault();
    setError(null);
    if (!caption.trim() && files.length === 0) { setError("Add a caption or photo."); return; }

    const formData = new FormData();
    if (caption.trim()) formData.append("caption", caption.trim());
    files.forEach(f => formData.append("images", f));

    setSubmitting(true);
    try {
      await api("/posts/", { method: "POST", form: formData });
      navigate("/");
    } catch (err) {
      const d = err.data;
      if (d?.images) setError(Array.isArray(d.images) ? d.images[0] : d.images);
      else if (d?.non_field_errors) setError(d.non_field_errors[0]);
      else setError("Post could not be created. Try again.");
    } finally { setSubmitting(false); }
  }

  return (
    <div className="mx-auto max-w-lg">
      <div className="card mb-4 flex items-center gap-3 p-4">
        <Avatar user={user} className="h-10 w-10" ring />
        <div><p className="font-semibold text-sm text-gray-900">{user?.username}</p><p className="text-xs text-gray-400">Create new post</p></div>
      </div>

      <div className="card overflow-hidden">
        {/* Image previews */}
        {previews.length > 0 ? (
          <div className="relative">
            <div className="flex gap-1 overflow-x-auto p-2">
              {previews.map((url, i) => (
                <div key={i} className="relative flex-shrink-0">
                  <img src={url} alt="" className="h-48 w-48 rounded-xl object-cover" />
                  <button type="button" onClick={() => removeImage(i)}
                    className="absolute right-1.5 top-1.5 rounded-full bg-black/60 p-1 text-white hover:bg-black/80">
                    <svg viewBox="0 0 24 24" className="h-3.5 w-3.5" fill="none" stroke="currentColor" strokeWidth={3}>
                      <path strokeLinecap="round" d="M6 18L18 6M6 6l12 12" />
                    </svg>
                  </button>
                  {i === 0 && <span className="absolute bottom-1.5 left-1.5 rounded-full bg-black/60 px-1.5 py-0.5 text-xs text-white">Cover</span>}
                </div>
              ))}
              {previews.length < 5 && (
                <button type="button" onClick={() => fileRef.current?.click()}
                  className="flex h-48 w-48 flex-shrink-0 items-center justify-center rounded-xl border-2 border-dashed border-gray-200 text-3xl hover:bg-gray-50">
                  +
                </button>
              )}
            </div>
            <p className="pb-1 text-center text-xs text-gray-400">{previews.length}/5 images</p>
          </div>
        ) : (
          <button type="button" onClick={() => fileRef.current?.click()}
            className="flex w-full flex-col items-center justify-center gap-3 py-12 bg-gradient-to-br from-gray-50 to-pink-50 hover:from-pink-50 hover:to-purple-50 transition-colors border-b border-dashed border-gray-200">
            <div className="flex h-14 w-14 items-center justify-center rounded-full bg-white shadow text-2xl">📷</div>
            <p className="text-sm font-medium text-gray-600">Click to add photos</p>
            <p className="text-xs text-gray-400">JPEG, PNG or WebP · Max 5 images · 5 MB each</p>
          </button>
        )}

        <input ref={fileRef} type="file" accept="image/jpeg,image/png,image/webp" multiple onChange={onFileChange} className="hidden" />

        {/* Caption */}
        <div className="p-4">
          <textarea value={caption} onChange={e => setCaption(e.target.value)}
            placeholder="Write a caption…" rows={3} maxLength={1000}
            className="w-full resize-none text-sm text-gray-800 placeholder-gray-400 outline-none leading-relaxed" />
          <div className="mt-1 flex items-center justify-between">
            <span className="text-xs text-gray-300">{caption.length}/1000</span>
            {previews.length === 0 && (
              <button type="button" onClick={() => fileRef.current?.click()}
                className="text-xs font-medium text-pink-500 hover:text-pink-600">+ Add photos</button>
            )}
          </div>
        </div>

        {error && <div className="mx-4 mb-3 rounded-xl bg-red-50 border border-red-100 px-4 py-2.5 text-sm text-red-600">{error}</div>}

        <div className="border-t border-gray-100 p-4 flex gap-3">
          <button type="button" onClick={() => navigate(-1)}
            className="flex-1 rounded-xl border border-gray-200 py-2.5 text-sm font-semibold text-gray-600 hover:bg-gray-50">Cancel</button>
          <button type="button" onClick={handleSubmit} disabled={submitting || (!caption.trim() && files.length === 0)}
            className="flex-1 btn-gradient rounded-xl py-2.5 text-sm font-semibold disabled:opacity-50">
            {submitting ? (
              <span className="flex items-center justify-center gap-2">
                <div className="h-4 w-4 animate-spin rounded-full border-2 border-white/40 border-t-white" />Sharing…
              </span>
            ) : "Share Post"}
          </button>
        </div>
      </div>
    </div>
  );
}
