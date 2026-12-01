import { useEffect, useState } from "react";
import { studentApi } from "../../api/endpoints";
import { errorMessage } from "../../api/client";
import { ErrorState, Spinner, StatusBadge } from "../../components/ui";
import { useAttendanceSocket } from "../../hooks/useAttendanceSocket";
import { useAuth } from "../../context/AuthContext";
import { formatDate, todayISO } from "../../utils/format";

export default function StudentLiveAttendance() {
  const { profile } = useAuth();
  const [today, setToday] = useState(null);
  const [error, setError] = useState("");
  const [flash, setFlash] = useState(false);

  useEffect(() => {
    studentApi
      .today()
      .then(setToday)
      .catch((e) => setError(errorMessage(e, "Could not load today's status.")));
  }, []);

  // Pushed by the server the moment a teacher marks or corrects this student.
  useAttendanceSocket((msg) => {
    if (msg.event !== "attendance.updated" || msg.student_id !== profile?.id) return;
    if (msg.date !== todayISO()) return;
    setToday((t) => ({ ...(t || {}), date: msg.date, status: msg.status }));
    setFlash(true);
    setTimeout(() => setFlash(false), 2500);
  });

  if (error) return <ErrorState message={error} />;
  if (!today) return <Spinner />;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold">Live attendance</h1>
        <p className="text-sm text-slate-500">Updates automatically when your teacher marks attendance.</p>
      </div>
      <div className={`card max-w-xl transition ${flash ? "ring-2 ring-brand-500" : ""}`}>
        <p className="text-sm text-slate-500">{formatDate(today.date)}</p>
        <div className="mt-3 flex items-center gap-3">
          <StatusBadge status={today.status} />
          <span className="text-sm text-slate-600">
            {today.status === "NOT_MARKED"
              ? "Your attendance has not been marked yet."
              : `Marked ${today.status.toLowerCase()}`}
          </span>
        </div>
        {today.teacher_name && <p className="mt-3 text-sm text-slate-500">Marked by {today.teacher_name}</p>}
        {today.remarks && <p className="mt-1 text-sm text-slate-500">Remarks: {today.remarks}</p>}
      </div>
    </div>
  );
}
