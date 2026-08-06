import axios, { type AxiosError } from "axios";
import type { ApiErrorBody } from "../types";

// Read from Vite env at build time. See .env.example — VITE_API_BASE_URL.
const API_BASE_URL = import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000";

export const apiClient = axios.create({
  baseURL: API_BASE_URL,
  headers: { "Content-Type": "application/json" },
});

const TOKEN_STORAGE_KEY = "neighbourplate_token";

export function getStoredToken(): string | null {
  return localStorage.getItem(TOKEN_STORAGE_KEY);
}

export function setStoredToken(token: string): void {
  localStorage.setItem(TOKEN_STORAGE_KEY, token);
}

export function clearStoredToken(): void {
  localStorage.removeItem(TOKEN_STORAGE_KEY);
}

// Attach the JWT to every outgoing request, if we have one.
apiClient.interceptors.request.use((config) => {
  const token = getStoredToken();
  if (token && config.headers) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

/**
 * A normalized, human-readable error class. Every API call in this app should
 * eventually throw this (not a raw AxiosError), so components only ever need
 * to handle one error shape: `catch (err) { setError((err as ApiError).message) }`.
 */
export class ApiError extends Error {
  status: number | undefined;
  constructor(message: string, status?: number) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

// Normalize every failure into an ApiError with the backend's `detail` message,
// and handle the one cross-cutting concern (401 -> log out) in exactly one place.
apiClient.interceptors.response.use(
  (response) => response,
  (error: AxiosError<ApiErrorBody>) => {
    if (error.response?.status === 401) {
      // Token is missing/expired/invalid — clear it so the app doesn't keep
      // retrying with a dead token, and let the UI redirect to login.
      clearStoredToken();
    }

    const detail = error.response?.data?.detail;
    const message = detail || error.message || "Something went wrong. Please try again.";
    return Promise.reject(new ApiError(message, error.response?.status));
  }
);
