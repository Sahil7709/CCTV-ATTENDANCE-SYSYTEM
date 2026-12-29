import {
  useCallback,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from "react";
import { api, configureApiAuth } from "../services/api";
import type { Role, User } from "../types";
import { AuthContext, type AuthContextValue } from "./useAuth";

const TOKEN_STORAGE_KEY = "cctv_attendance_token";

export function AuthProvider({ children }: { children: ReactNode }) {
  const [token, setToken] = useState<string | null>(() => {
    try {
      return window.sessionStorage.getItem(TOKEN_STORAGE_KEY);
    } catch {
      return null;
    }
  });
  const [user, setUser] = useState<User | null>(null);
  const [isInitializing, setIsInitializing] = useState<boolean>(true);

  const logout = useCallback(() => {
    setToken(null);
    setUser(null);
    try {
      window.sessionStorage.removeItem(TOKEN_STORAGE_KEY);
    } catch {
      // Ignore storage failures.
    }
  }, []);

  useEffect(() => {
    configureApiAuth(() => token, logout);
  }, [token, logout]);

  useEffect(() => {
    let active = true;
    async function restore() {
      if (!token) {
        if (active) setIsInitializing(false);
        return;
      }
      try {
        const me = await api.me();
        if (active) setUser(me);
      } catch {
        if (active) logout();
      } finally {
        if (active) setIsInitializing(false);
      }
    }
    void restore();
    return () => {
      active = false;
    };
  }, [token, logout]);

  const login = useCallback(async (email: string, password: string) => {
    const res = await api.login(email, password);
    try {
      window.sessionStorage.setItem(TOKEN_STORAGE_KEY, res.access_token);
    } catch {
      // Ignore storage failures.
    }
    setToken(res.access_token);
    setUser(res.user);
  }, []);

  const hasRole = useCallback(
    (...roles: Role[]) => {
      if (!user) return false;
      return roles.includes(user.role);
    },
    [user],
  );

  const value = useMemo<AuthContextValue>(
    () => ({ user, token, isInitializing, login, logout, hasRole }),
    [user, token, isInitializing, login, logout, hasRole],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}
