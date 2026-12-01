import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";
import { authApi } from "../api/endpoints";
import { clearSession, getSession, saveSession } from "../utils/storage";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [session, setSession] = useState(() => getSession());

  const storeTokens = useCallback((data) => {
    const next = {
      access: data.access,
      refresh: data.refresh,
      user: data.user,
      profile: data.profile,
    };
    saveSession(next);
    setSession(next);
    return next;
  }, []);

  const login = useCallback(
    async (username, password, role) => {
      const data = await authApi.login({ username, password, role });
      return storeTokens(data);
    },
    [storeTokens]
  );

  const logout = useCallback(async () => {
    const current = getSession();
    try {
      if (current?.refresh) await authApi.logout(current.refresh);
    } catch {
      // Logging out locally still matters even if the server call fails.
    }
    clearSession();
    setSession(null);
  }, []);

  useEffect(() => {
    const onExpired = () => {
      clearSession();
      setSession(null);
    };
    window.addEventListener("session-expired", onExpired);
    return () => window.removeEventListener("session-expired", onExpired);
  }, []);

  const value = useMemo(
    () => ({
      user: session?.user ?? null,
      profile: session?.profile ?? null,
      isAuthenticated: Boolean(session?.access),
      isTeacher: session?.user?.role === "TEACHER",
      isStudent: session?.user?.role === "STUDENT",
      mustChangePassword: Boolean(session?.user?.must_change_password),
      login,
      logout,
      storeTokens,
    }),
    [session, login, logout, storeTokens]
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used inside AuthProvider");
  return ctx;
}
