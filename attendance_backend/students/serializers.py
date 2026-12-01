from rest_framework import serializers

from teachers.models import SchoolClass, TeacherClass

from .models import Student


class StudentProfileSerializer(serializers.ModelSerializer):
    class_name = serializers.CharField(read_only=True)
    section = serializers.CharField(read_only=True)

    class Meta:
        model = Student
        fields = [
            "id", "student_id", "full_name", "email", "mobile_number",
            "class_name", "section", "roll_number", "profile_picture",
        ]
        read_only_fields = fields


class StudentListSerializer(serializers.ModelSerializer):
    class_id = serializers.IntegerField(source="school_class_id", read_only=True)
    class_name = serializers.CharField(source="school_class.class_name", read_only=True)
    section = serializers.CharField(source="school_class.section", read_only=True)
    attendance_status = serializers.SerializerMethodField()

    class Meta:
        model = Student
        fields = [
            "id", "student_id", "full_name", "class_id", "class_name", "section",
            "mobile_number", "attendance_status",
        ]
        read_only_fields = fields

    def get_attendance_status(self, obj):
        # Annotated by the view as `attendance_status` (Subquery); None means Not Marked.
        return getattr(obj, "attendance_status", None) or "NOT_MARKED"


class StudentWriteSerializer(serializers.ModelSerializer):
    school_class_id = serializers.PrimaryKeyRelatedField(
        queryset=SchoolClass.objects.all(), source="school_class", write_only=True
    )
    password = serializers.CharField(
        write_only=True,
        required=False,
        trim_whitespace=False,
        min_length=8,
    )

    class Meta:
        model = Student
        fields = [
            "id", "student_id", "full_name", "email", "mobile_number",
            "school_class_id", "roll_number", "profile_picture", "is_active", "password",
        ]
        read_only_fields = ["id"]
        extra_kwargs = {"student_id": {"validators": []}}

    def validate_student_id(self, value):
        value = value.strip().upper()
        if not value:
            raise serializers.ValidationError("Student ID is required.")
        return value

    def validate_school_class_id(self, school_class):
        request = self.context.get("request")
        teacher = getattr(getattr(request, "user", None), "teacher_profile", None)
        if teacher is None:
            raise serializers.ValidationError("Only teachers can assign students.")
        if not TeacherClass.objects.filter(teacher=teacher, school_class=school_class).exists():
            raise serializers.ValidationError("You are not assigned to this class.")
        return school_class

    def validate(self, attrs):
        if self.instance is None and "student_id" not in attrs:
            raise serializers.ValidationError({"student_id": "Student ID is required."})
        if self.instance is None and "password" not in attrs:
            raise serializers.ValidationError({"password": "Password is required."})
        return attrs

    def update(self, instance, validated_data):
        validated_data.pop("student_id", None)  # Student ID is immutable once issued.
        return super().update(instance, validated_data)
