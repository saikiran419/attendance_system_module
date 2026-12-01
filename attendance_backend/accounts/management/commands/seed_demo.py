from datetime import date, timedelta
import random

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from accounts.models import User
from attendance.models import Attendance
from attendance.services import submit_attendance
from students.services import create_student_with_account
from teachers.models import SchoolClass, Teacher, TeacherClass


class Command(BaseCommand):
    help = (
        "Disabled demo-data generator. Use --allow-demo-data to explicitly opt in "
        "for a disposable development database."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            "--allow-demo-data",
            action="store_true",
            help="Explicitly permit generation of disposable demo accounts.",
        )
        parser.add_argument("--students", type=int, default=20, help="How many sample students to create.")
        parser.add_argument(
            "--history-days", type=int, default=0,
            help="Also generate this many days of random past attendance (weekdays only).",
        )

    @transaction.atomic
    def handle(self, *args, **options):
        if not options["allow_demo_data"]:
            raise CommandError(
                "Demo accounts are disabled. Pass --allow-demo-data only for a disposable database."
            )

        password = f"Demo-{User.objects.make_random_password(length=24)}"
        teacher_code = f"DEMO-T-{User.objects.make_random_password(length=8).upper()}"

        teacher_user, created = User.objects.get_or_create(
            username=teacher_code,
            defaults={"role": User.Role.TEACHER, "must_change_password": True, "first_name": "Default"},
        )
        if created:
            teacher_user.set_password(password)
            teacher_user.save()
        teacher, _ = Teacher.objects.get_or_create(
            user=teacher_user,
            defaults={"teacher_id": teacher_code, "full_name": "Default Teacher", "email": "teacher@example.com"},
        )
        self.stdout.write(self.style.SUCCESS(f"Teacher {teacher_code} ready (password: {password})."))

        year = f"{date.today().year}-{date.today().year + 1}"
        school_class, _ = SchoolClass.objects.get_or_create(
            class_name="10", section="A", academic_year=year, defaults={"class_teacher": teacher}
        )
        TeacherClass.objects.get_or_create(teacher=teacher, school_class=school_class)

        created_students = 0
        for n in range(1, options["students"] + 1):
            student_id = f"DEMO-S-{n:03d}"
            if User.objects.filter(username=student_id).exists():
                continue
            create_student_with_account(
                student_id=student_id,
                full_name=f"Sample Student {n:02d}",
                email=f"stu{n:03d}@example.com",
                mobile_number=f"9000000{n:03d}",
                school_class=school_class,
                roll_number=n,
                password=f"Demo-{User.objects.make_random_password(length=24)}",
            )
            created_students += 1
        self.stdout.write(self.style.SUCCESS(f"Created {created_students} sample students (logins = Student ID)."))

        days = options["history_days"]
        if days:
            self._seed_history(teacher, school_class, days)

    def _seed_history(self, teacher, school_class, days):
        students = list(school_class.students.all())
        rng = random.Random(42)
        added = 0
        for offset in range(days, 0, -1):
            day = date.today() - timedelta(days=offset)
            if day.weekday() >= 5:
                continue
            if Attendance.objects.filter(school_class=school_class, attendance_date=day).exists():
                continue
            records = [
                {"student_id": s.pk, "status": "ABSENT" if rng.random() < 0.12 else "PRESENT", "remarks": ""}
                for s in students
            ]
            result = submit_attendance(
                teacher=teacher, school_class_id=school_class.pk, attendance_date=day, records=records
            )
            added += result["created"]
        self.stdout.write(self.style.SUCCESS(f"Added {added} historical attendance rows."))
