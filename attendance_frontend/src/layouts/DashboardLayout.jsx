import { useCallback, useState } from "react";
import { NavLink, Outlet, useNavigate } from "react-router-dom";
import {
  Bell,
  BarChart3,
  CalendarCheck,
  CalendarClock,
  ClipboardCheck,
  LayoutDashboard,
  LogOut,
  Menu,
  Radio,
  User,
  Users,
  X,
} from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { useAttendanceSocket } from "../hooks/useAttendanceSocket";
import { notificationApi, teacherApi } from "../api/endpoints";
import { useEffect } from "react";
import { useToast } from "../components/ui";
import { onNotificationsChanged } from "../utils/notificationEvents";

const TEACHER_NAV = [
  { to: "/teacher", label: "Dashboard", icon: LayoutDashboard, end: true },
  { to: "/teacher/students", label: "Students", icon: Users },
  { to: "/teacher/mark", label: "Mark attendance", icon: ClipboardCheck },
  { to: "/teacher/live", label: "Live attendance", icon: Radio },
  { to: "/teacher/history", label: "History", icon: CalendarCheck },
  { to: "/teacher/reports", label: "Reports", icon: BarChart3 },
  { to: "/teacher/leaves", label: "Leave requests", icon: CalendarClock, badge: "pending" },
  { to: "/teacher/notifications", label: "Notifications", icon: Bell, badge: "unread" },
  { to: "/teacher/profile", label: "Profile", icon: User },
];

const STUDENT_NAV = [
  { to: "/student", label: "Dashboard", icon: LayoutDashboard, end: true },
  { to: "/student/attendance", label: "My attendance", icon: CalendarCheck },
  { to: "/student/live", label: "Live attendance", icon: Radio },
  { to: "/student/notifications", label: "Notifications", icon: Bell, badge: "unread" },
  { to: "/student/profile", label: "Profile", icon: User },
];

export default function DashboardLayout() {
  const { user, profile, isStudent, logout } = useAuth();
  const navigate = useNavigate();
  const toast = useToast();
  const [open, setOpen] = useState(false);
  // Sidebar badges, always taken from the server: unread notifications (both roles)
  // and pending leave requests (teachers). Refreshed on load, when a page changes
  // them, and when an event arrives over WebSocket.
  const [counts, setCounts] = useState({ unread: 0, pending: 0 });
  const nav = isStudent ? STUDENT_NAV : TEACHER_NAV;

  const refreshCounts = useCallback(() => {
    notificationApi
      .unreadCount()
      .then((d) => setCounts((c) => ({ ...c, unread: d.unread_count })))
      .catch(() => {});
    if (!isStudent) {
      teacherApi
        .leavePendingCount()
        .then((d) => setCounts((c) => ({ ...c, pending: d.pending_count })))
        .catch(() => {});
    }
  }, [isStudent]);

  useEffect(() => {
    refreshCounts();
    return onNotificationsChanged(refreshCounts);
  }, [refreshCounts]);

  useAttendanceSocket((msg) => {
    if (msg.event === "notification.created") {
      refreshCounts();
      toast(msg.notification.title + ": " + msg.notification.message, "info");
    } else if (msg.event === "leave.updated" && !isStudent) {
      refreshCounts();
    }
  });

  const handleLogout = async () => {
    await logout();
    navigate("/login", { replace: true });
  };

  const displayName = profile?.full_name || user?.username;

  return (
    <div className="flex min-h-screen">
      {/* Sidebar */}
      <aside
        className={`fixed inset-y-0 left-0 z-30 w-64 transform border-r border-slate-200 bg-white transition-transform lg:static lg:translate-x-0 ${
          open ? "translate-x-0" : "-translate-x-full"
        }`}
      >
        <div className="flex h-16 items-center justify-between px-5">
          <span className="text-lg font-semibold text-brand-700">Attendance</span>
          <button className="lg:hidden" onClick={() => setOpen(false)} aria-label="Close menu">
            <X size={20} />
          </button>
        </div>
        <nav className="space-y-1 px-3">
          {nav.map(({ to, label, icon: Icon, end, badge }) => (
            <NavLink
              key={to}
              to={to}
              end={end}
              onClick={() => setOpen(false)}
              className={({ isActive }) =>
                `flex items-center gap-3 rounded-lg px-3 py-2 text-sm font-medium ${
                  isActive ? "bg-brand-50 text-brand-700" : "text-slate-600 hover:bg-slate-100"
                }`
              }
            >
              <Icon size={18} />
              <span className="flex-1">{label}</span>
              {badge && counts[badge] > 0 && (
                <span className="rounded-full bg-rose-600 px-2 text-xs text-white">{counts[badge]}</span>
              )}
            </NavLink>
          ))}
        </nav>
      </aside>
      {open && <div className="fixed inset-0 z-20 bg-slate-900/30 lg:hidden" onClick={() => setOpen(false)} />}

      {/* Main column */}
      <div className="flex min-w-0 flex-1 flex-col">
        <header className="sticky top-0 z-10 flex h-16 items-center justify-between border-b border-slate-200 bg-white px-4 lg:px-8">
          <button className="lg:hidden" onClick={() => setOpen(true)} aria-label="Open menu">
            <Menu size={22} />
          </button>
          <div className="ml-auto flex items-center gap-4">
            <div className="text-right">
              <p className="text-sm font-medium">{displayName}</p>
              <p className="text-xs text-slate-500">{isStudent ? "Student" : "Teacher"} · {user?.username}</p>
            </div>
            <button className="btn-ghost" onClick={handleLogout}>
              <LogOut size={16} /> Logout
            </button>
          </div>
        </header>
        <main className="flex-1 p-4 lg:p-8">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
