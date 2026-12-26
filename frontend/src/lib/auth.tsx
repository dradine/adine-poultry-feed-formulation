import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from "react";
import type { Session } from "@supabase/supabase-js";
import { localDb } from "./db";
import { apiBaseUrl, supabase } from "./supabase";

export interface Workspace {
  tenantId: string;
  name: string;
  role: string;
}

interface AuthWorkspaceContextValue {
  session: Session | null;
  workspaces: Workspace[];
  workspace: Workspace | null;
  loading: boolean;
  localOnly: boolean;
  error: string;
  signIn(email: string, password: string): Promise<void>;
  signUp(email: string, password: string): Promise<boolean>;
  signOut(): Promise<void>;
  createWorkspace(name: string): Promise<void>;
  selectWorkspace(tenantId: string): Promise<void>;
  continueLocalOnly(): void;
  switchToAccountMode(): void;
  clearError(): void;
}

const AuthWorkspaceContext = createContext<AuthWorkspaceContextValue | null>(null);

export function AuthWorkspaceProvider({ children }: { children: ReactNode }) {
  const [session, setSession] = useState<Session | null>(null);
  const [workspaces, setWorkspaces] = useState<Workspace[]>([]);
  const [workspace, setWorkspace] = useState<Workspace | null>(null);
  const [loading, setLoading] = useState(Boolean(supabase));
  const [localOnly, setLocalOnly] = useState(!supabase);
  const [error, setError] = useState("");

  useEffect(() => {
    if (!supabase) {
      setLoading(false);
      setLocalOnly(true);
      return;
    }
    let alive = true;
    void supabase.auth.getSession().then(({ data, error: sessionError }) => {
      if (!alive) return;
      if (sessionError) setError(sessionError.message);
      setSession(data.session);
      setLoading(false);
    });
    const { data } = supabase.auth.onAuthStateChange((_event, nextSession) => {
      setWorkspace(null);
      setWorkspaces([]);
      setLoading(Boolean(nextSession));
      setLocalOnly((current) => nextSession ? false : current);
      setSession(nextSession);
    });
    return () => {
      alive = false;
      data.subscription.unsubscribe();
    };
  }, []);

  const refreshWorkspaces = useCallback(async (activeSession: Session) => {
    if (!supabase) return;
    const { data, error: queryError } = await supabase
      .from("tenant_memberships")
      .select("tenant_id, role, tenants(tenant_name)")
      .eq("user_id", activeSession.user.id)
      .eq("is_active", true);
    if (queryError) throw queryError;
    const rows = (data ?? []) as unknown as Array<{
      tenant_id: string;
      role: string;
      tenants: { tenant_name: string } | { tenant_name: string }[] | null;
    }>;
    const mapped = rows.map((row) => {
      const tenant = Array.isArray(row.tenants) ? row.tenants[0] : row.tenants;
      return { tenantId: row.tenant_id, name: tenant?.tenant_name ?? "فضای کاری", role: row.role };
    });
    setWorkspaces(mapped);
    const tenantKey = `activeTenantId:${activeSession.user.id}`;
    const workspaceKey = `activeWorkspace:${activeSession.user.id}`;
    const saved = await localDb.settings.get(tenantKey);
    const selected = mapped.find((item) => item.tenantId === saved?.value) ?? mapped[0] ?? null;
    setWorkspace(selected);
    if (selected) {
      await localDb.settings.put({ key: tenantKey, value: selected.tenantId });
      await localDb.settings.put({ key: workspaceKey, value: selected });
    }
  }, []);

  useEffect(() => {
    if (!session || !supabase) {
      setWorkspaces([]);
      setWorkspace(null);
      setLoading(false);
      return;
    }
    let alive = true;
    setWorkspace(null);
    setWorkspaces([]);
    setLocalOnly(false);
    setLoading(true);
    void refreshWorkspaces(session)
      .catch(async (queryError: unknown) => {
        const cached = await localDb.settings.get(`activeWorkspace:${session.user.id}`);
        if (alive && !navigator.onLine && cached?.value) {
          const cachedWorkspace = cached.value as Workspace;
          setWorkspace(cachedWorkspace);
          setWorkspaces([cachedWorkspace]);
          setLocalOnly(true);
        } else if (alive) {
          setError(queryError instanceof Error ? queryError.message : "خطا در دریافت فضای کاری");
        }
      })
      .finally(() => {
        if (alive) setLoading(false);
      });
    return () => { alive = false; };
  }, [session, refreshWorkspaces]);

  const signIn = useCallback(async (email: string, password: string) => {
    if (!supabase) throw new Error("تنظیمات Supabase وارد نشده است.");
    setError("");
    const { error: authError } = await supabase.auth.signInWithPassword({ email, password });
    if (authError) throw authError;
    setLocalOnly(false);
  }, []);

  const signUp = useCallback(async (email: string, password: string) => {
    if (!supabase) throw new Error("تنظیمات Supabase وارد نشده است.");
    setError("");
    const { data, error: authError } = await supabase.auth.signUp({ email, password });
    if (authError) throw authError;
    setLocalOnly(false);
    return Boolean(data.session);
  }, []);

  const signOut = useCallback(async () => {
    if (supabase) {
      const { error: authError } = await supabase.auth.signOut();
      if (authError) throw authError;
    }
    setSession(null);
    setWorkspace(null);
    setWorkspaces([]);
    setLocalOnly(false);
  }, []);

  const createWorkspace = useCallback(async (name: string) => {
    if (!supabase) throw new Error("تنظیمات Supabase وارد نشده است.");
    const activeSession = session ?? (await supabase.auth.getSession()).data.session;
    if (!activeSession) throw new Error("ابتدا وارد حساب کاربری شوید.");
    if (apiBaseUrl) {
      const response = await fetch(`${apiBaseUrl}/v1/workspaces`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${activeSession.access_token}`
        },
        body: JSON.stringify({ name })
      });
      if (!response.ok) throw new Error(`ساخت فضای کاری ناموفق بود (${response.status}).`);
    } else {
      const { error: functionError } = await supabase.functions.invoke("create-workspace", {
        body: { name }
      });
      if (functionError) {
        throw new Error("ساخت فضای کاری از سرویس رایگان Supabase ناموفق بود. لطفاً اتصال و نشست کاربری را بررسی کنید.");
      }
    }
    await refreshWorkspaces(activeSession);
  }, [session, refreshWorkspaces]);

  const selectWorkspace = useCallback(async (tenantId: string) => {
    const selected = workspaces.find((item) => item.tenantId === tenantId);
    if (!selected) throw new Error("فضای کاری انتخاب‌شده معتبر نیست.");
    setWorkspace(selected);
    if (session) {
      await localDb.settings.put({ key: `activeTenantId:${session.user.id}`, value: selected.tenantId });
      await localDb.settings.put({ key: `activeWorkspace:${session.user.id}`, value: selected });
    }
  }, [workspaces, session]);

  const value = useMemo<AuthWorkspaceContextValue>(() => ({
    session, workspaces, workspace, loading, localOnly, error,
    signIn, signUp, signOut, createWorkspace, selectWorkspace,
    continueLocalOnly: () => setLocalOnly(true),
    switchToAccountMode: () => { setError(""); setLocalOnly(false); },
    clearError: () => setError("")
  }), [session, workspaces, workspace, loading, localOnly, error, signIn, signUp, signOut, createWorkspace, selectWorkspace]);

  return <AuthWorkspaceContext.Provider value={value}>{children}</AuthWorkspaceContext.Provider>;
}

export function useAuthWorkspace() {
  const context = useContext(AuthWorkspaceContext);
  if (!context) throw new Error("AuthWorkspaceProvider is missing");
  return context;
}