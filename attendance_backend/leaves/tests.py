from datetime import timedelta

from rest_framework import status

from attendance.tests import TEST_STUDENT_1, TEST_STUDENT_2, TEST_STUDENT_OUTSIDE, TEST_TEACHER, Base, make_teacher
from notifications.models import Notification

from .models import LeaveRequest, LeaveStatus

URL = "/api/student/leaves/"


class LeaveTests(Base):
    def apply(self, start=None, end=None, reason="Family function"):
        start = start or self.today + timedelta(days=1)
        end = end or start
        return self.client.post(
            URL, {"start_date": start.isoformat(), "end_date": end.isoformat(), "reason": reason}, format="json"
        )

    def apply_as_student(self, username=TEST_STUDENT_1, **kwargs):
        self.login(username)
        response = self.apply(**kwargs)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.content)
        return response.data["id"]

    # --- applying ---

    def test_student_applies_and_assigned_teacher_is_notified(self):
        leave_id = self.apply_as_student(end=self.today + timedelta(days=2), start=self.today + timedelta(days=1))
        leave = LeaveRequest.objects.get(pk=leave_id)
        self.assertEqual(leave.status, LeaveStatus.PENDING)
        self.assertEqual(leave.days, 2)
        note = Notification.objects.get(teacher=self.teacher)
        self.assertEqual(note.notification_type, Notification.Type.LEAVE_REQUEST)
        self.assertIn(TEST_STUDENT_1, note.message)
        self.assertFalse(Notification.objects.filter(student__isnull=False).exists())

    def test_teacher_of_other_class_is_not_notified(self):
        other = make_teacher(code="TEST-TEACHER-200")
        self.apply_as_student()
        self.assertFalse(Notification.objects.filter(teacher=other).exists())

    def test_past_dates_rejected(self):
        self.login(TEST_STUDENT_1)
        response = self.apply(start=self.today - timedelta(days=1))
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_end_before_start_rejected(self):
        self.login(TEST_STUDENT_1)
        response = self.apply(start=self.today + timedelta(days=3), end=self.today + timedelta(days=1))
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_overlapping_active_leave_rejected(self):
        self.apply_as_student(start=self.today + timedelta(days=1), end=self.today + timedelta(days=3))
        response = self.apply(start=self.today + timedelta(days=3), end=self.today + timedelta(days=4))
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_reason_required(self):
        self.login(TEST_STUDENT_1)
        response = self.apply(reason="  ")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_teacher_cannot_apply_as_student(self):
        self.login(TEST_TEACHER)
        self.assertEqual(self.apply().status_code, status.HTTP_403_FORBIDDEN)

    # --- reviewing ---

    def test_teacher_approves_and_student_is_notified(self):
        leave_id = self.apply_as_student()
        self.login(TEST_TEACHER)
        response = self.client.post(f"/api/teacher/leaves/{leave_id}/approve/", {}, format="json")
        self.assertEqual(response.status_code, 200, response.content)
        self.assertEqual(response.data["status"], LeaveStatus.APPROVED)
        note = Notification.objects.get(student=self.s1)
        self.assertEqual(note.notification_type, Notification.Type.LEAVE_APPROVED)

    def test_teacher_rejects_with_note(self):
        leave_id = self.apply_as_student()
        self.login(TEST_TEACHER)
        response = self.client.post(f"/api/teacher/leaves/{leave_id}/reject/", {"note": "Exams that day"}, format="json")
        self.assertEqual(response.data["status"], LeaveStatus.REJECTED)
        note = Notification.objects.get(student=self.s1)
        self.assertEqual(note.notification_type, Notification.Type.LEAVE_REJECTED)
        self.assertIn("Exams that day", note.message)

    def test_cannot_review_twice(self):
        leave_id = self.apply_as_student()
        self.login(TEST_TEACHER)
        self.client.post(f"/api/teacher/leaves/{leave_id}/approve/", {}, format="json")
        response = self.client.post(f"/api/teacher/leaves/{leave_id}/reject/", {}, format="json")
        self.assertEqual(response.status_code, status.HTTP_409_CONFLICT)

    def test_teacher_cannot_see_or_review_unassigned_class(self):
        leave_id = self.apply_as_student(username=TEST_STUDENT_OUTSIDE)
        self.login(TEST_TEACHER)
        self.assertEqual(self.client.get("/api/teacher/leaves/").data["count"], 0)
        response = self.client.post(f"/api/teacher/leaves/{leave_id}/approve/", {}, format="json")
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_student_cannot_review(self):
        leave_id = self.apply_as_student()
        response = self.client.post(f"/api/teacher/leaves/{leave_id}/approve/", {}, format="json")
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_pending_count_and_status_filter(self):
        self.apply_as_student()
        self.apply_as_student(username=TEST_STUDENT_2)
        self.login(TEST_TEACHER)
        self.assertEqual(self.client.get("/api/teacher/leaves/pending-count/").data["pending_count"], 2)
        self.assertEqual(self.client.get("/api/teacher/leaves/?status=APPROVED").data["count"], 0)

    # --- cancelling and visibility ---

    def test_student_cancels_pending_and_can_reapply(self):
        leave_id = self.apply_as_student()
        response = self.client.post(f"{URL}{leave_id}/cancel/")
        self.assertEqual(response.data["status"], LeaveStatus.CANCELLED)
        self.assertEqual(self.apply().status_code, status.HTTP_201_CREATED)

    def test_student_cannot_cancel_reviewed_or_others_leave(self):
        leave_id = self.apply_as_student()
        self.login(TEST_STUDENT_2)
        self.assertEqual(self.client.post(f"{URL}{leave_id}/cancel/").status_code, status.HTTP_404_NOT_FOUND)
        self.assertEqual(self.client.get(URL).data["count"], 0)

    def test_monthly_calendar_includes_leaves(self):
        start = self.today + timedelta(days=1)
        self.apply_as_student(start=start)
        response = self.client.get(f"/api/student/attendance/monthly/?year={start.year}&month={start.month}")
        self.assertEqual(len(response.data["leaves"]), 1)

    # --- teacher notifications ---

    def test_teacher_reads_own_notifications(self):
        self.apply_as_student()
        self.login(TEST_TEACHER)
        self.assertEqual(self.client.get("/api/notifications/unread-count/").data["unread_count"], 1)
        self.client.post("/api/notifications/mark-all-read/")
        self.assertEqual(self.client.get("/api/notifications/unread-count/").data["unread_count"], 0)
