// VITE_API_URL عند ضبطه (نشر منفصل)؛ وإلا المسار النسبي "/api..." عبر وسيط Vite في التطوير
// (المتصفح لا يستدعي localhost، والمعاينات تعمل من نفس الأصل).
const BASE = (import.meta.env.VITE_API_URL as string | undefined) ?? "";
const KEY = "pss_tokens";

export interface Tokens { access_token: string; refresh_token: string }
export interface Identity {
  user_id: string; email: string | null; username: string; full_name: string;
  is_super_admin: boolean; roles: string[]; permissions: string[]; station_ids: string[];
}

export interface FieldError { field: string; message: string }

export class ApiError extends Error {
  constructor(public status: number, message: string, public details?: FieldError[]) { super(message); }
}

export const SESSION_EXPIRED_EVENT = "pss:session-expired";

export const tokenStore = {
  get(): Tokens | null {
    const raw = sessionStorage.getItem(KEY);
    return raw ? (JSON.parse(raw) as Tokens) : null;
  },
  set(t: Tokens) { sessionStorage.setItem(KEY, JSON.stringify(t)); },
  clear() { sessionStorage.removeItem(KEY); },
};

async function raw(path: string, init: RequestInit, token?: string): Promise<Response> {
  const headers: Record<string, string> = { "Content-Type": "application/json" };
  if (token) headers.Authorization = `Bearer ${token}`;
  return fetch(`${BASE}${path}`, { ...init, headers: { ...headers, ...(init.headers as object) } });
}

async function refresh(): Promise<boolean> {
  const t = tokenStore.get();
  if (!t) return false;
  const res = await raw("/api/v1/auth/refresh", { method: "POST", body: JSON.stringify({ refresh_token: t.refresh_token }) });
  if (!res.ok) { tokenStore.clear(); return false; }
  tokenStore.set((await res.json()) as Tokens);
  return true;
}

export function errorText(status: number, body: unknown): string {
  const detail = (body as { detail?: unknown } | null)?.detail;
  if (typeof detail === "string") return detail;
  const msg = (body as { message?: unknown } | null)?.message;
  if (typeof msg === "string") return msg;
  if (status === 403) return "ليست لديك صلاحية لهذا الإجراء";
  if (status === 409) return "تعارض: العملية غير مسموحة في الحالة الحالية";
  if (status === 404) return "غير موجود";
  if (status === 422) return "بيانات غير صالحة";
  return `خطأ (${status})`;
}

export async function api<T>(path: string, init: RequestInit = {}): Promise<T> {
  let res = await raw(path, init, tokenStore.get()?.access_token);
  if (res.status === 401 && tokenStore.get()) {
    if (await refresh()) res = await raw(path, init, tokenStore.get()?.access_token);
    else window.dispatchEvent(new Event(SESSION_EXPIRED_EVENT)); // 6-C4: العودة إلى تسجيل الدخول
  }
  if (!res.ok) {
    let body: unknown = null;
    try { body = await res.json(); } catch { /* no body */ }
    const details = (body as { details?: FieldError[] } | null)?.details;
    throw new ApiError(res.status, errorText(res.status, body), Array.isArray(details) ? details : undefined);
  }
  if ((init.method ?? "GET") !== "GET") cache.clear(); // أي كتابة ناجحة تبطل المخزن
  return res.status === 204 ? (undefined as T) : ((await res.json()) as T);
}

// A2: تخزين مؤقت قصير للمراجع شبه الثابتة (محطات، مناطق، تعرفات). GET فقط، ويُمسح عند أي كتابة ناجحة.
const cache = new Map<string, { t: number; data: unknown }>();
export async function apiCached<T>(path: string, ttlMs = 300_000): Promise<T> {
  const hit = cache.get(path);
  if (hit && Date.now() - hit.t < ttlMs) return hit.data as T;
  const data = await api<T>(path);
  cache.set(path, { t: Date.now(), data });
  return data;
}

export async function login(email: string, password: string): Promise<void> {
  const res = await raw("/api/v1/auth/login", { method: "POST", body: JSON.stringify({ email, password }) });
  if (!res.ok) throw new ApiError(res.status, res.status === 401 ? "بيانات الدخول غير صحيحة" : errorText(res.status, null));
  tokenStore.set((await res.json()) as Tokens);
}

export const hasPermission = (me: Identity | null, code?: string) =>
  !code || !!me && (me.is_super_admin || me.permissions.includes(code));
