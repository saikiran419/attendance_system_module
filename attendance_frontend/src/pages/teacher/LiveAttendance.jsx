import { useEffect, useMemo, useState } from "react";
import { teacherApi } from "../../api/endpoints";
import { errorMessage } from "../../api/client";
import { EmptyState, ErrorState, Spinner, StatCard, StatusBadge } from "../../components/ui";
import { useAttendanceSocket } from "../../hooks/useAttendanceSocket";
import { todayISO } from "../../utils/format";

export default function LiveAttendance() {
  const [classes, setClasses] = useState([]);
  const [classId, setClassId] = useState("");
  const [date, setDate] = useState(todayISO());
  const [rows, setRows] = useState(null);
  const [error, setError] = useState("");
  const [lastEvent, setLastEvent] = useState(null);

  useEffect(() => {
    teacherApi
      .classes()
      .then((c) => {
        setClasses(c);
        if (c.length) setClassId(String(c[0].id));
      })
      .catch((e) => setError(errorMessage(e)));
  }, []);

  useEffect(() => {
    if (!classId) return;
    setRows(null);
    setError("");
    teacherApi
      .live({ class_id: classId, date })
      .then((res) => setRows(res.students))
      .catch((e) => setError(errorMessage(e, "Could not load live attendance.")));
  }, [classId, date]);

  // Apply each change in place, without refetching the whole list.
  useAttendanceSocket((msg) => {
    if (msg.event !== "attendance.updated") return;
    if (String(msg.class_id) !== classId || msg.date !== date) return;
    setRows((current) =>
      current?.map((r) => (r.student_id === msg.student_id ? { ...r, status: msg.status } : r))
    );
    setLastEvent(new Date());
  });

  const totals = useMemo(() => {
    const t = { PRESENT: 0, ABSENT: 0, NOT_MARKED: 0 };
    (rows || []).forEach((r) => (t[r.status] = (t[r.status] || 0) + 1));
    return t;
  }, [rows]);

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold">Live attendance</h1>
          <p className="text-sm text-slate-500">
            Updates appear here as soon as any attendance changes.
            {lastEvent && <span className="ml-2 text-emerald-700">Last change {lastEvent.toLocaleTimeString()}</span>}
          </p>
        </div>
        <div className="flex gap-3">
          <select className="input w-44" value={classId} onChange={(e) => setClassId(e.target.value)}>
            {classes.map((c) => (
              <option key={c.id} value={c.id}>
                {c.class_name}-{c.section}
              </option>
            ))}
          </select>
          <input type="date" className="input w-44" max={todayISO()} value={date} onChange={(e) => setDate(e.target.value)} />
        </div>
      </div>

      {error ? (
        <ErrorState message={error} />
      ) : !rows ? (
        <Spinner />
      ) : rows.length === 0 ? (
        <EmptyState title="No students in this class" />
      ) : (
        <>
          <div className="grid gap-4 sm:grid-cols-3">
            <StatCard label="Present" value={totals.PRESENT} tone="green" />
            <StatCard label="Absent" value={totals.ABSENT} tone="red" />
            <StatCard label="Not marked" value={totals.NOT_MARKED} tone="amber" />
          </div>
          <div className="card overflow-hidden p-0">
            <table className="min-w-full divide-y divide-slate-200">
              <thead className="bg-slate-50">
                <tr>
                  <th className="th">Student ID</th>
                  <th className="th">Name</th>
                  <th className="th">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {rows.map((r) => (
                  <tr key={r.student_id}>
                    <td className="td font-mono">{r.student_code}</td>
                    <td className="td">{r.full_name}</td>
                    <td className="td"><StatusBadge status={r.status} /></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}
    </div>
  );
}
