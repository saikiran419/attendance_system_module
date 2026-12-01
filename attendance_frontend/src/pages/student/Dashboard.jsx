import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Bell, CalendarCheck, Radio } from "lucide-react";
import { studentApi } from "../../api/endpoints";
import { errorMessage } from "../../api/client";
import { ErrorState, Spinner, StatCard, StatusBadge } from "../../components/ui";
import { formatDate } from "../../utils/format";
import LeaveCalendar from "./LeaveCalendar";

export default function StudentDashboard() {
  const [data, setData] = useState(null);
  const [error, setError] = useState("");

  const load = () => {
    setError("");
    studentApi
      .dashboard()
      .then(setData)
      .catch((e) => setError(errorMessage(e, "Could not load your dashboard.")));
  };

  useEffect(load, []);

  if (error) return <ErrorState message={error} onRetry={load} />;
  if (!data) return <Spinner label="Loading your dashboard..." />;

  const { profile, summary, today, unread_notifications: unread } = data;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold">Hello, {profile.full_name}</h1>
        <p className="text-sm text-slate-500">
          {profile.student_id} · Class {profile.class_name}-{profile.section} · Today ({formatDate(today.date)}):{" "}
          <StatusBadge status={today.status} />
        </p>
      </div>

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <StatCard label="Total working days" value={summary.total_working_days ?? 0} hint="Only days attendance was marked" />
        <StatCard label="Total present days" value={summary.total_present_days ?? 0} tone="green" />
        <StatCard label="Total absent days" value={summary.total_absent_days ?? 0} tone="red" />
        <StatCard label="Attendance percentage" value={`${summary.attendance_percentage ?? 0}%`} />
      </div>

      <div className="grid gap-6 lg:grid-cols-3">
        <div className="card lg:col-span-2">
          <h2 className="font-semibold">Profile</h2>
          <dl className="mt-4 grid gap-4 text-sm sm:grid-cols-2">
            <div><dt className="text-slate-500">Email</dt><dd>{profile.email || "—"}</dd></div>
            <div><dt className="text-slate-500">Mobile</dt><dd>{profile.mobile_number || "—"}</dd></div>
            <div><dt className="text-slate-500">Roll number</dt><dd>{profile.roll_number ?? "—"}</dd></div>
            <div><dt className="text-slate-500">Section</dt><dd>{profile.section}</dd></div>
          </dl>
        </div>
        <div className="card space-y-2">
          <h2 className="mb-2 font-semibold">Shortcuts</h2>
          <Link to="/student/attendance" className="btn-primary w-full"><CalendarCheck size={16} /> View my attendance</Link>
          <Link to="/student/live" className="btn-ghost w-full"><Radio size={16} /> Live attendance</Link>
          <Link to="/student/notifications" className="btn-ghost w-full">
            <Bell size={16} /> Notifications {unread > 0 && <span className="rounded-full bg-rose-600 px-2 text-xs text-white">{unread}</span>}
          </Link>
        </div>
      </div>

      <LeaveCalendar />
    </div>
  );
}
