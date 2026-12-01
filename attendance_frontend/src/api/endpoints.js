import { api } from "./client";

export const authApi = {
  login: (payload) => api.post("/auth/login/", payload).then((r) => r.data),
  logout: (refresh) => api.post("/auth/logout/", { refresh }),
  changePassword: (payload) => api.post("/auth/change-password/", payload).then((r) => r.data),
  profile: () => api.get("/auth/profile/").then((r) => r.data),
};

export const teacherApi = {
  dashboard: () => api.get("/teacher/dashboard/").then((r) => r.data),
  classes: () => api.get("/teacher/classes/").then((r) => r.data),
  students: (params) => api.get("/teacher/students/", { params }).then((r) => r.data),
  student: (id) => api.get(`/teacher/students/${id}/`).then((r) => r.data),
  submitAttendance: (payload) => api.post("/teacher/attendance/submit/", payload).then((r) => r.data),
  correctAttendance: (id, payload) => api.patch(`/teacher/attendance/${id}/`, payload).then((r) => r.data),
  attendance: (params) => api.get("/teacher/attendance/", { params }).then((r) => r.data),
  summary: (params) => api.get("/teacher/attendance/summary/", { params }).then((r) => r.data),
  live: (params) => api.get("/teacher/attendance/live/", { params }).then((r) => r.data),
  exportReport: (params) => api.get("/teacher/reports/export/", { params, responseType: "blob" }),
  leaves: (params) => api.get("/teacher/leaves/", { params }).then((r) => r.data),
  leavePendingCount: () => api.get("/teacher/leaves/pending-count/").then((r) => r.data),
  approveLeave: (id, note = "") => api.post(`/teacher/leaves/${id}/approve/`, { note }).then((r) => r.data),
  rejectLeave: (id, note = "") => api.post(`/teacher/leaves/${id}/reject/`, { note }).then((r) => r.data),
};

export const studentApi = {
  dashboard: () => api.get("/student/dashboard/").then((r) => r.data),
  profile: () => api.get("/student/profile/").then((r) => r.data),
  attendance: (params) => api.get("/student/attendance/", { params }).then((r) => r.data),
  summary: () => api.get("/student/attendance/summary/").then((r) => r.data),
  monthly: (params) => api.get("/student/attendance/monthly/", { params }).then((r) => r.data),
  today: () => api.get("/student/attendance/today/").then((r) => r.data),
  leaves: (params) => api.get("/student/leaves/", { params }).then((r) => r.data),
  applyLeave: (payload) => api.post("/student/leaves/", payload).then((r) => r.data),
  cancelLeave: (id) => api.post(`/student/leaves/${id}/cancel/`).then((r) => r.data),
};

export const notificationApi = {
  list: (params) => api.get("/notifications/", { params }).then((r) => r.data),
  unreadCount: () => api.get("/notifications/unread-count/").then((r) => r.data),
  markRead: (id) => api.patch(`/notifications/${id}/read/`).then((r) => r.data),
  markAllRead: () => api.post("/notifications/mark-all-read/").then((r) => r.data),
};
