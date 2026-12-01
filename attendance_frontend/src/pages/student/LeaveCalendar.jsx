import { useCallback, useEffect, useMemo, useState } from "react";
import { CalendarPlus, ChevronLeft, ChevronRight, X } from "lucide-react";
import { studentApi } from "../../api/endpoints";
import { errorMessage } from "../../api/client";
import { ConfirmDialog, EmptyState, ErrorState, LeaveStatusBadge, Spinner, useToast } from "../../components/ui";
import { useAttendanceSocket } from "../../hooks/useAttendanceSocket";
import { formatDate, formatDateTime, todayISO } from "../../utils/format";

const WEEKDAYS = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"];
const pad = (n) => String(n).padStart(2, "0");
const isoOf = (y, m, d) => `${y}-${pad(m)}-${pad(d)}`;
const daysBetween = (a, b) => Math.round((new Date(b) - new Date(a)) / 86400000) + 1;

// Approved/pending leave wins over a rejected one when both cover a day.
const LEAVE_PRIORITY = { APPROVED: 3, PENDING: 2, REJECTED: 1 };

/** Monthly attendance + leave calendar where the student picks dates and applies for leave. */
export default function LeaveCalendar() {
  const today = todayISO();
  const [cursor, setCursor] = useState(() => {
    const [y, m] = today.split("-").map(Number);
    return { year: y, month: m };
  });
  const [month, setMonth] = useState(null);
  const [error, setError] = useState("");
  const [selection, setSelection] = useState({ start: null, end: null });
  const [reloadKey, setReloadKey] = useState(0);
  const reload = () => setReloadKey((k) => k + 1);

  useEffect(() => {
    setError("");
    studentApi
      .monthly(cursor)
      .then(setMonth)
      .catch((e) => setError(errorMessage(e, "Could not load the calendar.")));
  }, [cursor, reloadKey]);

  // Teacher decisions and new attendance arrive live; refresh the calendar and the request list.
  useAttendanceSocket((msg) => {
    if (["leave.updated", "attendance.updated"].includes(msg.event)) reload();
  });

  const { attendanceByDay, leaveByDay } = useMemo(() => {
    const attendance = {};
    const leave = {};
    for (const r of month?.records ?? []) attendance[r.attendance_date] = r.status;
    for (const l of month?.leaves ?? []) {
      // ISO date strings parse as UTC midnight, so step in UTC to stay on whole days.
      for (let d = new Date(l.start_date); d <= new Date(l.end_date); d.setUTCDate(d.getUTCDate() + 1)) {
        const iso = d.toISOString().slice(0, 10);
        if (!leave[iso] || LEAVE_PRIORITY[l.status] > LEAVE_PRIORITY[leave[iso].status]) leave[iso] = l;
      }
    }
    return { attendanceByDay: attendance, leaveByDay: leave };
  }, [month]);

  const blocked = (iso) => iso < today || ["APPROVED", "PENDING"].includes(leaveByDay[iso]?.status);

  const pick = (iso) => {
    if (blocked(iso)) return;
    setSelection(({ start, end }) => {
      if (!start || end || iso < start) return { start: iso, end: null };
      return { start, end: iso };
    });
  };

  const shiftMonth = (delta) =>
    setCursor(({ year, month: m }) => {
      const d = new Date(year, m - 1 + delta, 1);
      return { year: d.getFullYear(), month: d.getMonth() + 1 };
    });

  const firstWeekday = new Date(cursor.year, cursor.month - 1, 1).getDay();
  const daysInMonth = new Date(cursor.year, cursor.month, 0).getDate();
  const title = new Date(cursor.year, cursor.month - 1, 1).toLocaleDateString(undefined, { month: "long", year: "numeric" });
  const rangeEnd = selection.end || selection.start;

  return (
    <div className="space-y-6">
      <div className="grid gap-6 xl:grid-cols-3">
        <div className="card xl:col-span-2">
          <div className="mb-4 flex items-center justify-between">
            <h2 className="font-semibold">Monthly calendar</h2>
            <div className="flex items-center gap-2">
              <button className="btn-ghost px-2" onClick={() => shiftMonth(-1)} aria-label="Previous month"><ChevronLeft size={16} /></button>
              <span className="w-36 text-center text-sm font-medium">{title}</span>
              <button className="btn-ghost px-2" onClick={() => shiftMonth(1)} aria-label="Next month"><ChevronRight size={16} /></button>
            </div>
          </div>

          {error ? (
            <ErrorState message={error} onRetry={reload} />
          ) : !month ? (
            <Spinner label="Loading calendar..." />
          ) : (
            <>
              <div className="grid grid-cols-7 gap-1 text-center text-xs font-medium text-slate-500">
                {WEEKDAYS.map((w) => <div key={w} className="py-1">{w}</div>)}
              </div>
              <div className="grid grid-cols-7 gap-1">
                {Array.from({ length: firstWeekday }, (_, i) => <div key={`pad-${i}`} />)}
                {Array.from({ length: daysInMonth }, (_, i) => {
                  const iso = isoOf(cursor.year, cursor.month, i + 1);
                  return (
                    <DayCell
                      key={iso}
                      day={i + 1}
                      isToday={iso === today}
                      attendance={attendanceByDay[iso]}
                      leave={leaveByDay[iso]}
                      selected={selection.start && iso >= selection.start && iso <= rangeEnd}
                      disabled={blocked(iso)}
                      onClick={() => pick(iso)}
                    />
                  );
                })}
              </div>
              <Legend />
            </>
          )}
        </div>

        <ApplyForm
          selection={selection}
          onClear={() => setSelection({ start: null, end: null })}
          onApplied={() => {
            setSelection({ start: null, end: null });
            reload();
          }}
        />
      </div>

      <MyLeaves reloadKey={reloadKey} onChanged={reload} />
    </div>
  );
}

function DayCell({ day, isToday, attendance, leave, selected, disabled, onClick }) {
  let tone = "bg-white text-slate-700";
  let note = "";
  if (leave?.status === "APPROVED") [tone, note] = ["bg-sky-100 text-sky-800", "Leave"];
  else if (leave?.status === "PENDING") [tone, note] = ["bg-amber-100 text-amber-800", "Pending"];
  else if (attendance === "PRESENT") [tone, note] = ["bg-emerald-100 text-emerald-800", "Present"];
  else if (attendance === "ABSENT") [tone, note] = ["bg-rose-100 text-rose-800", "Absent"];
  else if (leave?.status === "REJECTED") [tone, note] = ["bg-white text-slate-700", "Rejected"];
  if (selected) tone = "bg-brand-600 text-white";

  return (
    <button
      type="button"
      onClick={onClick}
      disabled={disabled}
      title={leave ? `Leave ${leave.status.toLowerCase()}: ${leave.reason}` : undefined}
      className={`flex h-16 flex-col items-start justify-between rounded-lg border p-1.5 text-left text-sm transition sm:h-20 ${tone} ${
        isToday ? "border-brand-500 ring-1 ring-brand-500" : "border-slate-200"
      } ${disabled ? "cursor-default" : "hover:border-brand-500"} ${disabled && !leave && !attendance ? "opacity-50" : ""}`}
    >
      <span className="font-medium">{day}</span>
      {note && <span className="truncate text-[10px] font-medium uppercase tracking-wide sm:text-xs">{note}</span>}
    </button>
  );
}

function Legend() {
  const items = [
    ["bg-emerald-100", "Present"],
    ["bg-rose-100", "Absent"],
    ["bg-sky-100", "Approved leave"],
    ["bg-amber-100", "Pending leave"],
    ["bg-brand-600", "Selected"],
  ];
  return (
    <div className="mt-4 flex flex-wrap gap-4 text-xs text-slate-600">
      {items.map(([color, label]) => (
        <span key={label} className="flex items-center gap-1.5">
          <span className={`h-3 w-3 rounded ${color}`} /> {label}
        </span>
      ))}
    </div>
  );
}

function ApplyForm({ selection, onClear, onApplied }) {
  const toast = useToast();
  const [reason, setReason] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const { start } = selection;
  const end = selection.end || selection.start;

  const submit = async (e) => {
    e.preventDefault();
    setSubmitting(true);
    try {
      await studentApi.applyLeave({ start_date: start, end_date: end, reason: reason.trim() });
      toast("Leave request sent to your teacher.");
      setReason("");
      onApplied();
    } catch (err) {
      toast(errorMessage(err, "Could not submit the leave request."), "error");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <form className="card flex flex-col gap-4" onSubmit={submit}>
      <div>
        <h2 className="font-semibold">Apply for leave</h2>
        <p className="mt-1 text-sm text-slate-500">
          Click a date on the calendar, then click a second date for a longer leave.
        </p>
      </div>

      {start ? (
        <div className="flex items-start justify-between rounded-lg bg-brand-50 p-3 text-sm text-brand-700">
          <div>
            <p className="font-medium">
              {formatDate(start)}
              {end !== start && <> – {formatDate(end)}</>}
            </p>
            <p className="text-xs">{daysBetween(start, end)} day(s)</p>
          </div>
          <button type="button" onClick={onClear} aria-label="Clear selection" className="opacity-70 hover:opacity-100">
            <X size={16} />
          </button>
        </div>
      ) : (
        <p className="rounded-lg border border-dashed border-slate-300 p-3 text-sm text-slate-500">No dates selected yet.</p>
      )}

      <div>
        <label className="label" htmlFor="leave-reason">Reason</label>
        <textarea
          id="leave-reason"
          className="input min-h-24"
          maxLength={500}
          placeholder="e.g. Fever, family function..."
          value={reason}
          onChange={(e) => setReason(e.target.value)}
        />
      </div>

      <button className="btn-primary" disabled={!start || !reason.trim() || submitting}>
        <CalendarPlus size={16} /> {submitting ? "Sending..." : "Send leave request"}
      </button>
    </form>
  );
}

function MyLeaves({ reloadKey, onChanged }) {
  const toast = useToast();
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");
  const [cancelId, setCancelId] = useState(null);

  const load = useCallback(() => {
    setError("");
    studentApi
      .leaves({ page_size: 10 })
      .then(setResult)
      .catch((e) => setError(errorMessage(e, "Could not load your leave requests.")));
  }, []);

  useEffect(load, [load, reloadKey]);

  const cancel = async () => {
    try {
      await studentApi.cancelLeave(cancelId);
      toast("Leave request cancelled.");
      onChanged();
    } catch (e) {
      toast(errorMessage(e), "error");
    } finally {
      setCancelId(null);
    }
  };

  return (
    <div className="card overflow-hidden p-0">
      <h2 className="px-5 pt-5 font-semibold">My leave requests</h2>
      {error ? (
        <ErrorState message={error} onRetry={load} />
      ) : !result ? (
        <Spinner />
      ) : result.results.length === 0 ? (
        <EmptyState title="No leave requests yet" hint="Pick dates on the calendar to apply." />
      ) : (
        <div className="mt-3 overflow-x-auto">
          <table className="min-w-full divide-y divide-slate-100">
            <thead className="bg-slate-50">
              <tr>
                <th className="th">Dates</th>
                <th className="th">Reason</th>
                <th className="th">Status</th>
                <th className="th">Teacher response</th>
                <th className="th" />
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {result.results.map((l) => (
                <tr key={l.id}>
                  <td className="td whitespace-nowrap">
                    {formatDate(l.start_date)}
                    {l.end_date !== l.start_date && <> – {formatDate(l.end_date)}</>}
                    <span className="block text-xs text-slate-500">{l.days} day(s) · applied {formatDateTime(l.created_at)}</span>
                  </td>
                  <td className="td max-w-xs break-words">{l.reason}</td>
                  <td className="td"><LeaveStatusBadge status={l.status} /></td>
                  <td className="td text-xs text-slate-600">
                    {l.reviewed_by_name ? (
                      <>
                        {l.reviewed_by_name} · {formatDateTime(l.reviewed_at)}
                        {l.review_note && <span className="block text-slate-500">“{l.review_note}”</span>}
                      </>
                    ) : (
                      "—"
                    )}
                  </td>
                  <td className="td text-right">
                    {l.status === "PENDING" && (
                      <button className="btn-ghost px-2.5 py-1" onClick={() => setCancelId(l.id)}>Cancel</button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      <ConfirmDialog
        open={cancelId !== null}
        title="Cancel leave request?"
        message="Your teacher will no longer see this request. You can apply again later."
        confirmLabel="Cancel request"
        onConfirm={cancel}
        onCancel={() => setCancelId(null)}
      />
    </div>
  );
}
