import { Link } from "react-router-dom";
import { GraduationCap, UserCog } from "lucide-react";

export default function LoginSelect() {
  return (
    <div className="flex min-h-screen items-center justify-center p-4">
      <div className="w-full max-w-3xl">
        <div className="mb-8 text-center">
          <h1 className="text-3xl font-semibold text-slate-900">Student Attendance</h1>
          <p className="mt-2 text-slate-500">Choose your portal to sign in.</p>
        </div>
        <div className="grid gap-5 md:grid-cols-2">
          <Link to="/login/teacher" className="card transition hover:border-brand-500 hover:shadow-md">
            <UserCog className="text-brand-600" size={32} />
            <h2 className="mt-4 text-xl font-semibold">Teacher Login</h2>
            <p className="mt-1 text-sm text-slate-500">Mark attendance, monitor live status and send absence alerts.</p>
          </Link>
          <Link to="/login/student" className="card transition hover:border-brand-500 hover:shadow-md">
            <GraduationCap className="text-brand-600" size={32} />
            <h2 className="mt-4 text-xl font-semibold">Student Login</h2>
            <p className="mt-1 text-sm text-slate-500">Sign in with your Student ID to view your attendance and notifications.</p>
          </Link>
        </div>
      </div>
    </div>
  );
}
