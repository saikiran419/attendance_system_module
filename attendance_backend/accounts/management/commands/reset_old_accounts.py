from django.db import transaction

from accounts.models import User
from django.core.management.base import BaseCommand
from students.models import Student
from teachers.models import Teacher


class Command(BaseCommand):
    help = (
        "Safely deactivates old student/teacher accounts, preserves profiles and "
        "attendance history, and deletes old role-based auth users except Admin."
    )

    @transaction.atomic
    def handle(self, *args, **options):
        admin_names = list(
            User.objects.filter(is_superuser=True).values_list("username", flat=True)
        )
        old_users = User.objects.filter(role__in=[User.Role.TEACHER, User.Role.STUDENT])
        old_users = old_users.exclude(is_superuser=True)

        student_count = Student.objects.update(is_active=False)
        Student.objects.filter(user__isnull=False).update(is_active=False)

        teacher_count = Teacher.objects.count()
        deleted_count = old_users.count()
        deleted_users = list(old_users.values_list("username", flat=True))

        old_users.delete()

        self.stdout.write(
            self.style.WARNING(
                f"Preserved {student_count} student profiles and {teacher_count} teacher profiles."
            )
        )
        self.stdout.write(
            self.style.SUCCESS(
                f"Deleted {deleted_count} old role auth users: {', '.join(deleted_users)}"
            )
        )
        self.stdout.write(
            self.style.SUCCESS(
                f"Preserved superusers: {', '.join(admin_names)}"
            )
        )
