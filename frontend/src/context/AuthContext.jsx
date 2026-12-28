// Holds the logged-in user for the whole app. Any component can read the
// user or trigger login/register/logout through the useAuth() hook instead
// of passing user data down through props everywhere.

import { createContext, useContext, useEffect, useState } from "react";

import {
  api,
  clearTokens,
  getAccessToken,
  getRefreshToken,
  saveTokens,
} from "../api/client";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);

  // On first render, restore the session from the stored access token.
  useEffect(() => {
    let cancelled = false;

    async function restoreSession() {
      if (!getAccessToken()) {
        setLoading(false);
        return;
      }
      try {
        const me = await api("/auth/me/");
        if (!cancelled) setUser(me);
      } catch {
        clearTokens();
      } finally {
        if (!cancelled) setLoading(false);
      }
    }

    restoreSession();
    return () => {
      cancelled = true;
    };
  }, []);

  async function login(username, password) {
    const data = await api("/auth/login/", {
      method: "POST",
      json: { username, password },
      skipAuth: true,
    });
    saveTokens(data.access, data.refresh);
    setUser(data.user);
  }

  async function register(payload) {
    const data = await api("/auth/register/", {
      method: "POST",
      json: payload,
      skipAuth: true,
    });
    saveTokens(data.access, data.refresh);
    setUser(data.user);
  }

  async function logout() {
    try {
      await api("/auth/logout/", {
        method: "POST",
        json: { refresh: getRefreshToken() },
      });
    } catch {
      // A failed blacklist call must still sign the browser out.
    }
    clearTokens();
    setUser(null);
  }

  return (
    <AuthContext.Provider value={{ user, setUser, loading, login, register, logout }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  return useContext(AuthContext);
}
