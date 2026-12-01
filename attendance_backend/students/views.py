import calendar
from datetime import date

from django.utils import timezone
from rest_framework import generics, status
from rest_framework.exceptions import NotFound, ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.permissions import IsStudent, PasswordChangeNotRequired
from attendance.models import Attendance, AttendanceStatus
from attendance.serializers import AttendanceSerializer
from attendance.services import summary_for_students
from config.pagination import StandardPagination
from notifications.models import Notification
from teachers.permissions import assigned_class_ids, get_teacher

from .models import Student
from .serializers import StudentListSerializer, StudentProfileSerializer, StudentWriteSerializer
from .services import create_student_with_account, deactivate_student


class StudentBaseView(APIView):
    """All student self-service endpoints. Students see only their own record."""

    permission_classes = [IsAuthenticated, PasswordChangeNotRequired, IsStudent]

    def get_student(self):
        profile = getattr(self.request.user, "student_profile", None)
        if profile is None:
            raise NotFound("Student profile not found.")
        return profile


class StudentDashboardView(StudentBaseView):
    def get(self, request):
        student = self.get_student()
        today = timezone.localdate()
        today_record = Attendance.objects.filter(student=student, attendance_date=today).first()
        return Response(
            {
                "profile": StudentProfileSerializer(student).data,
                "summary": summary_for_students([student.pk]).get(student.pk, {}),
                "today": {
                    "date": today.isoformat(),
                    "status": today_record.status if today_record else "NOT_MARKED",
                },
                "unread_notifications": Notification.objects.filter(student=student, is_read=False).count(),
            }
        )


class StudentProfileView(StudentBaseView):
    def get(self, request):
        return Response(StudentProfileSerializer(self.get_student()).data)


class StudentAttendanceListView(StudentBaseView):
    def get(self, request):
        student = self.get_student()
        qs = Attendance.objects.select_related("teacher", "school_class").filter(student=student)
        date_from = request.query_params.get("date_from")
        date_to = request.query_params.get("date_to")
        status_value = request.query_params.get("status", "").upper()
        try:
            if date_from:
                qs = qs.filter(attendance_date__gte=date.fromisoformat(date_from))
            if date_to:
                qs = qs.filter(attendance_date__lte=date.fromisoformat(date_to))
        except ValueError:
            raise ValidationError({"date": "Use the YYYY-MM-DD format."})
        if status_value in (AttendanceStatus.PRESENT, AttendanceStatus.ABSENT):
            qs = qs.filter(status=status_value)
        qs = qs.order_by("-attendance_date")

        paginator = StandardPagination()
        page = paginator.paginate_queryset(qs, request, view=self)
        return paginator.get_paginated_response(AttendanceSerializer(page, many=True).data)


class StudentAttendanceSummaryView(StudentBaseView):
    def get(self, request):
        student = self.get_student()
        return Response(summary_for_students([student.pk]).get(student.pk, {}))


class StudentMonthlyAttendanceView(StudentBaseView):
    def get(self, request):
        student = self.get_student()
        today = timezone.localdate()
        try:
            year = int(request.query_params.get("year", today.year))
            month = int(request.query_params.get("month", today.month))
            if not 1 <= month <= 12:
                raise ValueError
        except ValueError:
            raise ValidationError({"month": "Provide a valid year and month (1-12)."})
        last_day = calendar.monthrange(year, month)[1]
        records = Attendance.objects.select_related("teacher").filter(
            student=student,
            attendance_date__gte=date(year, month, 1),
            attendance_date__lte=date(year, month, last_day),
        ).order_by("attendance_date")
        present = records.filter(status=AttendanceStatus.PRESENT).count()
        absent = records.filter(status=AttendanceStatus.ABSENT).count()
        marked = present + absent
        # Imported here: the leaves app imports this module's StudentBaseView.
        from leaves.models import LeaveRequest, LeaveStatus
        from leaves.serializers import LeaveRequestSerializer

        leaves = LeaveRequest.objects.select_related("student", "school_class", "reviewed_by").filter(
            student=student,
            start_date__lte=date(year, month, last_day),
            end_date__gte=date(year, month, 1),
        ).exclude(status=LeaveStatus.CANCELLED).order_by("start_date")
        return Response(
            {
                "year": year,
                "month": month,
                "present": present,
                "absent": absent,
                "marked": marked,
                "attendance_percentage": round(present / marked * 100, 2) if marked else 0.0,
                "records": AttendanceSerializer(records, many=True).data,
                "leaves": LeaveRequestSerializer(leaves, many=True).data,
            }
        )


class StudentTodayAttendanceView(StudentBaseView):
    def get(self, request):
        student = self.get_student()
        today = timezone.localdate()
        record = Attendance.objects.select_related("teacher").filter(student=student, attendance_date=today).first()
        return Response(
            {
                "date": today.isoformat(),
                "status": record.status if record else "NOT_MARKED",
                "teacher_name": record.teacher.full_name if record else None,
                "remarks": record.remarks if record else "",
            }
        )


class StudentManagementBaseView(APIView):
    """Teacher-only management of students in the teacher's assigned classes."""

    permission_classes = [IsAuthenticated, PasswordChangeNotRequired]

    def get_teacher(self):
        teacher = get_teacher(self.request.user)
        if teacher is None:
            from rest_framework.exceptions import PermissionDenied

            raise PermissionDenied("Only teachers can manage students.")
        return teacher

    def scoped_students(self):
        return Student.objects.select_related("school_class").filter(
            school_class_id__in=assigned_class_ids(self.get_teacher())
        )


class StudentListCreateView(StudentManagementBaseView, generics.GenericAPIView):
    def get(self, request):
        qs = self.scoped_students()
        search = request.query_params.get("search", "").strip()
        class_id = request.query_params.get("class_id")
        if search:
            from django.db.models import Q

            qs = qs.filter(Q(student_id__icontains=search) | Q(full_name__icontains=search))
        if class_id:
            qs = qs.filter(school_class_id=class_id)
        qs = qs.order_by("student_id")
        paginator = StandardPagination()
        page = paginator.paginate_queryset(qs, request, view=self)
        return paginator.get_paginated_response(StudentListSerializer(page, many=True).data)

    def post(self, request):
        serializer = StudentWriteSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        student = create_student_with_account(**serializer.validated_data)
        return Response(StudentWriteSerializer(student, context={"request": request}).data, status=status.HTTP_201_CREATED)


class StudentDetailView(StudentManagementBaseView):
    def get_object(self, pk):
        student = self.scoped_students().filter(pk=pk).first()
        if student is None:
            raise NotFound("Student not found.")  # 404 hides whether the ID exists elsewhere (IDOR-safe)
        return student

    def get(self, request, pk):
        student = self.get_object(pk)
        return Response(StudentWriteSerializer(student, context={"request": request}).data)

    def put(self, request, pk):
        student = self.get_object(pk)
        serializer = StudentWriteSerializer(student, data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)

    def delete(self, request, pk):
        student = self.get_object(pk)
        deactivate_student(student)
        return Response(status=status.HTTP_204_NO_CONTENT)
