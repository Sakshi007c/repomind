import axios, { AxiosError } from "axios";
import type { ApiErrorBody } from "@/lib/types";

const TOKEN_KEY = "repomind.jwt";

export const tokenStore = {
  get: () => localStorage.getItem(TOKEN_KEY),
  set: (t: string) => localStorage.setItem(TOKEN_KEY, t),
  clear: () => localStorage.removeItem(TOKEN_KEY),
};

// In dev, Vite proxies /api -> :8000, so a relative baseURL works everywhere.
const baseURL = `${import.meta.env.VITE_API_URL ?? ""}/api`;

export const api = axios.create({ baseURL });

api.interceptors.request.use((config) => {
  const token = tokenStore.get();
  if (token) {
    config.headers = config.headers ?? {};
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

// Callback set by the auth provider so a 401 can bounce the user to login.
let onUnauthorized: (() => void) | null = null;
export const setUnauthorizedHandler = (fn: () => void) => {
  onUnauthorized = fn;
};

api.interceptors.response.use(
  (res) => res,
  (error: AxiosError<ApiErrorBody>) => {
    if (error.response?.status === 401 && onUnauthorized) onUnauthorized();
    return Promise.reject(error);
  },
);

/** Pull the backend's typed error message out of an axios error. */
export function apiErrorMessage(err: unknown, fallback = "Something went wrong"): string {
  const ax = err as AxiosError<ApiErrorBody>;
  const data = ax?.response?.data;
  if (data?.error?.message) return data.error.message;
  // FastAPI validation errors come back under `detail`.
  const detail = (data as unknown as { detail?: unknown })?.detail;
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail) && detail[0]?.msg) return String(detail[0].msg);
  if (ax?.message) return ax.message;
  return fallback;
}
