// Talks to /api with the staff member's token. The token lives in sessionStorage:
// lab computers are shared, so closing the browser signs the staff member out.

const KEY = "staffToken";

export const session = {
  get token() { try { return sessionStorage.getItem(KEY) || ""; } catch { return ""; } },
  set token(value) {
    try { value ? sessionStorage.setItem(KEY, value) : sessionStorage.removeItem(KEY); } catch { /* private mode */ }
  },
  me: null,       // the signed-in staff member (with permissions)
  school: null,   // the school profile
};

export class ApiError extends Error {
  constructor(status, body) {
    const err = body?.error || {};
    super(err.message || body?.detail || `Request failed (${status})`);
    this.status = status;
    this.code = err.code || "";
    this.details = err.details || {};
  }
}

let onSignedOut = () => {};
export function whenSignedOut(fn) { onSignedOut = fn; }

export async function api(path, { method = "GET", body, headers = {}, raw = false } = {}) {
  const opts = { method, headers: { ...headers } };
  if (session.token) opts.headers.Authorization = `Bearer ${session.token}`;
  if (body instanceof Blob || typeof body === "string") {
    opts.body = body;
  } else if (body !== undefined) {
    opts.headers["Content-Type"] = "application/json";
    opts.body = JSON.stringify(body);
  }
  const res = await fetch(`/api${path}`, opts);
  if (raw && res.ok) return res;
  if (res.status === 204) return null;
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    const error = new ApiError(res.status, data);
    if (res.status === 401 && session.token && !path.startsWith("/auth/login")) {
      session.token = "";
      session.me = null;
      onSignedOut();
    }
    throw error;
  }
  return data;
}

export const can = (permission) => !!session.me?.permissions?.includes(permission);
export const hasRole = (...roles) => roles.some((r) => session.me?.roles?.includes(r));
