from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import serializers, status
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import User
from accounts.permissions import PasswordChangeNotRequired
from config.pagination import StandardPagination

from .models import Notification


class NotificationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Notification
        fields = ["id", "title", "message", "notification_type", "is_read", "created_at"]
        read_only_fields = fields


class OwnNotificationsView(APIView):
    """Students and teachers each see only the notifications addressed to them."""

    permission_classes = [IsAuthenticated, PasswordChangeNotRequired]

    def own_notifications(self):
        user = self.request.user
        if user.role == User.Role.STUDENT and hasattr(user, "student_profile"):
            return Notification.objects.filter(student=user.student_profile)
        if user.role == User.Role.TEACHER and hasattr(user, "teacher_profile"):
            return Notification.objects.filter(teacher=user.teacher_profile)
        raise PermissionDenied("Only students and teachers have notifications.")


class NotificationListView(OwnNotificationsView):
    def get(self, request):
        qs = self.own_notifications()
        if request.query_params.get("unread") == "true":
            qs = qs.filter(is_read=False)
        paginator = StandardPagination()
        page = paginator.paginate_queryset(qs, request, view=self)
        return paginator.get_paginated_response(NotificationSerializer(page, many=True).data)


class NotificationUnreadCountView(OwnNotificationsView):
    def get(self, request):
        return Response({"unread_count": self.own_notifications().filter(is_read=False).count()})


class NotificationMarkReadView(OwnNotificationsView):
    def patch(self, request, pk):
        notification = get_object_or_404(self.own_notifications(), pk=pk)
        if not notification.is_read:
            notification.is_read = True
            notification.save(update_fields=["is_read"])
        return Response(NotificationSerializer(notification).data)


class NotificationMarkAllReadView(OwnNotificationsView):
    def post(self, request):
        updated = self.own_notifications().filter(is_read=False).update(is_read=True)
        return Response({"updated": updated, "marked_at": timezone.now()}, status=status.HTTP_200_OK)
