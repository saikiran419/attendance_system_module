import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { authApi } from "../../api/endpoints";
import { errorMessage } from "../../api/client";
import { useAuth } from "../../context/AuthContext";
import { useToast } from "../../components/ui";

export default function ChangePassword() {
  const { mustChangePassword, storeTokens, isTeacher } = useAuth();
  const navigate = useNavigate();
  const toast = useToast();
  const [form, setForm] = useState({ old_password: "", new_password: "", confirm_password: "" });
  const [errors, setErrors] = useState({});
  const [saving, setSaving] = useState(false);

  const validate = () => {
    const next = {};
    if (!form.old_password) next.old_password = "Enter your current password.";
    if (form.new_password.length < 8) next.new_password = "Use at least 8 characters.";
    if (form.new_password !== form.confirm_password) next.confirm_password = "Passwords do not match.";
    setErrors(next);
    return Object.keys(next).length === 0;
  };

  const onSubmit = async (e) => {
    e.preventDefault();
    if (!validate()) return;
    setSaving(true);
    try {
      const data = await authApi.changePassword(form);
      storeTokens(data);
      toast("Password updated.");
      navigate(isTeacher ? "/teacher" : "/student", { replace: true });
    } catch (err) {
      toast(errorMessage(err, "Could not change password."), "error");
    } finally {
      setSaving(false);
    }
  };

  const field = (name, label) => (
    <div>
      <label className="label" htmlFor={name}>
        {label}
      </label>
      <input
        id={name}
        type="password"
        className="input"
        autoComplete={name === "old_password" ? "current-password" : "new-password"}
        value={form[name]}
        onChange={(e) => setForm({ ...form, [name]: e.target.value })}
      />
      {errors[name] && <p className="mt-1 text-xs text-rose-600">{errors[name]}</p>}
    </div>
  );

  return (
    <div className="flex min-h-screen items-center justify-center p-4">
      <form onSubmit={onSubmit} noValidate className="card w-full max-w-md space-y-5">
        <div>
          <h1 className="text-2xl font-semibold">Change password</h1>
          {mustChangePassword && (
            <p className="mt-2 rounded-lg bg-amber-50 p-3 text-sm text-amber-800">
              You are using the default password. Set a new one before continuing.
            </p>
          )}
        </div>
        {field("old_password", "Current password")}
        {field("new_password", "New password")}
        {field("confirm_password", "Confirm new password")}
        <button className="btn-primary w-full" disabled={saving}>
          {saving ? "Saving..." : "Update password"}
        </button>
      </form>
    </div>
  );
}
