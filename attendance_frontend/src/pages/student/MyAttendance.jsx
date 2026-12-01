import { useEffect, useMemo, useState } from "react";
import { studentApi } from "../../api/endpoints";
import { errorMessage } from "../../api/client";
import { EmptyState, ErrorState, Pagination, Spinner, StatusBadge } from "../../components/ui";
import { formatDate } from "../../utils/format";

const TABS = ["history", "monthly"];

export default function MyAttendance() {
  const [tab, setTab] = useState("history");
  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-semibold">My attendance</h1>
          <p className="text-sm text-slate-500">Green = present · Red = absent · Yellow = not marked</p>
        </div>
        <div className="inline-flex rounded-lg border border-slate-300 bg-white p-1">
          {TABS.map((t) => (
            <button
              key={t}
              onClick={() => setTab(t)}
              className={`rounded-md px-4 py-1.5 text-sm font-medium ${tab === t ? "bg-brand-600 text-white" : "text-slate-600"}`}
            >
              {t === "history" ? "View my attendance" : "Monthly attendance"}
            </button>
          ))}
        </div>
      </div>
      {tab === "history" ? <History /> : <Monthly />}
    </div>
  );
}

function History() {
  const [filters, setFilters] = useState({ date_from: "", date_to: "", status: "" });
  const [page, setPage] = useState(1);
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    setError("");
    const params = { ...filters, page };
    Object.keys(params).forEach((k) => params[k] === "" && delete params[k]);
    studentApi
      .attendance(params)
      .then(setResult)
      .catch((e) => setError(errorMessage(e, "Could not load your attendance.")));
  }, [filters, page]);

  const update = (patch) => {
    setPage(1);
    setFilters((f) => ({ ...f, ...patch }));
  };

  return (
    <div className="space-y-4">
      <div className="card grid gap-3 md:grid-cols-3">
        <input type="date" className="input" aria-label="From" value={filters.date_from} onChange={(e) => update({ date_from: e.target.value })} />
        <input type="date" className="input" aria-label="To" value={filters.date_to} onChange={(e) => update({ date_to: e.target.value })} />
        <select className="input" value={filters.status} onChange={(e) => update({ status: e.target.value })}>
          <option value="">Any status</option>
          <option value="PRESENT">Present</option>
          <option value="ABSENT">Absent</option>
        </select>
      </div>
      <div className="card overflow-hidden p-0">
        {error ? (
          <ErrorState message={error} />
        ) : !result ? (
          <Spinner />
        ) : result.results.length === 0 ? (
          <EmptyState title="No records found" hint="Attendance you have been marked for will appear here." />
        ) : (
          <>
            <div className="overflow-x-auto">
              <table className="min-w-full divide-y divide-slate-200">
                <thead className="bg-slate-50">
                  <tr>
                    {["Date", "Day", "Status", "Teacher", "Remarks"].map((h) => (
                      <th key={h} className="th">{h}</th>
                    ))}
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {result.results.map((r) => (
                    <tr key={r.id}>
                      <td className="td">{formatDate(r.attendance_date)}</td>
                      <td className="td">{r.day}</td>
                      <td className="td"><StatusBadge status={r.status} /></td>
                      <td className="td">{r.teacher_name}</td>
                      <td className="td">{r.remarks || "—"}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <Pagination page={page} count={result.count} onChange={setPage} />
          </>
        )}
      </div>
    </div>
  );
}

function Monthly() {
  const now = new Date();
  const [year, setYear] = useState(now.getFullYear());
  const [month, setMonth] = useState(now.getMonth() + 1);
  const [data, setData] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    setData(null);
    setError("");
    studentApi
      .monthly({ year, month })
      .then(setData)
      .catch((e) => setError(errorMessage(e, "Could not load this month.")));
  }, [year, month]);

  // Build a calendar grid. Future days are blank; past/today days without a record are "not marked".
  const cells = useMemo(() => {
    const first = new Date(year, month - 1, 1);
    const daysInMonth = new Date(year, month, 0).getDate();
    const byDate = new Map((data?.records || []).map((r) => [r.attendance_date, r]));
    const todayStr = new Date().toISOString().slice(0, 10);
    const list = Array.from({ length: first.getDay() }, () => null);
    for (let d = 1; d <= daysInMonth; d++) {
      const iso = `${year}-${String(month).padStart(2, "0")}-${String(d).padStart(2, "0")}`;
      const record = byDate.get(iso);
      const isFuture = iso > todayStr;
      list.push({ day: d, iso, status: record ? record.status : isFuture ? null : "NOT_MARKED", remarks: record?.remarks });
    }
    return list;
  }, [year, month, data]);

  const colour = { PRESENT: "bg-emerald-500 text-white", ABSENT: "bg-rose-500 text-white", NOT_MARKED: "bg-amber-300 text-slate-900" };
  const monthName = new Date(year, month - 1, 1).toLocaleString(undefined, { month: "long", year: "numeric" });

  return (
    <div className="space-y-4">
      <div className="card flex flex-wrap items-center gap-3">
        <select className="input w-40" value={month} onChange={(e) => setMonth(Number(e.target.value))} aria-label="Month">
          {Array.from({ length: 12 }, (_, i) => (
            <option key={i} value={i + 1}>{new Date(2000, i, 1).toLocaleString(undefined, { month: "long" })}</option>
          ))}
        </select>
        <input type="number" className="input w-28" value={year} onChange={(e) => setYear(Number(e.target.value))} aria-label="Year" />
        {data && (
          <p className="ml-auto text-sm text-slate-600">
            {monthName}: <b className="text-emerald-700">{data.present} present</b> · <b className="text-rose-700">{data.absent} absent</b> ·{" "}
            {data.attendance_percentage}%
          </p>
        )}
      </div>

      {error ? (
        <ErrorState message={error} />
      ) : !data ? (
        <Spinner />
      ) : (
        <div className="card">
          <div className="grid grid-cols-7 gap-2 text-center text-xs font-semibold uppercase text-slate-500">
            {["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"].map((d) => (
              <div key={d}>{d}</div>
            ))}
          </div>
          <div className="mt-2 grid grid-cols-7 gap-2">
            {cells.map((c, i) =>
              c ? (
                <div
                  key={c.iso}
                  title={c.remarks || undefined}
                  className={`flex aspect-square flex-col items-center justify-center rounded-lg text-sm ${c.status ? colour[c.status] : "bg-slate-50 text-slate-400"}`}
                >
                  <span className="font-semibold">{c.day}</span>
                  {c.status && <span className="text-[10px]">{c.status === "NOT_MARKED" ? "—" : c.status === "PRESENT" ? "P" : "A"}</span>}
                </div>
              ) : (
                <div key={`blank-${i}`} />
              )
            )}
          </div>
        </div>
      )}
    </div>
  );
}
