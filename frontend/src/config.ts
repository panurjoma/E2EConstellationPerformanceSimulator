export const DEFAULT_API_URL = "http://127.0.0.1:8000";

/** Base URL of the E2EPS API from ``VITE_E2EPS_API_URL``, or the local default of ``make e2eps-api``. */
export function apiBaseUrl(env: Record<string, string | boolean | undefined>): string {
  const value = env.VITE_E2EPS_API_URL;
  return typeof value === "string" && value.trim() !== "" ? value.trim() : DEFAULT_API_URL;
}
