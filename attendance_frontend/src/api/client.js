import axios from "axios";
import { clearSession, getSession, saveSession } from "../utils/storage";

const baseURL = import.meta.env.VITE_API_BASE_URL || "/api";

export const api = axios.create({ baseURL, timeout: 15000 });

api.interceptors.request.use((config) => {
  const session = getSession();
  if (session?.access) config.headers.Authorization = `Bearer ${session.access}`;
  return config;
});

let refreshPromise = null;

// On 401, try one silent refresh with the refresh token, then retry the original request.
api.interceptors.response.use(
  (response) => response,
  async (error) => {
    const original = error.config;
    const session = getSession();
    const isAuthCall = original?.url?.includes("/auth/");
    if (error.response?.status !== 401 || original._retried || isAuthCall || !session?.refresh) {
      return Promise.reject(error);
    }
    original._retried = true;
    try {
      refreshPromise ??= axios
        .post(`${baseURL}/auth/token/refresh/`, { refresh: session.refresh })
        .finally(() => (refreshPromise = null));
      const { data } = await refreshPromise;
      saveSession({ ...session, access: data.access, refresh: data.refresh ?? session.refresh });
      original.headers.Authorization = `Bearer ${data.access}`;
      return api(original);
    } catch {
      clearSession();
      window.dispatchEvent(new Event("session-expired"));
      return Promise.reject(error);
    }
  }
);

// Normalise DRF's error envelope into a readable message for toasts.
export function errorMessage(error, fallback = "Something went wrong.") {
  const data = error?.response?.data;
  if (data?.error?.message) {
    const details = data.error.details;
    if (details && typeof details === "object") {
      const first = Object.values(details).flat()[0];
      if (typeof first === "string") return first;
    }
    return data.error.message;
  }
  if (!error?.response) return "Network error. Check that the server is running.";
  return fallback;
}
