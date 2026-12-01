import csv
from datetime import date
from io import BytesIO

from django.db.models import Count, Q
from django.http import HttpResponse
from rest_framework.exceptions import NotFound, ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView

from accounts.permissions import PasswordChangeNotRequired
from attendance.models import Attendance, AttendanceStatus
from students.models import Student
from teachers.permissions import IsAssignedTeacher, assigned_class_ids, get_teacher

REPORT_TYPES = ("daily", "monthly", "student", "class")
FORMATS = ("csv", "xlsx")


def _parse(value, field):
    try:
        return date.fromisoformat(value) if value else None
    except ValueError:
        raise ValidationError({field: "Use the YYYY-MM-DD format."})


class AttendanceReportExportView(APIView):
    """
    GET /api/teacher/reports/export/?type=daily|monthly|student|class&format=csv|xlsx
        &class_id=&date_from=&date_to=
    Teacher-scoped: only the teacher's assigned classes can appear in a report.
    """

    permission_classes = [IsAuthenticated, PasswordChangeNotRequired, IsAssignedTeacher]

    def get(self, request):
        report_type = request.query_params.get("type", "daily")
        fmt = request.query_params.get("format", "csv").lower()
        if report_type not in REPORT_TYPES:
            raise ValidationError({"type": f"Use one of {', '.join(REPORT_TYPES)}."})
        if fmt not in FORMATS:
            raise ValidationError({"format": "Use csv or xlsx."})

        class_ids = list(assigned_class_ids(get_teacher(request.user)))
        class_id = request.query_params.get("class_id")
        if class_id:
            if not str(class_id).isdigit() or int(class_id) not in class_ids:
                raise NotFound("Class not found.")
            class_ids = [int(class_id)]

        date_from = _parse(request.query_params.get("date_from"), "date_from")
        date_to = _parse(request.query_params.get("date_to"), "date_to")

        headers, rows = self._build(report_type, class_ids, date_from, date_to)
        filename = f"attendance_{report_type}"
        if fmt == "csv":
            return self._csv(headers, rows, filename)
        return self._xlsx(headers, rows, filename)

    def _build(self, report_type, class_ids, date_from, date_to):
        qs = Attendance.objects.select_related("student", "school_class").filter(school_class_id__in=class_ids)
        if date_from:
            qs = qs.filter(attendance_date__gte=date_from)
        if date_to:
            qs = qs.filter(attendance_date__lte=date_to)

        if report_type == "daily":
            headers = ["Date", "Class", "Section", "Student ID", "Student Name", "Status", "Remarks"]
            rows = [
                [a.attendance_date.isoformat(), a.school_class.class_name, a.school_class.section,
                 a.student.student_id, a.student.full_name, a.status, a.remarks]
                for a in qs.order_by("attendance_date", "school_class__class_name", "student__student_id")
            ]
            return headers, rows

        if report_type == "monthly":
            headers = ["Month", "Class", "Section", "Present", "Absent", "Marked", "Attendance %"]
            agg = (
                qs.annotate(month=models_trunc_month())
                .values("month", "school_class__class_name", "school_class__section")
                .annotate(
                    present=Count("id", filter=Q(status=AttendanceStatus.PRESENT)),
                    absent=Count("id", filter=Q(status=AttendanceStatus.ABSENT)),
                )
                .order_by("month", "school_class__class_name")
            )
            rows = []
            for r in agg:
                marked = r["present"] + r["absent"]
                rows.append([
                    r["month"].strftime("%Y-%m"), r["school_class__class_name"], r["school_class__section"],
                    r["present"], r["absent"], marked,
                    round(r["present"] / marked * 100, 2) if marked else 0.0,
                ])
            return headers, rows

        if report_type == "student":
            headers = ["Student ID", "Student Name", "Class", "Section", "Present", "Absent", "Marked", "Attendance %"]
            students = Student.objects.select_related("school_class").filter(school_class_id__in=class_ids)
            agg = {
                r["student_id"]: r
                for r in qs.values("student_id").annotate(
                    present=Count("id", filter=Q(status=AttendanceStatus.PRESENT)),
                    absent=Count("id", filter=Q(status=AttendanceStatus.ABSENT)),
                )
            }
            rows = []
            for s in students.order_by("school_class__class_name", "student_id"):
                r = agg.get(s.pk, {"present": 0, "absent": 0})
                marked = r["present"] + r["absent"]
                rows.append([
                    s.student_id, s.full_name, s.school_class.class_name, s.school_class.section,
                    r["present"], r["absent"], marked,
                    round(r["present"] / marked * 100, 2) if marked else 0.0,
                ])
            return headers, rows

        # class-wise
        headers = ["Class", "Section", "Present", "Absent", "Marked", "Attendance %"]
        agg = (
            qs.values("school_class__class_name", "school_class__section")
            .annotate(
                present=Count("id", filter=Q(status=AttendanceStatus.PRESENT)),
                absent=Count("id", filter=Q(status=AttendanceStatus.ABSENT)),
            )
            .order_by("school_class__class_name", "school_class__section")
        )
        rows = []
        for r in agg:
            marked = r["present"] + r["absent"]
            rows.append([
                r["school_class__class_name"], r["school_class__section"],
                r["present"], r["absent"], marked,
                round(r["present"] / marked * 100, 2) if marked else 0.0,
            ])
        return headers, rows

    def _csv(self, headers, rows, filename):
        response = HttpResponse(content_type="text/csv")
        response["Content-Disposition"] = f'attachment; filename="{filename}.csv"'
        writer = csv.writer(response)
        writer.writerow(headers)
        writer.writerows(rows)
        return response

    def _xlsx(self, headers, rows, filename):
        from openpyxl import Workbook
        from openpyxl.styles import Font

        wb = Workbook()
        ws = wb.active
        ws.title = "Report"
        ws.append(headers)
        for cell in ws[1]:
            cell.font = Font(bold=True)
        for row in rows:
            ws.append(row)
        for column in ws.columns:
            width = max(len(str(cell.value or "")) for cell in column) + 2
            ws.column_dimensions[column[0].column_letter].width = min(width, 40)
        buffer = BytesIO()
        wb.save(buffer)
        response = HttpResponse(
            buffer.getvalue(),
            content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )
        response["Content-Disposition"] = f'attachment; filename="{filename}.xlsx"'
        return response


def models_trunc_month():
    from django.db.models.functions import TruncMonth

    return TruncMonth("attendance_date")
