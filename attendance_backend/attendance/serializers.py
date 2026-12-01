from rest_framework import serializers

from .models import Attendance


class AttendanceSerializer(serializers.ModelSerializer):
    student_id = serializers.CharField(source="student.student_id", read_only=True)
    student_name = serializers.CharField(source="student.full_name", read_only=True)
    class_name = serializers.CharField(source="school_class.class_name", read_only=True)
    section = serializers.CharField(source="school_class.section", read_only=True)
    teacher_name = serializers.CharField(source="teacher.full_name", read_only=True)
    day = serializers.SerializerMethodField()

    class Meta:
        model = Attendance
        fields = [
            "id", "student", "student_id", "student_name", "class_name", "section",
            "attendance_date", "day", "status", "remarks", "teacher_name",
            "created_at", "updated_at",
        ]
        read_only_fields = fields

    def get_day(self, obj):
        return obj.attendance_date.strftime("%A")


class LiveStudentSerializer(serializers.Serializer):
    student_id = serializers.IntegerField()
    student_code = serializers.CharField()
    full_name = serializers.CharField()
    status = serializers.CharField()
