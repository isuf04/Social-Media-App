// The single place that talks to the Django API. Every page and component
// calls api() instead of writing its own fetch logic, so authentication and
// error handling exist exactly once.

const API_BASE = import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000/api";

const ACCESS_KEY = "minisocial_access";
const REFRESH_KEY = "minisocial_refresh";

export function getAccessToken() {
  return localStorage.getItem(ACCESS_KEY);
}

export function getRefreshToken() {
  return localStorage.getItem(REFRESH_KEY);
}

export function saveTokens(access, refresh) {
  localStorage.setItem(ACCESS_KEY, access);
  localStorage.setItem(REFRESH_KEY, refresh);
}

export function clearTokens() {
  localStorage.removeItem(ACCESS_KEY);
  localStorage.removeItem(REFRESH_KEY);
}

// One HTTP round trip. `options.json` serializes a JSON body; `options.form`
// passes a FormData object straight to fetch so the browser sets the
// multipart boundary needed for file uploads.
async function rawRequest(path, options, token) {
  const headers = {};
  if (token) headers.Authorization = `Bearer ${token}`;

  let body;
  if (options.json !== undefined) {
    headers["Content-Type"] = "application/json";
    body = JSON.stringify(options.json);
  } else if (options.form !== undefined) {
    body = options.form;
  }

  const response = await fetch(`${API_BASE}${path}`, {
    method: options.method || "GET",
    headers,
    body,
  });

  if (response.status === 204) {
    return { ok: true, status: 204, data: null };
  }

  const data = await response.json().catch(() => null);
  return { ok: response.ok, status: response.status, data };
}

// Exchanges the stored refresh token for a new access token, and stores the
// rotated pair. Returns null when refreshing is impossible.
async function refreshAccessToken() {
  const refresh = getRefreshToken();
  if (!refresh) return null;

  const result = await rawRequest(
    "/auth/token/refresh/",
    { method: "POST", json: { refresh } },
    null
  );
  if (!result.ok) {
    clearTokens();
    return null;
  }
  localStorage.setItem(ACCESS_KEY, result.data.access);
  if (result.data.refresh) {
    localStorage.setItem(REFRESH_KEY, result.data.refresh);
  }
  return result.data.access;
}

// Public entry point. Automatically attaches the JWT, retries exactly once
// after refreshing when the access token has expired, and throws a rich Error
// on any failure so callers can show messages per endpoint.
export async function api(path, options = {}) {
  const token = options.skipAuth ? null : getAccessToken();

  let result = await rawRequest(path, options, token);

  if (result.status === 401 && !options.skipAuth) {
    const freshToken = await refreshAccessToken();
    if (freshToken) {
      result = await rawRequest(path, options, freshToken);
    } else {
      clearTokens();
    }
  }

  if (!result.ok) {
    const error = new Error("API request failed");
    error.status = result.status;
    error.data = result.data;
    throw error;
  }
  return result.data;
}
