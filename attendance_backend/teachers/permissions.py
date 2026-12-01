from rest_framework.permissions import BasePermission

from accounts.models import User

from .models import TeacherClass


def get_teacher(user):
    """Return the Teacher profile for an authenticated teacher user, or None."""
    if not user or not user.is_authenticated or user.role != User.Role.TEACHER:
        return None
    return getattr(user, "teacher_profile", None)


def assigned_class_ids(teacher):
    return TeacherClass.objects.filter(teacher=teacher).values_list("school_class_id", flat=True)


class IsAssignedTeacher(BasePermission):
    """Grants access only to users who have a Teacher profile."""

    message = "Only teachers can perform this action."

    def has_permission(self, request, view):
        return get_teacher(request.user) is not None
