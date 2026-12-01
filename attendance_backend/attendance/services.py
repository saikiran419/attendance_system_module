from datetime import date

from django.db import IntegrityError, transaction
from django.db.models import Count, Q
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from students.models import Student
from teachers.models import SchoolClass, TeacherClass

from .models import Attendance, AttendanceAudit, AttendanceStatus
from .realtime import broadcast_attendance
from .signals import attendance_status_changed


def _assert_teacher_assigned(teacher, school_class_id):
    if not TeacherClass.objects.filter(teacher=teacher, school_class_id=school_class_id).exists():
        # Same response for "class does not exist" and "not yours", so IDs cannot be probed.
        raise ValidationError({"school_class_id": "Class not found among your assigned classes."})


@transaction.atomic
def submit_attendance(*, teacher, school_class_id, attendance_date, records):
    """
    Bulk-create attendance for one class and date.
    - Existing records for the same student/date are never overwritten here
      (corrections go through correct_attendance, which is audited).
    - Runs in one transaction: either every new record is saved or none is.
    """
    if attendance_date > timezone.localdate():
        raise ValidationError({"attendance_date": "Attendance cannot be marked for a future date."})

    _assert_teacher_assigned(teacher, school_class_id)
    school_class = SchoolClass.objects.get(pk=school_class_id)

    requested_ids = [r["student_id"] for r in records]
    students = {
        s.pk: s
        for s in Student.objects.filter(pk__in=requested_ids, school_class_id=school_class_id, is_active=True)
    }
    unknown = [sid for sid in requested_ids if sid not in students]
    if unknown:
        raise ValidationError(
            {"records": f"Students not found in this class: {unknown}"}
        )

    already_marked = set(
        Attendance.objects.filter(
            student_id__in=requested_ids, attendance_date=attendance_date
        ).values_list("student_id", flat=True)
    )

    new_rows = []
    skipped = []
    for record in records:
        if record["student_id"] in already_marked:
            skipped.append(record["student_id"])
            continue
        new_rows.append(
            Attendance(
                student=students[record["student_id"]],
                teacher=teacher,
                school_class=school_class,
                attendance_date=attendance_date,
                status=record["status"],
                remarks=record.get("remarks", ""),
            )
        )

    try:
        created = Attendance.objects.bulk_create(new_rows)
    except IntegrityError:
        # Lost a race with another submission for the same students/date.
        raise ValidationError({"records": "Attendance was just submitted by someone else. Refresh and try again."})

    for row in created:
        _after_commit_effects(row, previous_status=None, changed_by=teacher.user)

    return {
        "class_id": school_class.pk,
        "date": attendance_date.isoformat(),
        "created": len(created),
        "skipped_already_marked": skipped,
        "present": sum(1 for r in created if r.status == AttendanceStatus.PRESENT),
        "absent": sum(1 for r in created if r.status == AttendanceStatus.ABSENT),
    }


@transaction.atomic
def correct_attendance(*, teacher, attendance, new_status, reason, remarks=None):
    """Change an existing record. Every change is written to AttendanceAudit."""
    locked = Attendance.objects.select_for_update().get(pk=attendance.pk)
    _assert_teacher_assigned(teacher, locked.school_class_id)

    if locked.status == new_status:
        raise ValidationError({"status": f"Attendance is already {new_status}."})

    previous = locked.status
    locked.status = new_status
    if remarks is not None:
        locked.remarks = str(remarks)[:255]
    locked.teacher = teacher
    locked.save(update_fields=["status", "remarks", "teacher", "updated_at"])

    AttendanceAudit.objects.create(
        attendance=locked,
        previous_status=previous,
        new_status=new_status,
        updated_by=teacher.user,
        reason=reason,
    )
    _after_commit_effects(locked, previous_status=previous, changed_by=teacher.user)
    return locked


def _after_commit_effects(attendance, *, previous_status, changed_by):
    """Signals and WebSocket pushes run only once the database commit succeeds."""
    def _fire():
        attendance_status_changed.send(
            sender=Attendance,
            attendance=attendance,
            previous_status=previous_status,
            new_status=attendance.status,
            changed_by=changed_by,
        )
        broadcast_attendance(attendance)

    transaction.on_commit(_fire)


def live_status(school_class_id, target_date):
    """Every active student in the class with today's status (or NOT_MARKED)."""
    marks = {
        a.student_id: a.status
        for a in Attendance.objects.filter(school_class_id=school_class_id, attendance_date=target_date)
    }
    students = Student.objects.filter(school_class_id=school_class_id, is_active=True).order_by("student_id")
    return [
        {
            "student_id": s.pk,
            "student_code": s.student_id,
            "full_name": s.full_name,
            "status": marks.get(s.pk, "NOT_MARKED"),
        }
        for s in students
    ]


def summary_for_students(student_ids):
    """
    Dynamic attendance stats. Only marked days count: unmarked days and
    holidays (no record) are never treated as absences.
    attendance_percentage = present / marked * 100
    """
    rows = (
        Attendance.objects.filter(student_id__in=student_ids)
        .values("student_id")
        .annotate(
            present=Count("id", filter=Q(status=AttendanceStatus.PRESENT)),
            absent=Count("id", filter=Q(status=AttendanceStatus.ABSENT)),
        )
    )
    result = {
        student_id: {
            "total_working_days": 0,
            "total_present_days": 0,
            "total_absent_days": 0,
            "attendance_percentage": 0.0,
        }
        for student_id in student_ids
    }
    for row in rows:
        marked = row["present"] + row["absent"]
        result[row["student_id"]] = {
            "total_working_days": marked,
            "total_present_days": row["present"],
            "total_absent_days": row["absent"],
            "attendance_percentage": round(row["present"] / marked * 100, 2) if marked else 0.0,
        }
    return result
