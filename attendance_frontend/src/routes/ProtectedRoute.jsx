import { Navigate, Outlet, useLocation } from "react-router-dom";
import { useAuth } from "../context/AuthContext";

/**
 * Guards a route tree.
 * - Not logged in -> login selection.
 * - Logged in with a default password -> forced change-password page.
 * - Wrong role for the area (e.g. student opening /teacher) -> their own home.
 */
export default function ProtectedRoute({ role }) {
  const { isAuthenticated, mustChangePassword, user } = useAuth();
  const location = useLocation();

  if (!isAuthenticated) {
    return <Navigate to="/login" replace state={{ from: location.pathname }} />;
  }
  if (mustChangePassword && location.pathname !== "/change-password") {
    return <Navigate to="/change-password" replace />;
  }
  if (role && user?.role !== role) {
    return <Navigate to={user?.role === "TEACHER" ? "/teacher" : "/student"} replace />;
  }
  return <Outlet />;
}

export function RedirectIfAuthenticated() {
  const { isAuthenticated, user } = useAuth();
  if (!isAuthenticated) return <Outlet />;
  return <Navigate to={user?.role === "TEACHER" ? "/teacher" : "/student"} replace />;
}
