from django.contrib.auth import authenticate, login, logout
from drf_spectacular.utils import extend_schema
from rest_framework import permissions, status, viewsets
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import AuditLog, SystemSetting, User, log_audit
from apps.accounts.permissions import IsAdminRole
from apps.accounts.serializers import (
    AuditLogSerializer,
    LoginSerializer,
    SystemSettingSerializer,
    UserCreateSerializer,
    UserSerializer,
)


class LoginAPIView(APIView):
    permission_classes = [permissions.AllowAny]
    serializer_class = LoginSerializer

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = authenticate(
            request,
            username=serializer.validated_data["username"],
            password=serializer.validated_data["password"],
        )
        if not user:
            return Response(
                {"success": False, "message": "Invalid username or password."},
                status=status.HTTP_401_UNAUTHORIZED,
            )
        if not user.is_active:
            return Response(
                {"success": False, "message": "Account is deactivated."},
                status=status.HTTP_403_FORBIDDEN,
            )
        login(request, user)
        log_audit(
            request,
            actor=user,
            action=AuditLog.Action.LOGIN,
            target_model="User",
            target_id=user.pk,
            description=f"API login by {user.username}.",
        )
        return Response({"success": True, "user": UserSerializer(user).data})


class LogoutAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(request=None, responses={200: dict})
    def post(self, request):
        log_audit(
            request,
            actor=request.user,
            action=AuditLog.Action.LOGOUT,
            target_model="User",
            target_id=request.user.pk,
            description=f"API logout by {request.user.username}.",
        )
        logout(request)
        return Response({"success": True, "message": "Logged out successfully."})


class MeAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(responses={200: dict})
    def get(self, request):
        return Response({"success": True, "user": UserSerializer(request.user).data})


class UserViewSet(viewsets.ModelViewSet):
    queryset = User.objects.all().order_by("username")
    permission_classes = [IsAdminRole]
    filterset_fields = ["role", "is_active"]
    search_fields = ["username", "email", "first_name", "last_name"]

    def get_serializer_class(self):
        if self.action == "create":
            return UserCreateSerializer
        return UserSerializer


class SystemSettingAPIView(APIView):
    permission_classes = [IsAdminRole]
    serializer_class = SystemSettingSerializer

    def get(self, request):
        return Response(SystemSettingSerializer(SystemSetting.get_solo()).data)

    def put(self, request):
        cfg = SystemSetting.get_solo()
        serializer = SystemSettingSerializer(cfg, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save(updated_by=request.user)
        log_audit(
            request,
            action=AuditLog.Action.SETTINGS_UPDATE,
            target_model="SystemSetting",
            target_id=cfg.pk,
            description="Updated system settings via API.",
        )
        return Response(serializer.data)


class AuditLogViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = AuditLog.objects.select_related("actor").all()
    serializer_class = AuditLogSerializer
    permission_classes = [IsAdminRole]
    filterset_fields = ["action", "target_model"]
    search_fields = ["description", "actor__username", "target_id"]
