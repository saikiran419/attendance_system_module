from django.urls import path

from .views import (
    StudentAttendanceListView,
    StudentAttendanceSummaryView,
    StudentDashboardView,
    StudentMonthlyAttendanceView,
    StudentProfileView,
    StudentTodayAttendanceView,
)

# Mounted at /api/student/
urlpatterns = [
    path("dashboard/", StudentDashboardView.as_view(), name="student-dashboard"),
    path("profile/", StudentProfileView.as_view(), name="student-profile"),
    path("attendance/", StudentAttendanceListView.as_view(), name="student-attendance"),
    path("attendance/summary/", StudentAttendanceSummaryView.as_view(), name="student-attendance-summary"),
    path("attendance/monthly/", StudentMonthlyAttendanceView.as_view(), name="student-attendance-monthly"),
    path("attendance/today/", StudentTodayAttendanceView.as_view(), name="student-attendance-today"),
]
