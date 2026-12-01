import { useCallback, useEffect, useState } from "react";
import { teacherApi } from "../../api/endpoints";
import { errorMessage } from "../../api/client";
import { ConfirmDialog, EmptyState, ErrorState, Pagination, Spinner, StatusBadge, useToast } from "../../components/ui";
import { formatDate, todayISO } from "../../utils/format";

export default function AttendanceHistory() {
  const toast = useToast();
  const [classes, setClasses] = useState([]);
  const [filters, setFilters] = useState({ class_id: "", status: "", date_from: "", date_to: "" });
  const [page, setPage] = useState(1);
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");
  const [editing, setEditing] = useState(null); // record being corrected
  const [draft, setDraft] = useState({ status: "", reason: "" });
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    teacherApi.classes().then(setClasses).catch(() => {});
  }, []);

  const load = useCallback(() => {
    setError("");
    const params = { ...filters, page };
    Object.keys(params).forEach((k) => params[k] === "" && delete params[k]);
    teacherApi
      .attendance(params)
      .then(setResult)
      .catch((e) => setError(errorMessage(e, "Could not load history.")));
  }, [filters, page]);

  useEffect(load, [load]);

  const update = (patch) => {
    setPage(1);
    setFilters((f) => ({ ...f, ...patch }));
  };

  const openEditor = (record) => {
    const next = record.status === "PRESENT" ? "ABSENT" : "PRESENT";
    setEditing(record);
    setDraft({ status: next, reason: "" });
  };

  const saveCorrection = async () => {
    setSaving(true);
    try {
      await teacherApi.correctAttendance(editing.id, { status: draft.status, reason: draft.reason });
      toast("Attendance corrected. The change has been audited.");
      setEditing(null);
      load();
    } catch (e) {
      toast(errorMessage(e, "Correction failed."), "error");
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-2xl font-semibold">Attendance history</h1>
        <p className="text-sm text-slate-500">Corrections require a reason and are recorded in the audit trail.</p>
      </div>

      <div className="card grid gap-3 md:grid-cols-4">
        <select className="input" value={filters.class_id} onChange={(e) => update({ class_id: e.target.value })}>
          <option value="">All classes</option>
          {classes.map((c) => (
            <option key={c.id} value={c.id}>{c.class_name}-{c.section}</option>
          ))}
        </select>
        <select className="input" value={filters.status} onChange={(e) => update({ status: e.target.value })}>
          <option value="">Any status</option>
          <option value="PRESENT">Present</option>
          <option value="ABSENT">Absent</option>
        </select>
        <input type="date" className="input" max={todayISO()} value={filters.date_from} onChange={(e) => update({ date_from: e.target.value })} aria-label="From date" />
        <input type="date" className="input" max={todayISO()} value={filters.date_to} onChange={(e) => update({ date_to: e.target.value })} aria-label="To date" />
      </div>

      <div className="card overflow-hidden p-0">
        {error ? (
          <ErrorState message={error} onRetry={load} />
        ) : !result ? (
          <Spinner />
        ) : result.results.length === 0 ? (
          <EmptyState title="No attendance records" hint="Records appear here after attendance is marked." />
        ) : (
          <>
            <div className="overflow-x-auto">
              <table className="min-w-full divide-y divide-slate-200">
                <thead className="bg-slate-50">
                  <tr>
                    {["Date", "Student", "Class", "Status", "Marked by", "Remarks", ""].map((h) => (
                      <th key={h} className="th">{h}</th>
                    ))}
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {result.results.map((r) => (
                    <tr key={r.id}>
                      <td className="td">{formatDate(r.attendance_date)}</td>
                      <td className="td">{r.student_name} <span className="font-mono text-xs text-slate-500">{r.student_id}</span></td>
                      <td className="td">{r.class_name}-{r.section}</td>
                      <td className="td"><StatusBadge status={r.status} /></td>
                      <td className="td">{r.teacher_name}</td>
                      <td className="td">{r.remarks || "—"}</td>
                      <td className="td">
                        <button className="btn-ghost px-2.5 py-1" onClick={() => openEditor(r)}>Correct</button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <Pagination page={page} count={result.count} onChange={setPage} />
          </>
        )}
      </div>

      {editing && (
        <div className="fixed inset-0 z-40 flex items-center justify-center bg-slate-900/40 p-4" role="dialog" aria-modal="true">
          <div className="card w-full max-w-md space-y-4">
            <h3 className="text-lg font-semibold">Correct attendance</h3>
            <p className="text-sm text-slate-600">
              {editing.student_name} on {formatDate(editing.attendance_date)}: currently{" "}
              <b>{editing.status.toLowerCase()}</b>.
            </p>
            <div>
              <label className="label" htmlFor="new-status">New status</label>
              <select id="new-status" className="input" value={draft.status} onChange={(e) => setDraft({ ...draft, status: e.target.value })}>
                <option value="PRESENT">Present</option>
                <option value="ABSENT">Absent</option>
              </select>
            </div>
            <div>
              <label className="label" htmlFor="reason">Reason (required)</label>
              <textarea id="reason" rows={3} className="input" value={draft.reason} onChange={(e) => setDraft({ ...draft, reason: e.target.value })} />
            </div>
            <div className="flex justify-end gap-2">
              <button className="btn-ghost" onClick={() => setEditing(null)}>Cancel</button>
              <button
                className="btn-primary"
                disabled={saving || draft.status === editing.status || draft.reason.trim().length < 5}
                onClick={saveCorrection}
              >
                {saving ? "Saving..." : "Save correction"}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
