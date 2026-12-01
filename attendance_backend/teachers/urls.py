from django.urls import path

from reports.views import AttendanceReportExportView

from .views import (
    TeacherAttendanceCorrectionView,
    TeacherAttendanceListView,
    TeacherAttendanceSubmitView,
    TeacherAttendanceSummaryView,
    TeacherClassListView,
    TeacherDashboardView,
    TeacherLiveAttendanceView,
    TeacherManagementView,
    TeacherStudentDetailView,
    TeacherStudentListView,
)

urlpatterns = [
    path("management/", TeacherManagementView.as_view(), name="teacher-management"),
    path("dashboard/", TeacherDashboardView.as_view(), name="teacher-dashboard"),
    path("classes/", TeacherClassListView.as_view(), name="teacher-classes"),
    path("students/", TeacherStudentListView.as_view(), name="teacher-students"),
    path("students/<int:pk>/", TeacherStudentDetailView.as_view(), name="teacher-student-detail"),
    path("attendance/", TeacherAttendanceListView.as_view(), name="teacher-attendance"),
    path("attendance/submit/", TeacherAttendanceSubmitView.as_view(), name="teacher-attendance-submit"),
    path("attendance/<int:pk>/", TeacherAttendanceCorrectionView.as_view(), name="teacher-attendance-correct"),
    path("attendance/summary/", TeacherAttendanceSummaryView.as_view(), name="teacher-attendance-summary"),
    path("attendance/live/", TeacherLiveAttendanceView.as_view(), name="teacher-attendance-live"),
    path("reports/export/", AttendanceReportExportView.as_view(), name="teacher-reports-export"),
]
