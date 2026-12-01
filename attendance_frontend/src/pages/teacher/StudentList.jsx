import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Radio, Search } from "lucide-react";
import { teacherApi } from "../../api/endpoints";
import { errorMessage } from "../../api/client";
import { EmptyState, ErrorState, Pagination, Spinner, StatusBadge, useToast } from "../../components/ui";
import { todayISO } from "../../utils/format";

export default function StudentList() {
  const toast = useToast();
  const [classes, setClasses] = useState([]);
  const [filters, setFilters] = useState({ search: "", class_id: "", status: "", date: todayISO() });
  const [page, setPage] = useState(1);
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");
  const [busyId, setBusyId] = useState(null);

  useEffect(() => {
    teacherApi.classes().then(setClasses).catch(() => {});
  }, []);

  const load = useCallback(() => {
    setError("");
    const params = { ...filters, page };
    Object.keys(params).forEach((k) => params[k] === "" && delete params[k]);
    teacherApi
      .students(params)
      .then(setResult)
      .catch((e) => setError(errorMessage(e, "Could not load students.")));
  }, [filters, page]);

  useEffect(load, [load]);

  const quickMark = async (student, status) => {
    setBusyId(student.id);
    try {
      const res = await teacherApi.submitAttendance({
        school_class_id: student.class_id,
        attendance_date: filters.date,
        records: [{ student_id: student.id, status }],
      });
      if (res.skipped_already_marked.length) {
        toast(`${student.full_name} is already marked for this date. Use History to correct it.`, "info");
      } else {
        toast(`${student.full_name} marked ${status.toLowerCase()}.`);
        load();
      }
    } catch (e) {
      toast(errorMessage(e), "error");
    } finally {
      setBusyId(null);
    }
  };

  const update = (patch) => {
    setPage(1);
    setFilters((f) => ({ ...f, ...patch }));
  };

  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-2xl font-semibold">Students</h1>
        <p className="text-sm text-slate-500">Students in your assigned classes.</p>
      </div>

      <div className="card grid gap-3 md:grid-cols-5">
        <div className="relative md:col-span-2">
          <Search size={16} className="absolute left-3 top-2.5 text-slate-400" />
          <input
            className="input pl-9"
            placeholder="Search by Student ID or name"
            value={filters.search}
            onChange={(e) => update({ search: e.target.value })}
          />
        </div>
        <select className="input" value={filters.class_id} onChange={(e) => update({ class_id: e.target.value })}>
          <option value="">All classes</option>
          {classes.map((c) => (
            <option key={c.id} value={c.id}>
              {c.class_name}-{c.section}
            </option>
          ))}
        </select>
        <select className="input" value={filters.status} onChange={(e) => update({ status: e.target.value })}>
          <option value="">Any status</option>
          <option value="PRESENT">Present</option>
          <option value="ABSENT">Absent</option>
          <option value="NOT_MARKED">Not marked</option>
        </select>
        <input type="date" className="input" max={todayISO()} value={filters.date} onChange={(e) => update({ date: e.target.value })} />
      </div>

      <div className="card overflow-hidden p-0">
        {error ? (
          <ErrorState message={error} onRetry={load} />
        ) : !result ? (
          <Spinner />
        ) : result.results.length === 0 ? (
          <EmptyState title="No students match these filters" hint="Try clearing a filter." />
        ) : (
          <>
            <div className="overflow-x-auto">
              <table className="min-w-full divide-y divide-slate-200">
                <thead className="bg-slate-50">
                  <tr>
                    {["S.No", "Student ID", "Student name", "Class", "Section", "Mobile", "Status", "Actions"].map((h) => (
                      <th key={h} className="th">{h}</th>
                    ))}
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 bg-white">
                  {result.results.map((s, i) => (
                    <tr key={s.id} className="hover:bg-slate-50">
                      <td className="td">{(page - 1) * 20 + i + 1}</td>
                      <td className="td font-mono">{s.student_id}</td>
                      <td className="td">
                        <Link className="text-brand-600 hover:underline" to={`/teacher/students/${s.id}`}>
                          {s.full_name}
                        </Link>
                      </td>
                      <td className="td">{s.class_name}</td>
                      <td className="td">{s.section}</td>
                      <td className="td">{s.mobile_number || "—"}</td>
                      <td className="td"><StatusBadge status={s.attendance_status} /></td>
                      <td className="td">
                        <div className="flex flex-wrap gap-1.5">
                          <button className="btn-present px-2.5 py-1" disabled={busyId === s.id} onClick={() => quickMark(s, "PRESENT")}>
                            Present
                          </button>
                          <button className="btn-absent px-2.5 py-1" disabled={busyId === s.id} onClick={() => quickMark(s, "ABSENT")}>
                            Absent
                          </button>
                          <Link to="/teacher/live" className="btn-ghost px-2.5 py-1" title="Live status">
                            <Radio size={14} /> Live
                          </Link>
                        </div>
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
    </div>
  );
}
