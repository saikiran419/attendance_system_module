from rest_framework import status
from rest_framework.response import Response

from config.pagination import StandardPagination
from students.views import StudentBaseView
from teachers.views import TeacherBaseView

from .models import LeaveRequest, LeaveStatus
from .serializers import STATUS_FILTERS, LeaveApplySerializer, LeaveRequestSerializer, LeaveReviewSerializer
from .services import apply_for_leave, cancel_leave, review_leave


def _paginated(view, request, qs):
    status_value = request.query_params.get("status", "").upper()
    if status_value in STATUS_FILTERS:
        qs = qs.filter(status=status_value)
    paginator = StandardPagination()
    page = paginator.paginate_queryset(qs, request, view=view)
    return paginator.get_paginated_response(LeaveRequestSerializer(page, many=True).data)


BASE_QS = LeaveRequest.objects.select_related("student", "school_class", "reviewed_by")


# ---- Student: /api/student/leaves/ ----

class StudentLeaveListCreateView(StudentBaseView):
    def get(self, request):
        return _paginated(self, request, BASE_QS.filter(student=self.get_student()))

    def post(self, request):
        serializer = LeaveApplySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        leave = apply_for_leave(self.get_student(), **serializer.validated_data)
        return Response(LeaveRequestSerializer(leave).data, status=status.HTTP_201_CREATED)


class StudentLeaveCancelView(StudentBaseView):
    def post(self, request, pk):
        leave = cancel_leave(self.get_student(), pk)
        return Response(LeaveRequestSerializer(leave).data)


# ---- Teacher: /api/teacher/leaves/ ----

class TeacherLeaveListView(TeacherBaseView):
    def get(self, request):
        qs = BASE_QS.filter(school_class_id__in=self.class_ids())
        class_id = request.query_params.get("class_id")
        if class_id and class_id.isdigit():
            qs = qs.filter(school_class_id=int(class_id))
        return _paginated(self, request, qs)


class TeacherLeavePendingCountView(TeacherBaseView):
    def get(self, request):
        count = LeaveRequest.objects.filter(
            school_class_id__in=self.class_ids(), status=LeaveStatus.PENDING
        ).count()
        return Response({"pending_count": count})


class TeacherLeaveReviewView(TeacherBaseView):
    approve = True

    def post(self, request, pk):
        serializer = LeaveReviewSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        leave = review_leave(self.get_teacher(), pk, approve=self.approve, note=serializer.validated_data["note"])
        return Response(LeaveRequestSerializer(leave).data)
