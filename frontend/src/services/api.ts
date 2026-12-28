const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000/api/v1";
export const WS_URL = process.env.NEXT_PUBLIC_WS_URL ?? "ws://localhost:8000";

export const ACCESS_KEY = "cyberguard_access_token";
export const REFRESH_KEY = "cyberguard_refresh_token";

export function getAccessToken(): string | null {
  if (typeof window === "undefined") return null;
  return window.localStorage.getItem(ACCESS_KEY);
}
export function getRefreshToken(): string | null {
  if (typeof window === "undefined") return null;
  return window.localStorage.getItem(REFRESH_KEY);
}
export function setTokens(access: string, refresh?: string): void {
  if (typeof window === "undefined") return;
  window.localStorage.setItem(ACCESS_KEY, access);
  if (refresh) window.localStorage.setItem(REFRESH_KEY, refresh);
}
export function clearTokens(): void {
  if (typeof window === "undefined") return;
  window.localStorage.removeItem(ACCESS_KEY);
  window.localStorage.removeItem(REFRESH_KEY);
}
export function hasToken(): boolean {
  return Boolean(getAccessToken());
}

export class ApiError extends Error {
  status: number;
  constructor(message: string, status: number) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

async function parseError(res: Response): Promise<string> {
  try {
    const data = (await res.clone().json()) as { detail?: unknown };
    if (typeof data.detail === "string") return data.detail;
    if (Array.isArray(data.detail)) {
      return data.detail
        .map((d) => (typeof d === "object" && d !== null && "msg" in d ? String((d as { msg: unknown }).msg) : String(d)))
        .join("; ");
    }
    if (data.detail) return JSON.stringify(data.detail);
  } catch { /* fall through */ }
  return `Request failed (${res.status})`;
}

let refreshing: Promise<boolean> | null = null;

async function tryRefresh(): Promise<boolean> {
  if (refreshing) return refreshing;
  refreshing = (async () => {
    const refresh = getRefreshToken();
    if (!refresh) return false;
    try {
      const res = await fetch(`${API_URL}/auth/refresh`, {
        method: "POST",
        headers: { "Content-Type": "application/json", "Bypass-Tunnel-Reminder": "true" },
        body: JSON.stringify({ refresh_token: refresh }),
      });
      if (!res.ok) return false;
      const data = (await res.json()) as { access_token: string; refresh_token?: string };
      setTokens(data.access_token, data.refresh_token);
      return true;
    } catch {
      return false;
    } finally {
      refreshing = null;
    }
  })();
  return refreshing;
}

export interface RequestOptions {
  method?: string;
  body?: unknown;
  formData?: FormData;
  auth?: boolean;
}

async function rawFetch(path: string, opts: RequestOptions): Promise<Response> {
  const headers: Record<string, string> = { "Bypass-Tunnel-Reminder": "true" };
  if (!opts.formData) headers["Content-Type"] = "application/json";
  if (opts.auth !== false) {
    const token = getAccessToken();
    if (token) headers["Authorization"] = `Bearer ${token}`;
  }
  return fetch(`${API_URL}${path}`, {
    method: opts.method ?? (opts.body !== undefined || opts.formData ? "POST" : "GET"),
    headers,
    body: opts.formData ?? (opts.body !== undefined ? JSON.stringify(opts.body) : undefined),
  });
}

export async function api<T>(path: string, opts: RequestOptions = {}): Promise<T> {
  let res: Response;
  try {
    res = await rawFetch(path, opts);
  } catch {
    throw new ApiError("Cannot reach the CyberGuard API. Is the backend running on port 8000?", 0);
  }
  if (res.status === 401 && opts.auth !== false && (await tryRefresh())) {
    res = await rawFetch(path, opts); // retry exactly once after refresh
  }
  if (!res.ok) {
    if (res.status === 401) clearTokens();
    throw new ApiError(await parseError(res), res.status);
  }
  if (res.status === 204) return undefined as T;
  return (await res.json()) as T;
}

/** Download a protected file (PDF/DOCX/CSV) with auth + one refresh retry. */
export async function downloadFile(path: string, filename: string): Promise<void> {
  let res = await rawFetch(path, { method: "GET" });
  if (res.status === 401 && (await tryRefresh())) res = await rawFetch(path, { method: "GET" });
  if (!res.ok) throw new ApiError(await parseError(res), res.status);
  const blob = await res.blob();
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
  URL.revokeObjectURL(url);
}

export function buildQuery(params: Record<string, string | number | boolean | undefined | null>): string {
  const q = new URLSearchParams();
  for (const [k, v] of Object.entries(params)) {
    if (v !== undefined && v !== null && v !== "") q.set(k, String(v));
  }
  const s = q.toString();
  return s ? `?${s}` : "";
}

export interface ServerEvent {
  type: string;
  message: string;
  data: Record<string, unknown>;
  timestamp: string;
}

/** Subscribe to the real-event websocket (live traffic, analysis progress). */
export function connectEvents(onEvent: (event: ServerEvent) => void): () => void {
  const token = getAccessToken();
  const base = WS_URL.replace(/\/$/, "");
  const url = `${base}/ws/events?token=${encodeURIComponent(token ?? "")}`;
  let ws: WebSocket | null = null;
  let closed = false;
  let retry: ReturnType<typeof setTimeout> | null = null;
  const open = () => {
    ws = new WebSocket(url);
    ws.onmessage = (msg) => {
      try { onEvent(JSON.parse(String(msg.data)) as ServerEvent); } catch { /* ignore */ }
    };
    ws.onclose = () => { if (!closed) retry = setTimeout(open, 3000); };
  };
  open();
  return () => { closed = true; if (retry) clearTimeout(retry); ws?.close(); };
}
