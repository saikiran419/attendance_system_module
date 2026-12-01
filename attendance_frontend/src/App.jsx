import { Navigate, Route, Routes } from "react-router-dom";
import DashboardLayout from "./layouts/DashboardLayout";
import ProtectedRoute, { RedirectIfAuthenticated } from "./routes/ProtectedRoute";
import LoginSelect from "./pages/auth/LoginSelect";
import LoginForm from "./pages/auth/LoginForm";
import ChangePassword from "./pages/auth/ChangePassword";
import NotFound from "./pages/NotFound";

import TeacherDashboard from "./pages/teacher/Dashboard";
import TeacherStudents from "./pages/teacher/StudentList";
import TeacherStudentDetails from "./pages/teacher/StudentDetails";
import MarkAttendance from "./pages/teacher/MarkAttendance";
import LiveAttendance from "./pages/teacher/LiveAttendance";
import AttendanceHistory from "./pages/teacher/AttendanceHistory";
import Reports from "./pages/teacher/Reports";
import LeaveRequests from "./pages/teacher/LeaveRequests";
import Profile from "./pages/Profile";

import StudentDashboard from "./pages/student/Dashboard";
import MyAttendance from "./pages/student/MyAttendance";
import StudentLive from "./pages/student/LiveAttendance";
import Notifications from "./pages/student/Notifications";

export default function App() {
  return (
    <Routes>
      <Route element={<RedirectIfAuthenticated />}>
        <Route path="/" element={<LoginSelect />} />
        <Route path="/login" element={<LoginSelect />} />
        <Route path="/login/teacher" element={<LoginForm role="TEACHER" />} />
        <Route path="/login/student" element={<LoginForm role="STUDENT" />} />
      </Route>

      <Route element={<ProtectedRoute />}>
        <Route path="/change-password" element={<ChangePassword />} />
      </Route>

      <Route element={<ProtectedRoute role="TEACHER" />}>
        <Route element={<DashboardLayout />}>
          <Route path="/teacher" element={<TeacherDashboard />} />
          <Route path="/teacher/students" element={<TeacherStudents />} />
          <Route path="/teacher/students/:id" element={<TeacherStudentDetails />} />
          <Route path="/teacher/mark" element={<MarkAttendance />} />
          <Route path="/teacher/live" element={<LiveAttendance />} />
          <Route path="/teacher/history" element={<AttendanceHistory />} />
          <Route path="/teacher/reports" element={<Reports />} />
          <Route path="/teacher/leaves" element={<LeaveRequests />} />
          <Route path="/teacher/notifications" element={<Notifications />} />
          <Route path="/teacher/profile" element={<Profile />} />
        </Route>
      </Route>

      <Route element={<ProtectedRoute role="STUDENT" />}>
        <Route element={<DashboardLayout />}>
          <Route path="/student" element={<StudentDashboard />} />
          <Route path="/student/attendance" element={<MyAttendance />} />
          <Route path="/student/live" element={<StudentLive />} />
          <Route path="/student/notifications" element={<Notifications />} />
          <Route path="/student/profile" element={<Profile />} />
        </Route>
      </Route>

      <Route path="/home" element={<Navigate to="/" replace />} />
      <Route path="*" element={<NotFound />} />
    </Routes>
  );
}
