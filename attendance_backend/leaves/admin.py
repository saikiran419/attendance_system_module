from django.contrib import admin

from .models import LeaveRequest


@admin.register(LeaveRequest)
class LeaveRequestAdmin(admin.ModelAdmin):
    list_display = ("student", "school_class", "start_date", "end_date", "status", "reviewed_by", "created_at")
    list_filter = ("status", "school_class")
    search_fields = ("student__student_id", "student__full_name", "reason")
