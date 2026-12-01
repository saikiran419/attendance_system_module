from django.db import transaction
from django.db.models import Q
from django.utils import timezone
from rest_framework import status
from rest_framework.exceptions import APIException, NotFound, ValidationError

from attendance.realtime import broadcast_leave, push_notification, push_teacher_notification
from notifications.models import Notification
from students.models import Student
from teachers.models import Teacher
from teachers.permissions import assigned_class_ids

from .models import LeaveRequest, LeaveStatus

MAX_LEAVE_DAYS = 30
ACTIVE_STATUSES = (LeaveStatus.PENDING, LeaveStatus.APPROVED)


class Conflict(APIException):
    status_code = status.HTTP_409_CONFLICT
    default_detail = "This request conflicts with the current state."
    default_code = "conflict"


def _fmt(day):
    return day.strftime("%d-%m-%Y")


def _range_text(leave):
    if leave.start_date == leave.end_date:
        return _fmt(leave.start_date)
    return f"{_fmt(leave.start_date)} to {_fmt(leave.end_date)}"


def teachers_for_class(class_id):
    """Every teacher assigned to the class, plus its class teacher."""
    return Teacher.objects.filter(
        Q(assignments__school_class_id=class_id) | Q(owned_classes__id=class_id)
    ).distinct()


def apply_for_leave(student, *, start_date, end_date, reason):
    today = timezone.localdate()
    if end_date < start_date:
        raise ValidationError({"end_date": "End date cannot be before the start date."})
    if start_date < today:
        raise ValidationError({"start_date": "Leave can only be requested for today or a later date."})
    if (end_date - start_date).days + 1 > MAX_LEAVE_DAYS:
        raise ValidationError({"end_date": f"A single leave request can cover at most {MAX_LEAVE_DAYS} days."})

    with transaction.atomic():
        # Lock the student row so two simultaneous requests cannot both pass the overlap check.
        Student.objects.select_for_update().get(pk=student.pk)
        overlap = LeaveRequest.objects.filter(
            student=student,
            status__in=ACTIVE_STATUSES,
            start_date__lte=end_date,
            end_date__gte=start_date,
        ).first()
        if overlap:
            raise ValidationError(
                {"start_date": f"You already have a {overlap.get_status_display().lower()} leave for {_range_text(overlap)}."}
            )

        leave = LeaveRequest.objects.create(
            student=student,
            school_class=student.school_class,
            start_date=start_date,
            end_date=end_date,
            reason=reason,
        )
        notifications = [
            Notification.objects.create(
                teacher=teacher,
                title="New leave request",
                message=(
                    f"{student.full_name} ({student.student_id}, Class {student.class_name}-{student.section}) "
                    f"requested leave for {_range_text(leave)} ({leave.days} day{'s' if leave.days != 1 else ''}). "
                    f"Reason: {reason}"
                ),
                notification_type=Notification.Type.LEAVE_REQUEST,
            )
            for teacher in teachers_for_class(student.school_class_id)
        ]

        def _fire():
            for notification in notifications:
                push_teacher_notification(notification.teacher_id, notification)
            broadcast_leave(leave)

        transaction.on_commit(_fire)
    return leave


def review_leave(teacher, leave_pk, *, approve, note=""):
    with transaction.atomic():
        leave = (
            LeaveRequest.objects.select_for_update()
            .filter(pk=leave_pk, school_class_id__in=assigned_class_ids(teacher))
            .first()
        )
        if leave is None:
            raise NotFound("Leave request not found.")  # 404 also hides other classes' requests
        if leave.status != LeaveStatus.PENDING:
            raise Conflict(f"This leave request is already {leave.get_status_display().lower()}.")

        leave.status = LeaveStatus.APPROVED if approve else LeaveStatus.REJECTED
        leave.reviewed_by = teacher
        leave.review_note = note
        leave.reviewed_at = timezone.now()
        leave.save(update_fields=["status", "reviewed_by", "review_note", "reviewed_at"])

        decision = "approved" if approve else "rejected"
        message = f"Dear Student, your leave request for {_range_text(leave)} has been {decision} by {teacher.full_name}."
        if note:
            message += f" Note: {note}"
        notification = Notification.objects.create(
            student=leave.student,
            title=f"Leave {decision}",
            message=message,
            notification_type=Notification.Type.LEAVE_APPROVED if approve else Notification.Type.LEAVE_REJECTED,
        )

        def _fire():
            push_notification(leave.student_id, notification)
            broadcast_leave(leave)

        transaction.on_commit(_fire)
    return leave


def cancel_leave(student, leave_pk):
    with transaction.atomic():
        leave = LeaveRequest.objects.select_for_update().filter(pk=leave_pk, student=student).first()
        if leave is None:
            raise NotFound("Leave request not found.")
        if leave.status != LeaveStatus.PENDING:
            raise Conflict(f"Only pending requests can be cancelled; this one is {leave.get_status_display().lower()}.")
        leave.status = LeaveStatus.CANCELLED
        leave.save(update_fields=["status"])
        transaction.on_commit(lambda: broadcast_leave(leave))
    return leave
