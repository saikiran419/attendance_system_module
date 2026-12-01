from django.contrib import admin

from .models import Student


@admin.register(Student)
class StudentAdmin(admin.ModelAdmin):
    list_display = ("student_id", "full_name", "school_class", "is_active", "user")
    list_filter = ("is_active", "school_class")
    search_fields = ("student_id", "full_name", "email")
