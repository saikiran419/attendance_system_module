from django.db import models
from django.db.models import Q

from students.models import Student
from teachers.models import Teacher


class Notification(models.Model):
    """An alert for exactly one recipient: either a student or a teacher."""

    class Type(models.TextChoices):
        ABSENT = "ABSENT", "Marked absent"
        CORRECTION = "CORRECTION", "Attendance corrected"
        LEAVE_REQUEST = "LEAVE_REQUEST", "Leave requested"
        LEAVE_APPROVED = "LEAVE_APPROVED", "Leave approved"
        LEAVE_REJECTED = "LEAVE_REJECTED", "Leave rejected"

    student = models.ForeignKey(
        Student, on_delete=models.CASCADE, related_name="notifications", null=True, blank=True
    )
    teacher = models.ForeignKey(
        Teacher, on_delete=models.CASCADE, related_name="notifications", null=True, blank=True
    )
    title = models.CharField(max_length=120)
    message = models.TextField()
    notification_type = models.CharField(max_length=20, choices=Type.choices)
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["student", "is_read", "-created_at"]),
            models.Index(fields=["teacher", "is_read", "-created_at"]),
        ]
        constraints = [
            models.CheckConstraint(
                condition=(
                    Q(student__isnull=False, teacher__isnull=True)
                    | Q(student__isnull=True, teacher__isnull=False)
                ),
                name="notification_single_recipient",
            )
        ]

    def __str__(self):
        recipient = self.student.student_id if self.student_id else self.teacher.teacher_id
        return f"{recipient}: {self.title}"
