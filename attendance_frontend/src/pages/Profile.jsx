import { Link } from "react-router-dom";
import { KeyRound } from "lucide-react";
import { useAuth } from "../context/AuthContext";

/** Shared profile page for teachers and students; shows only fields the API returns for that role. */
export default function Profile() {
  const { user, profile, isStudent } = useAuth();
  const rows = isStudent
    ? [
        ["Student ID", profile?.student_id],
        ["Full name", profile?.full_name],
        ["Class", profile ? `${profile.class_name}-${profile.section}` : null],
        ["Roll number", profile?.roll_number],
        ["Email", profile?.email],
        ["Mobile", profile?.mobile_number],
      ]
    : [
        ["Teacher ID", profile?.teacher_id],
        ["Full name", profile?.full_name],
        ["Email", profile?.email],
        ["Mobile", profile?.mobile_number],
      ];

  return (
    <div className="max-w-2xl space-y-6">
      <div>
        <h1 className="text-2xl font-semibold">My profile</h1>
        <p className="text-sm text-slate-500">Contact your administrator to change these details.</p>
      </div>
      <div className="card">
        <dl className="grid gap-4 sm:grid-cols-2">
          {rows.map(([label, value]) => (
            <div key={label}>
              <dt className="text-sm text-slate-500">{label}</dt>
              <dd className="font-medium">{value || "—"}</dd>
            </div>
          ))}
          <div>
            <dt className="text-sm text-slate-500">Login username</dt>
            <dd className="font-mono">{user?.username}</dd>
          </div>
        </dl>
      </div>
      <div className="card flex items-center justify-between gap-4">
        <div>
          <p className="font-medium">Password</p>
          <p className="text-sm text-slate-500">Change your password at any time.</p>
        </div>
        <Link to="/change-password" className="btn-ghost">
          <KeyRound size={16} /> Change password
        </Link>
      </div>
    </div>
  );
}
