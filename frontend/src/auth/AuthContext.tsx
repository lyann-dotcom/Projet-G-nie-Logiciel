import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";
import type { ReactNode } from "react";
import { api } from "../api/ApiClient";
import type { Role, Session } from "../types";

interface AuthContextValue {
  session: Session | null;
  login: (email: string, password: string) => Promise<void>;
  logout: () => void;
  isSupervisor: boolean;
}

const STORAGE_KEY = "aerosafe.session";
const AuthContext = createContext<AuthContextValue | null>(null);

function loadSession(): Session | null {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    return raw ? (JSON.parse(raw) as Session) : null;
  } catch {
    return null;
  }
}

function persistSession(session: Session | null): void {
  try {
    if (session) localStorage.setItem(STORAGE_KEY, JSON.stringify(session));
    else localStorage.removeItem(STORAGE_KEY);
  } catch {
    /* stockage indisponible : la session reste en mémoire */
  }
}

export function AuthProvider({ children }: { children: ReactNode }) {
  const [session, setSession] = useState<Session | null>(() => {
    const stored = loadSession();
    api.setToken(stored?.token ?? null);
    return stored;
  });

  const logout = useCallback(() => {
    api.setToken(null);
    persistSession(null);
    setSession(null);
  }, []);

  useEffect(() => api.setUnauthorizedHandler(logout), [logout]);

  const login = useCallback(async (email: string, password: string) => {
    const { access_token, role } = await api.login(email, password);
    const next: Session = { token: access_token, role: role as Role };
    api.setToken(next.token);
    persistSession(next);
    setSession(next);
  }, []);

  const value = useMemo<AuthContextValue>(
    () => ({ session, login, logout, isSupervisor: session?.role === "SUPERVISEUR" }),
    [session, login, logout],
  );
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth doit être utilisé dans <AuthProvider>");
  return ctx;
}
