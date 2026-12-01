import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { ArrowLeft } from "lucide-react";
import { teacherApi } from "../../api/endpoints";
import { errorMessage } from "../../api/client";
import { ErrorState, Spinner, StatCard } from "../../components/ui";

export default function StudentDetails() {
  const { id } = useParams();
  const [student, setStudent] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    setError("");
    setStudent(null);
    teacherApi
      .student(id)
      .then(setStudent)
      .catch((e) => setError(errorMessage(e, "Student not found.")));
  }, [id]);

  if (error) return <ErrorState message={error} />;
  if (!student) return <Spinner />;
  const s = student.attendance_summary;

  return (
    <div className="space-y-6">
      <Link to="/teacher/students" className="inline-flex items-center gap-1 text-sm text-brand-600 hover:underline">
        <ArrowLeft size={16} /> Back to students
      </Link>
      <div className="card">
        <h1 className="text-2xl font-semibold">{student.full_name}</h1>
        <dl className="mt-4 grid gap-4 text-sm sm:grid-cols-3">
          <div><dt className="text-slate-500">Student ID</dt><dd className="font-mono">{student.student_id}</dd></div>
          <div><dt className="text-slate-500">Class</dt><dd>{student.class_name}-{student.section}</dd></div>
          <div><dt className="text-slate-500">Roll number</dt><dd>{student.roll_number ?? "—"}</dd></div>
          <div><dt className="text-slate-500">Email</dt><dd>{student.email || "—"}</dd></div>
          <div><dt className="text-slate-500">Mobile</dt><dd>{student.mobile_number || "—"}</dd></div>
        </dl>
      </div>
      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <StatCard label="Total working days" value={s.total_working_days ?? 0} />
        <StatCard label="Present days" value={s.total_present_days ?? 0} tone="green" />
        <StatCard label="Absent days" value={s.total_absent_days ?? 0} tone="red" />
        <StatCard label="Attendance" value={`${s.attendance_percentage ?? 0}%`} />
      </div>
    </div>
  );
}
