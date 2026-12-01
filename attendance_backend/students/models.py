from django.conf import settings
from django.db import models

from teachers.models import SchoolClass, phone_validator


class Student(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="student_profile",
    )
    student_id = models.CharField(max_length=20, unique=True)
    full_name = models.CharField(max_length=150)
    email = models.EmailField(blank=True)
    mobile_number = models.CharField(max_length=15, blank=True, validators=[phone_validator])
    # class_name and section are read from the linked class (see properties below),
    # so a class rename or section change is applied to every student at once.
    school_class = models.ForeignKey(SchoolClass, on_delete=models.PROTECT, related_name="students")
    roll_number = models.PositiveIntegerField(null=True, blank=True)
    profile_picture = models.ImageField(upload_to="profiles/", null=True, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["student_id"]
        indexes = [models.Index(fields=["school_class", "is_active"])]

    @property
    def class_name(self):
        return self.school_class.class_name

    @property
    def section(self):
        return self.school_class.section

    def __str__(self):
        return f"{self.student_id} - {self.full_name}"
