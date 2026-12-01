from django.contrib import admin
from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView

from leaves.urls import student_urlpatterns as student_leave_urls
from leaves.urls import teacher_urlpatterns as teacher_leave_urls

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/auth/", include("accounts.urls")),
    path("api/teacher/leaves/", include(teacher_leave_urls)),
    path("api/teacher/", include("teachers.urls")),
    path("api/student/leaves/", include(student_leave_urls)),
    path("api/student/", include("students.urls")),
    path("api/students/", include("students.management_urls")),
    path("api/notifications/", include("notifications.urls")),
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="swagger-ui"),
]
