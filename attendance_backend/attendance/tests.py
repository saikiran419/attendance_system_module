from datetime import timedelta

from django.test import override_settings
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from accounts.models import User
from attendance.models import Attendance, AttendanceAudit
from notifications.models import Notification
from students.services import create_student_with_account
from teachers.models import SchoolClass, Teacher, TeacherClass


TEST_PASSWORD = "Testpass@2026"
TEST_TEACHER = "TEST-TEACHER-100"
TEST_STUDENT_1 = "TEST-STUDENT-001"
TEST_STUDENT_2 = "TEST-STUDENT-002"
TEST_STUDENT_OUTSIDE = "TEST-STUDENT-900"


def make_teacher(code=TEST_TEACHER, password=TEST_PASSWORD, must_change=False):
    user = User(username=code, role=User.Role.TEACHER, must_change_password=must_change)
    user.set_password(password)
    user.save()
    return Teacher.objects.create(user=user, teacher_id=code, full_name=f"Teacher {code}")


class Base(APITestCase):
    def setUp(self):
        # TestCase wraps each test in a transaction that never commits, so on_commit
        # callbacks (signals, WebSocket pushes) would never run. Run them immediately.
        from unittest import mock

        patcher = mock.patch("django.db.transaction.on_commit", side_effect=lambda func, using=None: func())
        patcher.start()
        self.addCleanup(patcher.stop)

        throttle_patcher = mock.patch("accounts.views.LoginView.throttle_classes", [])
        throttle_patcher.start()
        self.addCleanup(throttle_patcher.stop)

        self.teacher = make_teacher()
        self.class_a = SchoolClass.objects.create(class_name="10", section="A", academic_year="2026-2027")
        self.class_b = SchoolClass.objects.create(class_name="9", section="B", academic_year="2026-2027")
        TeacherClass.objects.create(teacher=self.teacher, school_class=self.class_a)
        self.s1 = create_student_with_account(
            student_id=TEST_STUDENT_1, full_name="One", school_class=self.class_a, email="", mobile_number="",
            password=TEST_PASSWORD,
        )
        self.s2 = create_student_with_account(
            student_id=TEST_STUDENT_2, full_name="Two", school_class=self.class_a, email="", mobile_number="",
            password=TEST_PASSWORD,
        )
        self.outsider = create_student_with_account(
            student_id=TEST_STUDENT_OUTSIDE, full_name="Outsider", school_class=self.class_b,
            email="", mobile_number="", password=TEST_PASSWORD,
        )
        # Students start with must_change_password=True; clear it for normal API tests.
        User.objects.filter(role=User.Role.STUDENT).update(must_change_password=False)
        self.today = timezone.localdate()

    def login(self, username, password=TEST_PASSWORD):
        response = self.client.post("/api/auth/login/", {"username": username, "password": password}, format="json")
        self.assertEqual(response.status_code, 200, response.content)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {response.data['access']}")
        return response

    def submit(self, records, day=None):
        return self.client.post(
            "/api/teacher/attendance/submit/",
            {
                "school_class_id": self.class_a.pk,
                "attendance_date": (day or self.today).isoformat(),
                "records": records,
            },
            format="json",
        )


class AuthTests(Base):
    def test_teacher_login_returns_tokens_and_profile(self):
        response = self.client.post(
            "/api/auth/login/", {"username": TEST_TEACHER, "password": TEST_PASSWORD, "role": "TEACHER"}, format="json"
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn("access", response.data)
        self.assertIn("refresh", response.data)
        self.assertEqual(response.data["profile"]["teacher_id"], TEST_TEACHER)

    def test_wrong_portal_is_rejected_with_generic_message(self):
        response = self.client.post(
            "/api/auth/login/", {"username": TEST_STUDENT_1, "password": TEST_PASSWORD, "role": "TEACHER"}, format="json"
        )
        self.assertEqual(response.status_code, 400)

    def test_student_account_created_with_student_id_as_username(self):
        user = User.objects.get(username=TEST_STUDENT_1)
        self.assertEqual(user.role, User.Role.STUDENT)
        self.assertTrue(user.check_password(TEST_PASSWORD))
        self.assertNotEqual(user.password, TEST_PASSWORD)

    def test_new_account_must_change_password_before_using_api(self):
        User.objects.filter(username=TEST_STUDENT_1).update(must_change_password=True)
        self.login(TEST_STUDENT_1)
        response = self.client.get("/api/student/profile/")
        self.assertEqual(response.status_code, 403)
        # The change-password endpoint is still reachable.
        response = self.client.post(
            "/api/auth/change-password/",
            {"old_password": TEST_PASSWORD, "new_password": "Newpass@2026", "confirm_password": "Newpass@2026"},
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.client.get("/api/student/profile/").status_code, 200)

    def test_protected_endpoint_requires_authentication(self):
        self.assertEqual(self.client.get("/api/teacher/dashboard/").status_code, 401)


class RoleAccessTests(Base):
    def test_student_cannot_call_teacher_apis(self):
        self.login(TEST_STUDENT_1)
        self.assertEqual(self.client.get("/api/teacher/students/").status_code, 403)
        self.assertEqual(self.submit([{"student_id": self.s1.pk, "status": "PRESENT"}]).status_code, 403)

    def test_student_cannot_see_other_students_record(self):
        self.login(TEST_STUDENT_1)
        response = self.client.get(f"/api/teacher/students/{self.s2.pk}/")
        self.assertEqual(response.status_code, 403)

    def test_teacher_cannot_access_unassigned_class(self):
        self.login(TEST_TEACHER)
        response = self.client.get(f"/api/teacher/students/{self.outsider.pk}/")
        self.assertEqual(response.status_code, 404)

    def test_teacher_cannot_submit_for_unassigned_class(self):
        self.login(TEST_TEACHER)
        response = self.client.post(
            "/api/teacher/attendance/submit/",
            {
                "school_class_id": self.class_b.pk,
                "attendance_date": self.today.isoformat(),
                "records": [{"student_id": self.outsider.pk, "status": "ABSENT"}],
            },
            format="json",
        )
        self.assertEqual(response.status_code, 400)


class AttendanceTests(Base):
    def test_present_and_absent_are_saved(self):
        self.login(TEST_TEACHER)
        response = self.submit([
            {"student_id": self.s1.pk, "status": "PRESENT"},
            {"student_id": self.s2.pk, "status": "ABSENT"},
        ])
        self.assertEqual(response.status_code, 201, response.content)
        self.assertEqual(response.data["created"], 2)
        self.assertEqual(Attendance.objects.filter(attendance_date=self.today).count(), 2)

    def test_duplicate_attendance_is_prevented(self):
        self.login(TEST_TEACHER)
        records = [{"student_id": self.s1.pk, "status": "PRESENT"}]
        self.assertEqual(self.submit(records).status_code, 201)
        response = self.submit(records)
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["created"], 0)
        self.assertEqual(response.data["skipped_already_marked"], [self.s1.pk])
        self.assertEqual(Attendance.objects.filter(student=self.s1, attendance_date=self.today).count(), 1)

    def test_future_dates_are_rejected(self):
        self.login(TEST_TEACHER)
        response = self.submit(
            [{"student_id": self.s1.pk, "status": "PRESENT"}], day=self.today + timedelta(days=1)
        )
        self.assertEqual(response.status_code, 400)

    def test_student_list_status_filter(self):
        self.login(TEST_TEACHER)
        self.submit([{"student_id": self.s1.pk, "status": "ABSENT"}])
        response = self.client.get(f"/api/teacher/students/?status=ABSENT&date={self.today.isoformat()}")
        ids = [row["student_id"] for row in response.data["results"]]
        self.assertEqual(ids, [TEST_STUDENT_1])
        response = self.client.get(f"/api/teacher/students/?status=NOT_MARKED&date={self.today.isoformat()}")
        self.assertEqual([row["student_id"] for row in response.data["results"]], [TEST_STUDENT_2])


class PercentageTests(Base):
    def test_percentage_ignores_unmarked_days(self):
        # Two marked days and one unmarked day in the test student's history.
        for offset, status_value in [(2, "PRESENT"), (1, "ABSENT")]:
            Attendance.objects.create(
                student=self.s1, teacher=self.teacher, school_class=self.class_a,
                attendance_date=self.today - timedelta(days=offset), status=status_value,
            )
        self.login(TEST_STUDENT_1)
        response = self.client.get("/api/student/attendance/summary/")
        self.assertEqual(response.data["total_working_days"], 2)
        self.assertEqual(response.data["total_present_days"], 1)
        self.assertEqual(response.data["total_absent_days"], 1)
        self.assertEqual(response.data["attendance_percentage"], 50.0)

    def test_percentage_is_zero_without_marked_days(self):
        self.login(TEST_STUDENT_2)
        self.assertEqual(self.client.get("/api/student/attendance/summary/").data["attendance_percentage"], 0.0)


class NotificationTests(Base):
    def test_absent_mark_creates_notification_for_that_student_only(self):
        self.login(TEST_TEACHER)
        self.submit([{"student_id": self.s1.pk, "status": "ABSENT"}, {"student_id": self.s2.pk, "status": "PRESENT"}])
        self.assertEqual(Notification.objects.filter(student=self.s1, notification_type="ABSENT").count(), 1)
        self.assertEqual(Notification.objects.filter(student=self.s2).count(), 0)

    def test_present_mark_does_not_notify(self):
        self.login(TEST_TEACHER)
        self.submit([{"student_id": self.s1.pk, "status": "PRESENT"}])
        self.assertEqual(Notification.objects.count(), 0)

    def test_student_sees_only_own_notifications(self):
        Notification.objects.create(student=self.s2, title="x", message="other", notification_type="ABSENT")
        self.login(TEST_STUDENT_1)
        response = self.client.get("/api/notifications/")
        self.assertEqual(response.data["count"], 0)

    def test_student_can_mark_own_notification_read(self):
        n = Notification.objects.create(student=self.s1, title="x", message="m", notification_type="ABSENT")
        self.login(TEST_STUDENT_1)
        response = self.client.patch(f"/api/notifications/{n.pk}/read/")
        self.assertEqual(response.status_code, 200)
        n.refresh_from_db()
        self.assertTrue(n.is_read)

    def test_student_cannot_mark_another_students_notification(self):
        n = Notification.objects.create(student=self.s2, title="x", message="m", notification_type="ABSENT")
        self.login(TEST_STUDENT_1)
        self.assertEqual(self.client.patch(f"/api/notifications/{n.pk}/read/").status_code, 404)


class CorrectionTests(Base):
    def setUp(self):
        super().setUp()
        self.login(TEST_TEACHER)
        self.submit([{"student_id": self.s1.pk, "status": "PRESENT"}])
        self.record = Attendance.objects.get(student=self.s1, attendance_date=self.today)

    def test_correction_is_audited_and_notifies_on_present_to_absent(self):
        response = self.client.patch(
            f"/api/teacher/attendance/{self.record.pk}/",
            {"status": "ABSENT", "reason": "Marked by mistake, student was in class."},
            format="json",
        )
        self.assertEqual(response.status_code, 200, response.content)
        audit = AttendanceAudit.objects.get(attendance=self.record)
        self.assertEqual((audit.previous_status, audit.new_status), ("PRESENT", "ABSENT"))
        self.assertEqual(audit.updated_by, self.teacher.user)
        self.assertEqual(Notification.objects.filter(student=self.s1, notification_type="ABSENT").count(), 1)

    def test_correction_requires_reason(self):
        response = self.client.patch(
            f"/api/teacher/attendance/{self.record.pk}/", {"status": "ABSENT", "reason": ""}, format="json"
        )
        self.assertEqual(response.status_code, 400)
        self.assertEqual(AttendanceAudit.objects.count(), 0)

    def test_absent_to_present_correction_sends_correction_notice(self):
        self.client.patch(
            f"/api/teacher/attendance/{self.record.pk}/",
            {"status": "ABSENT", "reason": "Initial mark was wrong."},
            format="json",
        )
        self.client.patch(
            f"/api/teacher/attendance/{self.record.pk}/",
            {"status": "PRESENT", "reason": "Student confirmed presence."},
            format="json",
        )
        self.assertTrue(Notification.objects.filter(student=self.s1, notification_type="CORRECTION").exists())
        self.assertEqual(AttendanceAudit.objects.filter(attendance=self.record).count(), 2)

    def test_student_cannot_correct_attendance(self):
        self.client.credentials()
        self.login(TEST_STUDENT_1)
        response = self.client.patch(
            f"/api/teacher/attendance/{self.record.pk}/",
            {"status": "ABSENT", "reason": "I want to change this."},
            format="json",
        )
        self.assertEqual(response.status_code, 403)


class LiveAndDashboardTests(Base):
    def test_live_status_reports_not_marked(self):
        self.login(TEST_TEACHER)
        self.submit([{"student_id": self.s1.pk, "status": "PRESENT"}])
        response = self.client.get(f"/api/teacher/attendance/live/?class_id={self.class_a.pk}")
        statuses = {row["student_code"]: row["status"] for row in response.data["students"]}
        self.assertEqual(statuses, {TEST_STUDENT_1: "PRESENT", TEST_STUDENT_2: "NOT_MARKED"})

    def test_teacher_dashboard_counts(self):
        self.login(TEST_TEACHER)
        self.submit([
            {"student_id": self.s1.pk, "status": "PRESENT"},
            {"student_id": self.s2.pk, "status": "ABSENT"},
        ])
        data = self.client.get("/api/teacher/dashboard/").data
        self.assertEqual(data["total_students"], 2)
        self.assertEqual(data["present_today"], 1)
        self.assertEqual(data["absent_today"], 1)
        self.assertEqual(data["today_status"], "Submitted")
