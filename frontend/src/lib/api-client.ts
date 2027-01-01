import { authClient } from "@/features/auth/neon-auth-client";

export type ApiConfiguration = { baseUrl: string };

const defaultConfiguration: ApiConfiguration = {
  baseUrl: import.meta.env.VITE_API_BASE_URL || "/api/v1",
};

export function apiUrl(route: string, configuration: ApiConfiguration = defaultConfiguration): string {
  if (!route.trim()) throw new Error("API route must not be empty.");
  if (/^(?:[a-z]+:)?\/\//i.test(route) || /^[a-z][a-z\d+.-]*:/i.test(route)) {
    throw new Error("API route must be relative to the configured API base URL.");
  }
  const baseUrl = configuration.baseUrl.trim();
  if (!baseUrl || baseUrl.startsWith("//")) throw new Error("API base URL must be absolute or root-relative.");
  if (/[?#]/.test(baseUrl)) throw new Error("API base URL must not contain a query string or fragment.");
  if (/^[a-z][a-z\d+.-]*:\/\//i.test(baseUrl) && /:\/\/[^/]*@/.test(baseUrl)) {
    throw new Error("API base URL must not embed credentials.");
  }
  const parts = route.replace(/^\/+/, "").split("/");
  const decoded = parts.map((part) => {
    try { return decodeURIComponent(part); } catch { return part; }
  });
  if (decoded.some((part) => part === ".." || part === ".")) throw new Error("API route must not traverse outside the configured API base URL.");
  const normalizedBase = `${baseUrl.replace(/\/+$/, "")}/`;
  return new URL(parts.join("/"), new URL(normalizedBase, window.location.origin)).toString();
}

const API_BASE_URL = defaultConfiguration.baseUrl;

export class ApiError extends Error {
  constructor(
    message: string,
    readonly status: number,
  ) {
    super(message);
    this.name = "ApiError";
  }
}

async function accessToken(): Promise<string | null> {
  if (!authClient) return null;
  const session = await authClient.getSession();
  if (!session.data?.session) return null;
  const result = await authClient.token();
  return result.data?.token ?? null;
}

export async function apiRequest<T>(path: string, init: RequestInit = {}): Promise<T> {
  const token = await accessToken();
  if (!token) throw new ApiError("Sign in to continue.", 401);
  const headers = new Headers(init.headers);
  headers.set("Authorization", `Bearer ${token}`);
  if (init.body && !headers.has("Content-Type")) headers.set("Content-Type", "application/json");
  const response = await fetch(apiUrl(path, { baseUrl: API_BASE_URL }), { ...init, headers });
  if (!response.ok) {
    let message = response.status === 401 ? "Your session expired. Sign in again." : "The request could not be completed.";
    try {
      const body = (await response.json()) as { detail?: string };
      if (typeof body.detail === "string" && response.status < 500) message = body.detail;
    } catch {
      // Keep the generic message for non-JSON errors.
    }
    throw new ApiError(message, response.status);
  }
  if (response.status === 204) return undefined as T;
  return (await response.json()) as T;
}

export function jsonBody(value: unknown): string {
  return JSON.stringify(value);
}
