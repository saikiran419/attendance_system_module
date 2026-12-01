from rest_framework import serializers
from django.contrib.auth.password_validation import validate_password

from accounts.models import User

from .models import SchoolClass, Teacher, TeacherClass


class TeacherProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = Teacher
        fields = ["id", "teacher_id", "full_name", "email", "mobile_number"]
        read_only_fields = fields


class TeacherCreateSerializer(serializers.Serializer):
    username = serializers.CharField(max_length=150)
    password = serializers.CharField(write_only=True, trim_whitespace=False, min_length=8)
    teacher_id = serializers.CharField(max_length=20)
    full_name = serializers.CharField(max_length=150)
    email = serializers.EmailField(required=False, allow_blank=True, default="")
    mobile_number = serializers.CharField(required=False, allow_blank=True, max_length=15)
    class_ids = serializers.PrimaryKeyRelatedField(
        many=True, queryset=SchoolClass.objects.all(), required=False, default=[]
    )

    def validate_username(self, value):
        value = value.strip()
        if not value:
            raise serializers.ValidationError("Username is required.")
        if User.objects.filter(username=value).exists():
            raise serializers.ValidationError("This username is already in use.")
        return value

    def validate_teacher_id(self, value):
        value = value.strip()
        if not value:
            raise serializers.ValidationError("Teacher ID is required.")
        if Teacher.objects.filter(teacher_id=value).exists():
            raise serializers.ValidationError("This Teacher ID is already in use.")
        return value

    def validate_password(self, value):
        validate_password(value)
        return value

    def create(self, validated_data):
        class_ids = validated_data.pop("class_ids", [])
        password = validated_data.pop("password")
        user = User.objects.create_user(
            username=validated_data.pop("username"),
            password=password,
            role=User.Role.TEACHER,
            must_change_password=True,
            email=validated_data.get("email", ""),
            first_name=validated_data["full_name"][:150],
        )
        teacher = Teacher.objects.create(user=user, **validated_data)
        for school_class in class_ids:
            TeacherClass.objects.create(teacher=teacher, school_class=school_class)
        return teacher


class SchoolClassSerializer(serializers.ModelSerializer):
    student_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = SchoolClass
        fields = ["id", "class_name", "section", "academic_year", "student_count"]
        read_only_fields = fields


class AttendanceSubmitRecordSerializer(serializers.Serializer):
    student_id = serializers.IntegerField(min_value=1)
    status = serializers.ChoiceField(choices=["PRESENT", "ABSENT"])
    remarks = serializers.CharField(max_length=255, required=False, allow_blank=True, default="")


class AttendanceSubmitSerializer(serializers.Serializer):
    school_class_id = serializers.IntegerField(min_value=1)
    attendance_date = serializers.DateField()
    records = AttendanceSubmitRecordSerializer(many=True, allow_empty=False)

    def validate_records(self, records):
        ids = [r["student_id"] for r in records]
        if len(ids) != len(set(ids)):
            raise serializers.ValidationError("Each student may appear only once in a submission.")
        return records
