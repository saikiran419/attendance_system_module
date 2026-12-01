from django.db.models import Count, Exists, OuterRef, Q, Subquery
from django.utils import timezone
from rest_framework import generics, status
from rest_framework.exceptions import NotFound, ValidationError
from rest_framework.permissions import IsAuthenticated, IsAdminUser
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.permissions import PasswordChangeNotRequired
from attendance.models import Attendance, AttendanceStatus
from attendance.serializers import AttendanceSerializer, LiveStudentSerializer
from attendance.services import (
    correct_attendance,
    live_status,
    submit_attendance,
    summary_for_students,
)
from students.models import Student
from students.serializers import StudentListSerializer

from .models import SchoolClass
from .permissions import IsAssignedTeacher, assigned_class_ids, get_teacher
from .serializers import AttendanceSubmitSerializer, SchoolClassSerializer, TeacherCreateSerializer


class TeacherManagementView(APIView):
    permission_classes = [IsAuthenticated, IsAdminUser]

    def post(self, request):
        serializer = TeacherCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        teacher = serializer.save()
        return Response(
            {
                "id": teacher.pk,
                "username": teacher.user.username,
                "teacher_id": teacher.teacher_id,
                "full_name": teacher.full_name,
                "must_change_password": teacher.user.must_change_password,
            },
            status=status.HTTP_201_CREATED,
        )


class TeacherBaseView(APIView):
    permission_classes = [IsAuthenticated, PasswordChangeNotRequired, IsAssignedTeacher]

    def get_teacher(self):
        return get_teacher(self.request.user)

    def class_ids(self):
        return assigned_class_ids(self.get_teacher())

    def parse_date(self, value, default=None):
        if not value:
            return default
        try:
            from datetime import date

            return date.fromisoformat(value)
        except ValueError:
            raise ValidationError({"date": "Use the YYYY-MM-DD format."})


class TeacherDashboardView(TeacherBaseView):
    def get(self, request):
        teacher = self.get_teacher()
        today = timezone.localdate()
        class_ids = list(self.class_ids())
        students = Student.objects.filter(school_class_id__in=class_ids, is_active=True)
        today_qs = Attendance.objects.filter(school_class_id__in=class_ids, attendance_date=today)
        present_today = today_qs.filter(status=AttendanceStatus.PRESENT).count()
        absent_today = today_qs.filter(status=AttendanceStatus.ABSENT).count()
        total_students = students.count()
        marked_today = present_today + absent_today

        all_time = Attendance.objects.filter(school_class_id__in=class_ids)
        all_present = all_time.filter(status=AttendanceStatus.PRESENT).count()
        all_marked = all_time.count()

        classes = (
            SchoolClass.objects.filter(id__in=class_ids)
            .annotate(
                student_count=Count("students", filter=Q(students__is_active=True), distinct=True),
                marked_today=Count(
                    "attendance_records",
                    filter=Q(attendance_records__attendance_date=today),
                    distinct=True,
                ),
            )
            .order_by("class_name", "section")
        )
        class_rows = [
            {
                "id": c.id,
                "class_name": c.class_name,
                "section": c.section,
                "student_count": c.student_count,
                "marked_today": c.marked_today,
                "submitted_today": c.marked_today > 0,
            }
            for c in classes
        ]

        return Response(
            {
                "date": today.isoformat(),
                "total_students": total_students,
                "present_today": present_today,
                "absent_today": absent_today,
                "not_marked_today": max(total_students - marked_today, 0),
                "attendance_percentage": round(all_present / all_marked * 100, 2) if all_marked else 0.0,
                "today_status": "Submitted" if marked_today else "Pending",
                "classes": class_rows,
                "teacher": teacher.full_name,
            }
        )


class TeacherClassListView(TeacherBaseView):
    def get(self, request):
        classes = (
            SchoolClass.objects.filter(id__in=self.class_ids())
            .annotate(student_count=Count("students", filter=Q(students__is_active=True)))
            .order_by("class_name", "section")
        )
        return Response(SchoolClassSerializer(classes, many=True).data)


class TeacherStudentListView(generics.ListAPIView, TeacherBaseView):
    serializer_class = StudentListSerializer
    http_method_names = ["get", "head", "options"]

    def get_queryset(self):
        request = self.request
        target_date = self.parse_date(request.query_params.get("date"), timezone.localdate())
        status_filter = request.query_params.get("status", "").upper()
        search = request.query_params.get("search", "").strip()
        class_id = request.query_params.get("class_id")
        section = request.query_params.get("section", "").strip()

        qs = Student.objects.select_related("school_class").filter(
            school_class_id__in=self.class_ids(), is_active=True
        )
        if class_id:
            qs = qs.filter(school_class_id=class_id)
        if section:
            qs = qs.filter(school_class__section__iexact=section)
        if search:
            qs = qs.filter(Q(student_id__icontains=search) | Q(full_name__icontains=search))

        today_status = Attendance.objects.filter(
            student=OuterRef("pk"), attendance_date=target_date
        ).values("status")[:1]
        qs = qs.annotate(attendance_status=Subquery(today_status))

        if status_filter == "NOT_MARKED":
            qs = qs.filter(attendance_status__isnull=True)
        elif status_filter in (AttendanceStatus.PRESENT, AttendanceStatus.ABSENT):
            qs = qs.filter(attendance_status=status_filter)
        elif status_filter:
            raise ValidationError({"status": "Use PRESENT, ABSENT or NOT_MARKED."})
        return qs.order_by("school_class__class_name", "school_class__section", "student_id")

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context["date"] = self.parse_date(self.request.query_params.get("date"), timezone.localdate())
        return context

    def get(self, request, *args, **kwargs):
        return self.list(request, *args, **kwargs)


class TeacherStudentDetailView(TeacherBaseView):
    def get(self, request, pk):
        student = (
            Student.objects.select_related("school_class", "user")
            .filter(pk=pk, school_class_id__in=self.class_ids())
            .first()
        )
        if student is None:
            # 404 rather than 403 so teachers cannot probe for other students' IDs.
            raise NotFound("Student not found.")
        summary = summary_for_students([student.pk]).get(student.pk, {})
        return Response(
            {
                "id": student.pk,
                "student_id": student.student_id,
                "full_name": student.full_name,
                "email": student.email,
                "mobile_number": student.mobile_number,
                "class_name": student.school_class.class_name,
                "section": student.school_class.section,
                "roll_number": student.roll_number,
                "is_active": student.is_active,
                "attendance_summary": summary,
            }
        )


class TeacherAttendanceListView(TeacherBaseView):
    def get(self, request):
        qs = Attendance.objects.select_related("student", "school_class", "teacher").filter(
            school_class_id__in=self.class_ids()
        )
        class_id = request.query_params.get("class_id")
        student_id = request.query_params.get("student_id")
        status_value = request.query_params.get("status", "").upper()
        date_from = self.parse_date(request.query_params.get("date_from"))
        date_to = self.parse_date(request.query_params.get("date_to"))
        if class_id:
            qs = qs.filter(school_class_id=class_id)
        if student_id:
            qs = qs.filter(student_id=student_id)
        if status_value in (AttendanceStatus.PRESENT, AttendanceStatus.ABSENT):
            qs = qs.filter(status=status_value)
        if date_from:
            qs = qs.filter(attendance_date__gte=date_from)
        if date_to:
            qs = qs.filter(attendance_date__lte=date_to)
        qs = qs.order_by("-attendance_date", "student__student_id")

        from config.pagination import StandardPagination

        paginator = StandardPagination()
        page = paginator.paginate_queryset(qs, request, view=self)
        return paginator.get_paginated_response(AttendanceSerializer(page, many=True).data)


class TeacherAttendanceSubmitView(TeacherBaseView):
    def post(self, request):
        serializer = AttendanceSubmitSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        result = submit_attendance(
            teacher=self.get_teacher(),
            school_class_id=data["school_class_id"],
            attendance_date=data["attendance_date"],
            records=data["records"],
        )
        return Response(result, status=status.HTTP_201_CREATED)


class TeacherAttendanceCorrectionView(TeacherBaseView):
    def patch(self, request, pk):
        attendance = (
            Attendance.objects.select_related("student", "school_class")
            .filter(pk=pk, school_class_id__in=self.class_ids())
            .first()
        )
        if attendance is None:
            raise NotFound("Attendance record not found.")

        new_status = str(request.data.get("status", "")).upper()
        reason = str(request.data.get("reason", "")).strip()
        remarks = request.data.get("remarks")
        if new_status not in (AttendanceStatus.PRESENT, AttendanceStatus.ABSENT):
            raise ValidationError({"status": "Use PRESENT or ABSENT."})
        if len(reason) < 5:
            raise ValidationError({"reason": "A correction reason of at least 5 characters is required."})

        updated = correct_attendance(
            teacher=self.get_teacher(),
            attendance=attendance,
            new_status=new_status,
            reason=reason,
            remarks=remarks,
        )
        return Response(AttendanceSerializer(updated).data)


class TeacherAttendanceSummaryView(TeacherBaseView):
    def get(self, request):
        class_ids = list(self.class_ids())
        class_id = request.query_params.get("class_id")
        if class_id:
            if int(class_id) not in class_ids:
                raise NotFound("Class not found.")
            class_ids = [int(class_id)]
        qs = Attendance.objects.filter(school_class_id__in=class_ids)
        date_from = self.parse_date(request.query_params.get("date_from"))
        date_to = self.parse_date(request.query_params.get("date_to"))
        if date_from:
            qs = qs.filter(attendance_date__gte=date_from)
        if date_to:
            qs = qs.filter(attendance_date__lte=date_to)

        rows = qs.values("school_class_id", "school_class__class_name", "school_class__section").annotate(
            present=Count("id", filter=Q(status=AttendanceStatus.PRESENT)),
            absent=Count("id", filter=Q(status=AttendanceStatus.ABSENT)),
        )
        result = []
        for row in rows:
            marked = row["present"] + row["absent"]
            result.append(
                {
                    "class_id": row["school_class_id"],
                    "class_name": row["school_class__class_name"],
                    "section": row["school_class__section"],
                    "present": row["present"],
                    "absent": row["absent"],
                    "marked": marked,
                    "attendance_percentage": round(row["present"] / marked * 100, 2) if marked else 0.0,
                }
            )
        return Response(result)


class TeacherLiveAttendanceView(TeacherBaseView):
    def get(self, request):
        class_id = request.query_params.get("class_id")
        if not class_id or not str(class_id).isdigit():
            raise ValidationError({"class_id": "class_id is required."})
        if int(class_id) not in set(self.class_ids()):
            raise NotFound("Class not found.")
        target_date = self.parse_date(request.query_params.get("date"), timezone.localdate())
        rows = live_status(int(class_id), target_date)
        return Response({"date": target_date.isoformat(), "students": LiveStudentSerializer(rows, many=True).data})
