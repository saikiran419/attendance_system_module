import { useCallback, useEffect, useState } from "react";
import { BellOff, CheckCheck } from "lucide-react";
import { notificationApi } from "../../api/endpoints";
import { errorMessage } from "../../api/client";
import { EmptyState, ErrorState, Pagination, Spinner, useToast } from "../../components/ui";
import { useAttendanceSocket } from "../../hooks/useAttendanceSocket";
import { formatDateTime } from "../../utils/format";
import { notifyNotificationsChanged } from "../../utils/notificationEvents";

export default function Notifications() {
  const toast = useToast();
  const [unreadOnly, setUnreadOnly] = useState(false);
  const [page, setPage] = useState(1);
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");

  const load = useCallback(() => {
    setError("");
    const params = { page };
    if (unreadOnly) params.unread = "true";
    notificationApi
      .list(params)
      .then(setResult)
      .catch((e) => setError(errorMessage(e, "Could not load notifications.")));
  }, [page, unreadOnly]);

  useEffect(load, [load]);

  // New alerts arrive over the socket; refresh the first page so they show up immediately.
  useAttendanceSocket((msg) => {
    if (msg.event === "notification.created" && page === 1) load();
  });

  const markRead = async (id) => {
    try {
      await notificationApi.markRead(id);
      notifyNotificationsChanged();
      load();
    } catch (e) {
      toast(errorMessage(e), "error");
    }
  };

  const markAll = async () => {
    try {
      const res = await notificationApi.markAllRead();
      toast(`${res.updated} notification(s) marked as read.`);
      notifyNotificationsChanged();
      load();
    } catch (e) {
      toast(errorMessage(e), "error");
    }
  };

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-semibold">Notifications</h1>
          <p className="text-sm text-slate-500">Alerts about attendance and leave, newest first.</p>
        </div>
        <div className="flex gap-2">
          <button className="btn-ghost" onClick={() => { setPage(1); setUnreadOnly((v) => !v); }}>
            {unreadOnly ? "Show all" : "Unread only"}
          </button>
          <button className="btn-primary" onClick={markAll}>
            <CheckCheck size={16} /> Mark all read
          </button>
        </div>
      </div>

      {error ? (
        <ErrorState message={error} onRetry={load} />
      ) : !result ? (
        <Spinner />
      ) : result.results.length === 0 ? (
        <EmptyState title="No notifications" hint="Attendance and leave updates will appear here." />
      ) : (
        <div className="card overflow-hidden p-0">
          <ul className="divide-y divide-slate-100">
            {result.results.map((n) => (
              <li key={n.id} className={`flex items-start gap-4 p-4 ${n.is_read ? "" : "bg-brand-50/50"}`}>
                <div className="flex-1">
                  <p className="flex items-center gap-2 font-medium">
                    {!n.is_read && <span className="h-2 w-2 rounded-full bg-rose-600" aria-label="Unread" />}
                    {n.title}
                  </p>
                  <p className="mt-1 text-sm text-slate-600">{n.message}</p>
                  <p className="mt-2 text-xs text-slate-400">{formatDateTime(n.created_at)}</p>
                </div>
                {!n.is_read && (
                  <button className="btn-ghost px-2.5 py-1" onClick={() => markRead(n.id)}>
                    <BellOff size={14} /> Mark read
                  </button>
                )}
              </li>
            ))}
          </ul>
          <Pagination page={page} count={result.count} onChange={setPage} />
        </div>
      )}
    </div>
  );
}
