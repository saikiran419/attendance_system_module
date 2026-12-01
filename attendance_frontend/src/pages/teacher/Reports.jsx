import { useEffect, useState } from "react";
import { Download } from "lucide-react";
import { teacherApi } from "../../api/endpoints";
import { errorMessage } from "../../api/client";
import { EmptyState, Spinner, StatCard, useToast } from "../../components/ui";
import { todayISO } from "../../utils/format";

const REPORTS = [
  { value: "daily", label: "Daily attendance" },
  { value: "monthly", label: "Monthly attendance" },
  { value: "student", label: "Student-wise" },
  { value: "class", label: "Class-wise" },
];

export default function Reports() {
  const toast = useToast();
  const [classes, setClasses] = useState([]);
  const [filters, setFilters] = useState({ type: "daily", class_id: "", date_from: "", date_to: "" });
  const [summary, setSummary] = useState(null);
  const [downloading, setDownloading] = useState("");

  useEffect(() => {
    teacherApi.classes().then(setClasses).catch(() => {});
  }, []);

  useEffect(() => {
    setSummary(null);
    const params = {};
    if (filters.class_id) params.class_id = filters.class_id;
    if (filters.date_from) params.date_from = filters.date_from;
    if (filters.date_to) params.date_to = filters.date_to;
    teacherApi
      .summary(params)
      .then(setSummary)
      .catch(() => setSummary([]));
  }, [filters.class_id, filters.date_from, filters.date_to]);

  const download = async (format) => {
    setDownloading(format);
    try {
      const params = { ...filters, format };
      Object.keys(params).forEach((k) => params[k] === "" && delete params[k]);
      const res = await teacherApi.exportReport(params);
      const url = URL.createObjectURL(res.data);
      const a = document.createElement("a");
      a.href = url;
      a.download = `attendance_${filters.type}.${format}`;
      a.click();
      URL.revokeObjectURL(url);
    } catch (e) {
      toast(errorMessage(e, "Export failed."), "error");
    } finally {
      setDownloading("");
    }
  };

  const totals = (summary || []).reduce(
    (acc, row) => ({ present: acc.present + row.present, absent: acc.absent + row.absent }),
    { present: 0, absent: 0 }
  );
  const marked = totals.present + totals.absent;

  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-2xl font-semibold">Reports</h1>
        <p className="text-sm text-slate-500">Present and absent totals, with CSV or Excel export.</p>
      </div>

      <div className="card grid gap-3 md:grid-cols-5">
        <select className="input" value={filters.type} onChange={(e) => setFilters({ ...filters, type: e.target.value })}>
          {REPORTS.map((r) => (
            <option key={r.value} value={r.value}>{r.label}</option>
          ))}
        </select>
        <select className="input" value={filters.class_id} onChange={(e) => setFilters({ ...filters, class_id: e.target.value })}>
          <option value="">All classes</option>
          {classes.map((c) => (
            <option key={c.id} value={c.id}>{c.class_name}-{c.section}</option>
          ))}
        </select>
        <input type="date" className="input" max={todayISO()} value={filters.date_from} onChange={(e) => setFilters({ ...filters, date_from: e.target.value })} aria-label="From date" />
        <input type="date" className="input" max={todayISO()} value={filters.date_to} onChange={(e) => setFilters({ ...filters, date_to: e.target.value })} aria-label="To date" />
        <div className="flex gap-2">
          <button className="btn-ghost flex-1" disabled={!!downloading} onClick={() => download("csv")}>
            <Download size={16} /> {downloading === "csv" ? "..." : "CSV"}
          </button>
          <button className="btn-primary flex-1" disabled={!!downloading} onClick={() => download("xlsx")}>
            <Download size={16} /> {downloading === "xlsx" ? "..." : "Excel"}
          </button>
        </div>
      </div>

      {!summary ? (
        <Spinner />
      ) : summary.length === 0 ? (
        <EmptyState title="No data for this selection" />
      ) : (
        <>
          <div className="grid gap-4 sm:grid-cols-3">
            <StatCard label="Present" value={totals.present} tone="green" />
            <StatCard label="Absent" value={totals.absent} tone="red" />
            <StatCard label="Attendance percentage" value={`${marked ? ((totals.present / marked) * 100).toFixed(2) : "0.00"}%`} />
          </div>
          <div className="card overflow-hidden p-0">
            <table className="min-w-full divide-y divide-slate-200">
              <thead className="bg-slate-50">
                <tr>
                  {["Class", "Section", "Present", "Absent", "Marked", "Attendance %"].map((h) => (
                    <th key={h} className="th">{h}</th>
                  ))}
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {summary.map((row) => (
                  <tr key={row.class_id}>
                    <td className="td">{row.class_name}</td>
                    <td className="td">{row.section}</td>
                    <td className="td">{row.present}</td>
                    <td className="td">{row.absent}</td>
                    <td className="td">{row.marked}</td>
                    <td className="td">{row.attendance_percentage}%</td>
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
