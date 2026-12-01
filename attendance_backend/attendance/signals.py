from django.dispatch import Signal

# Sent inside the same transaction as an attendance change.
# kwargs: attendance, previous_status (None for a first mark), new_status, changed_by (User)
attendance_status_changed = Signal()
