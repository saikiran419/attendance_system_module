from django.contrib import admin

from .models import SchoolClass, Teacher, TeacherClass


@admin.register(Teacher)
class TeacherAdmin(admin.ModelAdmin):
    list_display = ("teacher_id", "full_name", "email", "user")
    search_fields = ("teacher_id", "full_name", "email")


@admin.register(SchoolClass)
class SchoolClassAdmin(admin.ModelAdmin):
    list_display = ("class_name", "section", "academic_year", "class_teacher")


@admin.register(TeacherClass)
class TeacherClassAdmin(admin.ModelAdmin):
    list_display = ("teacher", "school_class", "assigned_at")
