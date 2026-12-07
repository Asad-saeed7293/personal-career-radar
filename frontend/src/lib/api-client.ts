const API_BASE_URL = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000/api";
const DEFAULT_TIMEOUT_MS = 15_000;
const REFRESH_TIMEOUT_MS = 120_000;
let csrfToken: string | null = null;

export class ApiError extends Error {
  status: number;
  code: string;

  constructor(status: number, code: string, message: string) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.code = code;
  }
}

async function handleResponse<T>(response: Response): Promise<T> {
  if (!response.ok) {
    let code = "unknown_error";
    let message = `Request failed with status ${response.status}`;
    try {
      const body = await response.json();
      if (body?.error?.code) code = body.error.code;
      if (body?.error?.message) message = body.error.message;
    } catch {
      // response had no JSON body; keep the defaults above
    }
    throw new ApiError(response.status, code, message);
  }
  const body = await response.json();
  if (body && typeof body === "object" && typeof body.csrf_token === "string") {
    csrfToken = body.csrf_token;
  }
  return body as T;
}

async function csrfHeaders(path: string): Promise<Record<string, string>> {
  if (["/auth/login", "/auth/setup", "/auth/password-reset"].includes(path)) return {};
  if (!csrfToken) {
    const tokenResponse = await fetch(`${API_BASE_URL}/auth/csrf`, {
      credentials: "include",
      signal: AbortSignal.timeout(DEFAULT_TIMEOUT_MS),
    });
    const tokenBody = await handleResponse<{ csrf_token: string }>(tokenResponse);
    csrfToken = tokenBody.csrf_token;
  }
  return { "X-CSRF-Token": csrfToken };
}

export function clearAuthTokens() {
  csrfToken = null;
}

function buildUrl(path: string, params?: Record<string, string | number | boolean>): string {
  const url = new URL(`${API_BASE_URL}${path}`);
  if (params) {
    for (const [key, value] of Object.entries(params)) {
      if (value !== undefined && value !== null) {
        url.searchParams.set(key, String(value));
      }
    }
  }
  return url.toString();
}

export async function apiGet<T>(path: string, params?: Record<string, string | number | boolean>): Promise<T> {
  const response = await fetch(buildUrl(path, params), {
    credentials: "include",
    signal: AbortSignal.timeout(DEFAULT_TIMEOUT_MS),
  });
  return handleResponse<T>(response);
}

export async function apiPost<T>(path: string, body?: unknown): Promise<T> {
  const securityHeaders = await csrfHeaders(path);
  const response = await fetch(`${API_BASE_URL}${path}`, {
    method: "POST",
    credentials: "include",
    headers: { "Content-Type": "application/json", ...securityHeaders },
    body: body !== undefined ? JSON.stringify(body) : undefined,
    signal: AbortSignal.timeout(
      path === "/discoveries/refresh"
        ? REFRESH_TIMEOUT_MS
        : path.startsWith("/briefings/generate")
          ? 45_000
          : DEFAULT_TIMEOUT_MS,
    ),
  });
  return handleResponse<T>(response);
}

export async function apiPatch<T>(path: string, body?: unknown): Promise<T> {
  const securityHeaders = await csrfHeaders(path);
  const response = await fetch(`${API_BASE_URL}${path}`, {
    method: "PATCH",
    credentials: "include",
    headers: { "Content-Type": "application/json", ...securityHeaders },
    body: body !== undefined ? JSON.stringify(body) : undefined,
    signal: AbortSignal.timeout(DEFAULT_TIMEOUT_MS),
  });
  return handleResponse<T>(response);
}

export async function apiPut<T>(path: string, body?: unknown): Promise<T> {
  const securityHeaders = await csrfHeaders(path);
  const response = await fetch(`${API_BASE_URL}${path}`, {
    method: "PUT",
    credentials: "include",
    headers: { "Content-Type": "application/json", ...securityHeaders },
    body: body !== undefined ? JSON.stringify(body) : undefined,
    signal: AbortSignal.timeout(DEFAULT_TIMEOUT_MS),
  });
  return handleResponse<T>(response);
}
