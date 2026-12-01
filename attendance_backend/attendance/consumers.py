from channels.db import database_sync_to_async
from channels.generic.websocket import AsyncJsonWebsocketConsumer

from accounts.models import User
from teachers.models import TeacherClass

from .realtime import class_group, student_group, teacher_group


@database_sync_to_async
def _groups_for(user):
    """
    Teachers join their assigned class groups plus their own group (for notifications);
    students join their own group only.
    """
    if user.role == User.Role.TEACHER and hasattr(user, "teacher_profile"):
        teacher = user.teacher_profile
        class_ids = TeacherClass.objects.filter(teacher=teacher).values_list("school_class_id", flat=True)
        return [teacher_group(teacher.pk)] + [class_group(pk) for pk in class_ids]
    if user.role == User.Role.STUDENT and hasattr(user, "student_profile"):
        return [student_group(user.student_profile.pk)]
    return []


class AttendanceConsumer(AsyncJsonWebsocketConsumer):
    """
    ws://<host>/ws/attendance/?token=<JWT access token>

    Authentication happens in JWTAuthMiddleware. Each connection only receives
    events for groups its own user is allowed to see.
    """

    async def connect(self):
        user = self.scope.get("user")
        if user is None or not user.is_authenticated:
            await self.close(code=4401)
            return
        self.groups_joined = await _groups_for(user)
        if not self.groups_joined:
            await self.close(code=4403)
            return
        for group in self.groups_joined:
            await self.channel_layer.group_add(group, self.channel_name)
        await self.accept()
        await self.send_json({"event": "connected", "groups": self.groups_joined})

    async def disconnect(self, code):
        for group in getattr(self, "groups_joined", []):
            await self.channel_layer.group_discard(group, self.channel_name)

    async def app_message(self, event):
        await self.send_json(event["payload"])
