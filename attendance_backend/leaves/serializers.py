from rest_framework import serializers

from .models import LeaveRequest, LeaveStatus


class LeaveRequestSerializer(serializers.ModelSerializer):
    student_code = serializers.CharField(source="student.student_id", read_only=True)
    student_name = serializers.CharField(source="student.full_name", read_only=True)
    class_label = serializers.SerializerMethodField()
    reviewed_by_name = serializers.CharField(source="reviewed_by.full_name", read_only=True, default=None)
    days = serializers.IntegerField(read_only=True)

    class Meta:
        model = LeaveRequest
        fields = [
            "id", "student", "student_code", "student_name", "class_label",
            "start_date", "end_date", "days", "reason", "status",
            "review_note", "reviewed_by_name", "reviewed_at", "created_at",
        ]
        read_only_fields = fields

    def get_class_label(self, obj):
        return f"{obj.school_class.class_name}-{obj.school_class.section}"


class LeaveApplySerializer(serializers.Serializer):
    start_date = serializers.DateField()
    end_date = serializers.DateField()
    reason = serializers.CharField(max_length=500, trim_whitespace=True)


class LeaveReviewSerializer(serializers.Serializer):
    note = serializers.CharField(max_length=255, required=False, allow_blank=True, default="")


STATUS_FILTERS = {choice for choice, _ in LeaveStatus.choices}
