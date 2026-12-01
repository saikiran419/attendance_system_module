from rest_framework import status
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenRefreshView

from .serializers import ChangePasswordSerializer, LoginSerializer, UserSerializer


def build_profile(user):
    """Return the teacher or student profile linked to a user, if any."""
    from students.serializers import StudentProfileSerializer
    from teachers.serializers import TeacherProfileSerializer

    if user.is_teacher and hasattr(user, "teacher_profile"):
        return TeacherProfileSerializer(user.teacher_profile).data
    if user.is_student and hasattr(user, "student_profile"):
        return StudentProfileSerializer(user.student_profile).data
    return None


def token_payload(user):
    refresh = RefreshToken.for_user(user)
    return {
        "access": str(refresh.access_token),
        "refresh": str(refresh),
        "user": UserSerializer(user).data,
        "profile": build_profile(user),
    }


class LoginView(APIView):
    permission_classes = [AllowAny]
    throttle_scope = "login"

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        return Response(token_payload(serializer.validated_data["user"]), status=status.HTTP_200_OK)


class RefreshView(TokenRefreshView):
    permission_classes = [AllowAny]


class LogoutView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        refresh = request.data.get("refresh")
        if not refresh:
            raise ValidationError({"refresh": "Refresh token is required."})
        try:
            RefreshToken(refresh).blacklist()
        except TokenError:
            raise ValidationError({"refresh": "Token is invalid or already revoked."})
        return Response({"message": "Logged out."}, status=status.HTTP_200_OK)


class ChangePasswordView(APIView):
    # Explicitly allowed while must_change_password is True.
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = ChangePasswordSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        user = request.user
        user.set_password(serializer.validated_data["new_password"])
        user.must_change_password = False
        user.save(update_fields=["password", "must_change_password"])
        # Issue fresh tokens: the old refresh token is no longer tied to the current password.
        return Response(token_payload(user), status=status.HTTP_200_OK)


class ProfileView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(
            {"user": UserSerializer(request.user).data, "profile": build_profile(request.user)}
        )
