from django.conf import settings
from django.db import models

from students.models import Student
from teachers.models import SchoolClass, Teacher


class AttendanceStatus(models.TextChoices):
    PRESENT = "PRESENT", "Present"
    ABSENT = "ABSENT", "Absent"


class Attendance(models.Model):
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name="attendance_records")
    teacher = models.ForeignKey(Teacher, on_delete=models.PROTECT, related_name="marked_attendance")
    school_class = models.ForeignKey(SchoolClass, on_delete=models.PROTECT, related_name="attendance_records")
    attendance_date = models.DateField()
    status = models.CharField(max_length=10, choices=AttendanceStatus.choices)
    remarks = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-attendance_date", "student__student_id"]
        constraints = [
            models.UniqueConstraint(
                fields=["student", "attendance_date"], name="uniq_student_attendance_per_day"
            ),
            models.CheckConstraint(
                condition=models.Q(status__in=["PRESENT", "ABSENT"]), name="attendance_valid_status"
            ),
        ]
        indexes = [
            models.Index(fields=["school_class", "attendance_date"]),
            models.Index(fields=["student", "attendance_date"]),
        ]

    def __str__(self):
        return f"{self.student.student_id} {self.attendance_date} {self.status}"


class AttendanceAudit(models.Model):
    attendance = models.ForeignKey(Attendance, on_delete=models.CASCADE, related_name="audits")
    previous_status = models.CharField(max_length=10, choices=AttendanceStatus.choices)
    new_status = models.CharField(max_length=10, choices=AttendanceStatus.choices)
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name="attendance_corrections"
    )
    reason = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Audit {self.attendance_id}: {self.previous_status} -> {self.new_status}"
