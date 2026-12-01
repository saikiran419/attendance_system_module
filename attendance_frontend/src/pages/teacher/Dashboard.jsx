import { Link } from "react-router-dom";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { useCallback, useEffect, useState } from "react";
import { teacherApi } from "../../api/endpoints";
import { errorMessage } from "../../api/client";
import { EmptyState, ErrorState, Spinner, StatCard } from "../../components/ui";
import { useAttendanceSocket } from "../../hooks/useAttendanceSocket";
import { useAuth } from "../../context/AuthContext";
import { formatDate } from "../../utils/format";

export default function TeacherDashboard() {
  const { profile } = useAuth();
  const [data, setData] = useState(null);
  const [error, setError] = useState("");

  const load = useCallback(() => {
    setError("");
    teacherApi
      .dashboard()
      .then(setData)
      .catch((e) => setError(errorMessage(e, "Could not load the dashboard.")));
  }, []);

  useEffect(load, [load]);

  // Refresh the counters whenever any attendance changes in the teacher's classes.
  useAttendanceSocket((msg) => {
    if (msg.event === "attendance.updated") load();
  });

  if (error) return <ErrorState message={error} onRetry={load} />;
  if (!data) return <Spinner label="Loading dashboard..." />;

  const chart = data.classes.map((c) => ({
    name: `${c.class_name}-${c.section}`,
    students: c.student_count,
    marked: c.marked_today,
  }));

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold">Welcome, {profile?.full_name}</h1>
        <p className="text-sm text-slate-500">
          Today is {formatDate(data.date)} · Attendance {data.today_status === "Submitted" ? "submitted" : "pending"}
        </p>
      </div>

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <StatCard label="Total students" value={data.total_students} />
        <StatCard label="Present today" value={data.present_today} tone="green" />
        <StatCard label="Absent today" value={data.absent_today} tone="red" />
        <StatCard
          label="Attendance percentage"
          value={`${data.attendance_percentage}%`}
          tone="brand"
          hint={`${data.not_marked_today} not marked today`}
        />
      </div>

      <div className="grid gap-6 xl:grid-cols-3">
        <div className="card xl:col-span-2">
          <h2 className="mb-4 font-semibold">Marking progress by class</h2>
          {chart.length ? (
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={chart}>
                  <CartesianGrid strokeDasharray="3 3" vertical={false} />
                  <XAxis dataKey="name" fontSize={12} />
                  <YAxis allowDecimals={false} fontSize={12} />
                  <Tooltip />
                  <Bar dataKey="students" name="Students" fill="#94a3b8" radius={[4, 4, 0, 0]} />
                  <Bar dataKey="marked" name="Marked today" fill="#2753d6" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          ) : (
            <EmptyState title="No classes assigned" hint="Ask an administrator to assign you a class." />
          )}
        </div>

        <div className="card">
          <h2 className="mb-4 font-semibold">Quick actions</h2>
          <div className="space-y-2">
            <Link to="/teacher/mark" className="btn-primary w-full">Mark attendance</Link>
            <Link to="/teacher/live" className="btn-ghost w-full">Open live attendance</Link>
            <Link to="/teacher/students" className="btn-ghost w-full">View students</Link>
          </div>
          <h3 className="mb-2 mt-6 text-sm font-semibold text-slate-600">Your classes</h3>
          <ul className="space-y-2 text-sm">
            {data.classes.map((c) => (
              <li key={c.id} className="flex items-center justify-between">
                <span>
                  {c.class_name}-{c.section} ({c.student_count})
                </span>
                <span className={c.submitted_today ? "text-emerald-700" : "text-amber-700"}>
                  {c.submitted_today ? "Submitted" : "Pending"}
                </span>
              </li>
            ))}
          </ul>
        </div>
      </div>
    </div>
  );
}
