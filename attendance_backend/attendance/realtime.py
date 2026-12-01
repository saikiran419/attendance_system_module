from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer


def push_to_group(group, payload):
    """Send a JSON payload to every WebSocket connected to a channel group."""
    layer = get_channel_layer()
    if layer is None:
        return
    async_to_sync(layer.group_send)(group, {"type": "app.message", "payload": payload})


def student_group(student_pk):
    return f"student_{student_pk}"


def class_group(class_pk):
    return f"class_{class_pk}"


def broadcast_attendance(attendance):
    payload = {
        "event": "attendance.updated",
        "attendance_id": attendance.pk,
        "student_id": attendance.student_id,
        "class_id": attendance.school_class_id,
        "date": attendance.attendance_date.isoformat(),
        "status": attendance.status,
    }
    push_to_group(class_group(attendance.school_class_id), payload)
    push_to_group(student_group(attendance.student_id), payload)


def teacher_group(teacher_pk):
    return f"teacher_{teacher_pk}"


def push_notification(student_pk, notification):
    push_to_group(student_group(student_pk), notification_payload(notification))


def push_teacher_notification(teacher_pk, notification):
    push_to_group(teacher_group(teacher_pk), notification_payload(notification))


def broadcast_leave(leave):
    """Tell the student and the class's teachers that a leave request changed."""
    payload = {
        "event": "leave.updated",
        "leave_id": leave.pk,
        "student_id": leave.student_id,
        "class_id": leave.school_class_id,
        "status": leave.status,
    }
    push_to_group(class_group(leave.school_class_id), payload)
    push_to_group(student_group(leave.student_id), payload)


def notification_payload(notification):
    return {
        "event": "notification.created",
        "notification": {
            "id": notification.pk,
            "title": notification.title,
            "message": notification.message,
            "notification_type": notification.notification_type,
            "created_at": notification.created_at.isoformat(),
        },
    }
