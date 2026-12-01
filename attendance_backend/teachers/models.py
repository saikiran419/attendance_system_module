from django.conf import settings
from django.core.validators import RegexValidator
from django.db import models

phone_validator = RegexValidator(r"^\+?[0-9]{7,15}$", "Enter a valid phone number (7-15 digits).")


class Teacher(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="teacher_profile",
    )
    teacher_id = models.CharField(max_length=20, unique=True)
    full_name = models.CharField(max_length=150)
    email = models.EmailField(blank=True)
    mobile_number = models.CharField(max_length=15, blank=True, validators=[phone_validator])

    class Meta:
        ordering = ["full_name"]

    def __str__(self):
        return f"{self.teacher_id} - {self.full_name}"


class SchoolClass(models.Model):
    """Named `SchoolClass` because `Class` is a reserved word in Python."""

    class_name = models.CharField(max_length=20)
    section = models.CharField(max_length=10)
    academic_year = models.CharField(max_length=9, help_text="e.g. 2026-2027")
    class_teacher = models.ForeignKey(
        Teacher, on_delete=models.SET_NULL, null=True, blank=True, related_name="owned_classes"
    )

    class Meta:
        ordering = ["class_name", "section"]
        constraints = [
            models.UniqueConstraint(
                fields=["class_name", "section", "academic_year"], name="uniq_class_section_year"
            )
        ]

    def __str__(self):
        return f"{self.class_name}-{self.section} ({self.academic_year})"


class TeacherClass(models.Model):
    teacher = models.ForeignKey(Teacher, on_delete=models.CASCADE, related_name="assignments")
    school_class = models.ForeignKey(SchoolClass, on_delete=models.CASCADE, related_name="teacher_assignments")
    assigned_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["teacher", "school_class"], name="uniq_teacher_class")
        ]

    def __str__(self):
        return f"{self.teacher.teacher_id} -> {self.school_class}"
