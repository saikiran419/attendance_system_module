from django.urls import path

from .views import (
    StudentLeaveCancelView,
    StudentLeaveListCreateView,
    TeacherLeaveListView,
    TeacherLeavePendingCountView,
    TeacherLeaveReviewView,
)

# Mounted at /api/student/leaves/
student_urlpatterns = [
    path("", StudentLeaveListCreateView.as_view(), name="student-leaves"),
    path("<int:pk>/cancel/", StudentLeaveCancelView.as_view(), name="student-leave-cancel"),
]

# Mounted at /api/teacher/leaves/
teacher_urlpatterns = [
    path("", TeacherLeaveListView.as_view(), name="teacher-leaves"),
    path("pending-count/", TeacherLeavePendingCountView.as_view(), name="teacher-leaves-pending-count"),
    path("<int:pk>/approve/", TeacherLeaveReviewView.as_view(approve=True), name="teacher-leave-approve"),
    path("<int:pk>/reject/", TeacherLeaveReviewView.as_view(approve=False), name="teacher-leave-reject"),
]
