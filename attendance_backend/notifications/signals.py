from django.dispatch import receiver

from attendance.realtime import push_notification
from attendance.signals import attendance_status_changed

from .models import Notification
from .services import build_message


@receiver(attendance_status_changed)
def create_attendance_notification(sender, attendance, previous_status, new_status, changed_by, **kwargs):
    """
    Business rules 9 and 10:
    - Marked ABSENT (new record or Present -> Absent): notify the student.
    - Absent -> Present correction: notify the student of the correction.
    - Present is not notified on first mark (present notifications are optional).
    - Unmarked days never reach this code, so they never create notifications.
    """
    if new_status == "ABSENT" and previous_status != "ABSENT":
        notification_type = Notification.Type.ABSENT
    elif previous_status == "ABSENT" and new_status == "PRESENT":
        notification_type = Notification.Type.CORRECTION
    else:
        return

    notification = Notification.objects.create(
        student_id=attendance.student_id,
        title=build_message(notification_type, "title"),
        message=build_message(notification_type, "body", attendance=attendance),
        notification_type=notification_type,
    )
    push_notification(attendance.student_id, notification)
