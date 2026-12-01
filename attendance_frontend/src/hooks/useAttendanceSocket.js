import { useEffect, useRef } from "react";
import { getSession } from "../utils/storage";

/**
 * Subscribes to live attendance/notification events.
 * Reconnects with backoff; re-reads the access token on each attempt so a refreshed token is used.
 */
export function useAttendanceSocket(onMessage, enabled = true) {
  const handlerRef = useRef(onMessage);
  handlerRef.current = onMessage;

  useEffect(() => {
    if (!enabled) return undefined;
    let socket = null;
    let retryTimer = null;
    let attempts = 0;
    let closedByUs = false;

    const url = () => {
      const explicit = import.meta.env.VITE_WS_URL;
      const token = encodeURIComponent(getSession()?.access ?? "");
      if (explicit) return `${explicit}?token=${token}`;
      const scheme = window.location.protocol === "https:" ? "wss" : "ws";
      return `${scheme}://${window.location.host}/ws/attendance/?token=${token}`;
    };

    const connect = () => {
      socket = new WebSocket(url());
      socket.onopen = () => {
        attempts = 0;
      };
      socket.onmessage = (event) => {
        try {
          handlerRef.current?.(JSON.parse(event.data));
        } catch {
          // Ignore malformed frames.
        }
      };
      socket.onclose = (event) => {
        // 4401/4403 mean the server rejected us; retrying would not help.
        if (closedByUs || [4401, 4403].includes(event.code)) return;
        attempts += 1;
        retryTimer = setTimeout(connect, Math.min(1000 * 2 ** attempts, 15000));
      };
    };

    connect();
    return () => {
      closedByUs = true;
      clearTimeout(retryTimer);
      socket?.close();
    };
  }, [enabled]);
}
