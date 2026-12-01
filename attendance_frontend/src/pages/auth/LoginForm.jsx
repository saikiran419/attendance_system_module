import { useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { errorMessage } from "../../api/client";
import { useAuth } from "../../context/AuthContext";
import { useToast } from "../../components/ui";

/** Shared form for both portals; `role` is sent so the server enforces the portal. */
export default function LoginForm({ role }) {
  const isTeacher = role === "TEACHER";
  const { login } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const toast = useToast();
  const [form, setForm] = useState({ username: "", password: "" });
  const [errors, setErrors] = useState({});
  const [submitting, setSubmitting] = useState(false);

  const validate = () => {
    const next = {};
    if (!form.username.trim()) next.username = isTeacher ? "Enter your Teacher ID." : "Enter your Student ID.";
    if (!form.password) next.password = "Enter your password.";
    setErrors(next);
    return Object.keys(next).length === 0;
  };

  const onSubmit = async (e) => {
    e.preventDefault();
    if (!validate()) return;
    setSubmitting(true);
    try {
      const session = await login(form.username.trim(), form.password, role);
      if (session.user.must_change_password) {
        toast("Please set a new password to continue.", "info");
        navigate("/change-password", { replace: true });
        return;
      }
      const from = location.state?.from;
      navigate(from || (isTeacher ? "/teacher" : "/student"), { replace: true });
    } catch (err) {
      toast(errorMessage(err, "Sign-in failed."), "error");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="flex min-h-screen items-center justify-center p-4">
      <form onSubmit={onSubmit} noValidate className="card w-full max-w-md space-y-5">
        <div>
          <h1 className="text-2xl font-semibold">{isTeacher ? "Teacher sign in" : "Student sign in"}</h1>
          <p className="mt-1 text-sm text-slate-500">
            {isTeacher ? "Use your Teacher ID and password." : "Your Student ID is your username."}
          </p>
        </div>

        <div>
          <label className="label" htmlFor="username">
            {isTeacher ? "Teacher ID" : "Student ID"}
          </label>
          <input
            id="username"
            className="input"
            autoComplete="username"
            value={form.username}
            onChange={(e) => setForm({ ...form, username: e.target.value })}
            aria-invalid={Boolean(errors.username)}
          />
          {errors.username && <p className="mt-1 text-xs text-rose-600">{errors.username}</p>}
        </div>

        <div>
          <label className="label" htmlFor="password">
            Password
          </label>
          <input
            id="password"
            type="password"
            className="input"
            autoComplete="current-password"
            value={form.password}
            onChange={(e) => setForm({ ...form, password: e.target.value })}
            aria-invalid={Boolean(errors.password)}
          />
          {errors.password && <p className="mt-1 text-xs text-rose-600">{errors.password}</p>}
        </div>

        <button className="btn-primary w-full" disabled={submitting}>
          {submitting ? "Signing in..." : "Sign in"}
        </button>

        <p className="text-center text-sm">
          <Link to="/login" className="text-brand-600 hover:underline">
            Back to portal selection
          </Link>
        </p>
      </form>
    </div>
  );
}
