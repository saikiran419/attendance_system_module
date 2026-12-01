from django.db import models
from django.db.models import F, Q

from students.models import Student
from teachers.models import SchoolClass, Teacher


class LeaveStatus(models.TextChoices):
    PENDING = "PENDING", "Pending"
    APPROVED = "APPROVED", "Approved"
    REJECTED = "REJECTED", "Rejected"
    CANCELLED = "CANCELLED", "Cancelled"


class LeaveRequest(models.Model):
    """A student's request for leave over an inclusive date range, reviewed by a class teacher."""

    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name="leave_requests")
    # The class at the time of the request decides which teachers may review it.
    school_class = models.ForeignKey(SchoolClass, on_delete=models.PROTECT, related_name="leave_requests")
    start_date = models.DateField()
    end_date = models.DateField()
    reason = models.TextField(max_length=500)
    status = models.CharField(max_length=10, choices=LeaveStatus.choices, default=LeaveStatus.PENDING)
    reviewed_by = models.ForeignKey(
        Teacher, on_delete=models.SET_NULL, null=True, blank=True, related_name="reviewed_leaves"
    )
    review_note = models.CharField(max_length=255, blank=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.CheckConstraint(condition=Q(end_date__gte=F("start_date")), name="leave_end_after_start"),
        ]
        indexes = [
            models.Index(fields=["school_class", "status", "-created_at"]),
            models.Index(fields=["student", "start_date"]),
        ]

    @property
    def days(self):
        return (self.end_date - self.start_date).days + 1

    def __str__(self):
        return f"{self.student.student_id} {self.start_date}..{self.end_date} {self.status}"
