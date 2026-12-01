from django.urls import path

from .views import StudentDetailView, StudentListCreateView

# Mounted at /api/students/
urlpatterns = [
    path("", StudentListCreateView.as_view(), name="students-list-create"),
    path("<int:pk>/", StudentDetailView.as_view(), name="students-detail"),
]
