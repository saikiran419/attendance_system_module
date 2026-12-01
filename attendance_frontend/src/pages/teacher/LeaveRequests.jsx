import { useCallback, useEffect, useState } from "react";
import { Check, X } from "lucide-react";
import { teacherApi } from "../../api/endpoints";
import { errorMessage } from "../../api/client";
import { EmptyState, ErrorState, LeaveStatusBadge, Pagination, Spinner, useToast } from "../../components/ui";
import { useAttendanceSocket } from "../../hooks/useAttendanceSocket";
import { formatDate, formatDateTime } from "../../utils/format";
import { notifyNotificationsChanged } from "../../utils/notificationEvents";

const TABS = [
  ["PENDING", "Pending"],
  ["APPROVED", "Approved"],
  ["REJECTED", "Rejected"],
  ["", "All"],
];

export default function LeaveRequests() {
  const toast = useToast();
  const [status, setStatus] = useState("PENDING");
  const [page, setPage] = useState(1);
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");
  const [review, setReview] = useState(null); // { leave, approve }

  const load = useCallback(() => {
    setError("");
    const params = { page };
    if (status) params.status = status;
    teacherApi
      .leaves(params)
      .then(setResult)
      .catch((e) => setError(errorMessage(e, "Could not load leave requests.")));
  }, [page, status]);

  useEffect(load, [load]);

  // New requests or cancellations from students show up without a refresh.
  useAttendanceSocket((msg) => {
    if (msg.event === "leave.updated") load();
  });

  const submitReview = async (note) => {
    const { leave, approve } = review;
    try {
      await (approve ? teacherApi.approveLeave(leave.id, note) : teacherApi.rejectLeave(leave.id, note));
      toast(`Leave ${approve ? "approved" : "rejected"} for ${leave.student_name}. The student has been notified.`);
      notifyNotificationsChanged();
      load();
    } catch (e) {
      toast(errorMessage(e), "error");
      load();
    } finally {
      setReview(null);
    }
  };

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-semibold">Leave requests</h1>
          <p className="text-sm text-slate-500">Requests from students in your assigned classes.</p>
        </div>
        <div className="inline-flex rounded-lg border border-slate-300 bg-white p-1">
          {TABS.map(([value, label]) => (
            <button
              key={label}
              onClick={() => {
                setPage(1);
                setStatus(value);
              }}
              className={`rounded-md px-4 py-1.5 text-sm font-medium ${status === value ? "bg-brand-600 text-white" : "text-slate-600"}`}
            >
              {label}
            </button>
          ))}
        </div>
      </div>

      {error ? (
        <ErrorState message={error} onRetry={load} />
      ) : !result ? (
        <Spinner />
      ) : result.results.length === 0 ? (
        <div className="card">
          <EmptyState title={status === "PENDING" ? "No pending leave requests" : "No leave requests"} />
        </div>
      ) : (
        <div className="card overflow-hidden p-0">
          <ul className="divide-y divide-slate-100">
            {result.results.map((l) => (
              <li key={l.id} className="flex flex-wrap items-start gap-4 p-4">
                <div className="min-w-0 flex-1">
                  <p className="flex flex-wrap items-center gap-2 font-medium">
                    {l.student_name}
                    <span className="text-sm font-normal text-slate-500">
                      {l.student_code} · Class {l.class_label}
                    </span>
                    <LeaveStatusBadge status={l.status} />
                  </p>
                  <p className="mt-1 text-sm text-slate-700">
                    {formatDate(l.start_date)}
                    {l.end_date !== l.start_date && <> – {formatDate(l.end_date)}</>} · {l.days} day(s)
                  </p>
                  <p className="mt-1 break-words text-sm text-slate-600">Reason: {l.reason}</p>
                  <p className="mt-2 text-xs text-slate-400">
                    Applied {formatDateTime(l.created_at)}
                    {l.reviewed_by_name && <> · {l.status.toLowerCase()} by {l.reviewed_by_name} on {formatDateTime(l.reviewed_at)}</>}
                  </p>
                  {l.review_note && <p className="mt-1 text-xs text-slate-500">Note: “{l.review_note}”</p>}
                </div>
                {l.status === "PENDING" && (
                  <div className="flex gap-2">
                    <button className="btn-present" onClick={() => setReview({ leave: l, approve: true })}>
                      <Check size={16} /> Approve
                    </button>
                    <button className="btn-absent" onClick={() => setReview({ leave: l, approve: false })}>
                      <X size={16} /> Reject
                    </button>
                  </div>
                )}
              </li>
            ))}
          </ul>
          <Pagination page={page} count={result.count} onChange={setPage} />
        </div>
      )}

      {review && <ReviewDialog review={review} onSubmit={submitReview} onCancel={() => setReview(null)} />}
    </div>
  );
}

function ReviewDialog({ review, onSubmit, onCancel }) {
  const { leave, approve } = review;
  const [note, setNote] = useState("");
  const [busy, setBusy] = useState(false);

  const submit = async (e) => {
    e.preventDefault();
    setBusy(true);
    await onSubmit(note.trim());
  };

  return (
    <div className="fixed inset-0 z-40 flex items-center justify-center bg-slate-900/40 p-4" role="dialog" aria-modal="true">
      <form className="card w-full max-w-md" onSubmit={submit}>
        <h3 className="text-lg font-semibold">{approve ? "Approve" : "Reject"} leave?</h3>
        <p className="mt-2 text-sm text-slate-600">
          {leave.student_name} · {formatDate(leave.start_date)}
          {leave.end_date !== leave.start_date && <> – {formatDate(leave.end_date)}</>} ({leave.days} day(s)).
          The student will be notified.
        </p>
        <label className="label mt-4" htmlFor="review-note">Note to student (optional)</label>
        <textarea
          id="review-note"
          className="input min-h-20"
          maxLength={255}
          placeholder={approve ? "e.g. Get well soon" : "e.g. Exams are scheduled that day"}
          value={note}
          onChange={(e) => setNote(e.target.value)}
        />
        <div className="mt-5 flex justify-end gap-2">
          <button type="button" className="btn-ghost" onClick={onCancel} disabled={busy}>Cancel</button>
          <button className={approve ? "btn-present" : "btn-absent"} disabled={busy}>
            {approve ? <Check size={16} /> : <X size={16} />} {approve ? "Approve" : "Reject"}
          </button>
        </div>
      </form>
    </div>
  );
}
