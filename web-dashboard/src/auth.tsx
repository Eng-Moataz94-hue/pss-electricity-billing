import { createContext, useCallback, useContext, useEffect, useState, type ReactNode } from "react";
import { SESSION_EXPIRED_EVENT, api, login as apiLogin, tokenStore, type Identity } from "./lib/api";

interface AuthState {
  me: Identity | null; loading: boolean;
  signIn: (email: string, password: string) => Promise<void>; signOut: () => Promise<void>;
}
const Ctx = createContext<AuthState>(null as unknown as AuthState);
export const useAuth = () => useContext(Ctx);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [me, setMe] = useState<Identity | null>(null);
  const [loading, setLoading] = useState(!!tokenStore.get());

  const loadMe = useCallback(async () => {
    try { setMe(await api<Identity>("/api/v1/auth/me")); } catch { tokenStore.clear(); setMe(null); }
    setLoading(false);
  }, []);

  useEffect(() => { if (tokenStore.get()) void loadMe(); }, [loadMe]);

  useEffect(() => {
    const onExpired = () => { tokenStore.clear(); setMe(null); };
    window.addEventListener(SESSION_EXPIRED_EVENT, onExpired);
    return () => window.removeEventListener(SESSION_EXPIRED_EVENT, onExpired);
  }, []);

  const signIn = async (email: string, password: string) => { await apiLogin(email, password); await loadMe(); };
  const signOut = async () => {
    try { await api("/api/v1/auth/logout", { method: "POST" }); } catch { /* ignore */ }
    tokenStore.clear(); setMe(null);
  };
  return <Ctx.Provider value={{ me, loading, signIn, signOut }}>{children}</Ctx.Provider>;
}
