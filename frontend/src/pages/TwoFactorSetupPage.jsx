// 2FA Setup — scan QR with Google/Microsoft Authenticator (free)
import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { api } from "../api/client";

export default function TwoFactorSetupPage() {
  const navigate = useNavigate();
  const [qr, setQr] = useState(null);
  const [secret, setSecret] = useState("");
  const [code, setCode] = useState("");
  const [error, setError] = useState(null);
  const [success, setSuccess] = useState(false);
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    api("/auth/2fa/setup/").then(d => { setQr(d.qr_code); setSecret(d.secret); }).catch(() => setError("Could not load 2FA setup."));
  }, []);

  async function handleEnable(e) {
    e.preventDefault();
    setError(null); setSubmitting(true);
    try {
      await api("/auth/2fa/setup/", { method: "POST", json: { code } });
      setSuccess(true);
      setTimeout(() => navigate("/settings"), 2000);
    } catch (err) {
      setError(err.data?.detail || "Invalid code.");
    } finally { setSubmitting(false); }
  }

  return (
    <div className="mx-auto max-w-sm">
      <h1 className="mb-2 text-xl font-bold text-gray-900">Enable Two-Factor Authentication</h1>
      <p className="mb-5 text-sm text-gray-500">Use Google Authenticator or Microsoft Authenticator (both free).</p>

      <div className="card p-6 space-y-5">
        <div className="flex items-start gap-3 rounded-xl bg-blue-50 border border-blue-100 p-3">
          <span className="text-2xl">📱</span>
          <div className="text-sm text-blue-700">
            <p className="font-semibold mb-1">How to set up:</p>
            <ol className="list-decimal list-inside space-y-1">
              <li>Install <strong>Google Authenticator</strong> or <strong>Microsoft Authenticator</strong></li>
              <li>Tap "+" → "Scan QR code"</li>
              <li>Scan the QR code below</li>
              <li>Enter the 6-digit code shown in the app</li>
            </ol>
          </div>
        </div>

        {qr ? (
          <div className="text-center">
            <img src={qr} alt="2FA QR Code" className="mx-auto h-48 w-48 rounded-xl border border-gray-200" />
            <details className="mt-2 text-xs text-gray-400">
              <summary className="cursor-pointer">Can't scan? Enter manually</summary>
              <code className="mt-1 block break-all rounded bg-gray-50 p-2 text-xs">{secret}</code>
            </details>
          </div>
        ) : (
          <div className="flex justify-center py-8">
            <div className="h-8 w-8 animate-spin rounded-full border-4 border-pink-200 border-t-pink-500" />
          </div>
        )}

        {success ? (
          <div className="text-center py-2">
            <p className="text-green-600 font-semibold">✅ 2FA Enabled! Redirecting…</p>
          </div>
        ) : (
          <form onSubmit={handleEnable} className="space-y-3">
            <input
              value={code} onChange={e => setCode(e.target.value)}
              placeholder="Enter 6-digit code from app"
              maxLength={6} className="input-field text-center text-lg tracking-widest font-mono"
            />
            {error && <p className="text-sm text-red-600">{error}</p>}
            <button type="submit" disabled={submitting || code.length !== 6}
              className="btn-gradient w-full rounded-xl py-2.5 text-sm font-semibold">
              {submitting ? "Verifying…" : "Enable 2FA"}
            </button>
          </form>
        )}
      </div>
    </div>
  );
}
