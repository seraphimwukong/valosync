"""系统管理-日志视图。"""

from django.db.models import Q
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import serializers as drf_serializers
from rest_framework.permissions import IsAuthenticated

from apps.system.logs.models import Log, LoginLog, SecurityLog
from apps.system.logs.scope import log_scope_q, security_log_scope_q
from core.openapi import page_resp
from core.pagination import StandardResultsPagination
from core.permissions.decorators import permission_required
from core.permissions.perms import HasPerm
from core.serializers import BigIntAsStringField
from core.tenant.context import require_current_tenant
from core.viewsets import BaseModelViewSet

from .filters import LogFilter
from .serializers import LogPageSerializer


@extend_schema(tags=["09.日志接口"])
class LogViewSet(BaseModelViewSet):
    """日志管理"""

    # 使用 settings 中的默认认证类（VersionedJWT / RedisToken），支持令牌吊销
    permission_classes = [IsAuthenticated, HasPerm]
    pagination_class = StandardResultsPagination
    queryset = Log.objects.order_by("-create_time")
    filterset_class = LogFilter

    def get_serializer_class(self):
        return LogPageSerializer

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return Log.objects.none()
        return Log.objects.filter(log_scope_q(require_current_tenant())).order_by("-create_time")

    @permission_required(["sys:log:list"])
    @extend_schema(
        summary="日志分页列表",
        parameters=[
            OpenApiParameter(
                name="keywords",
                location=OpenApiParameter.QUERY,
                required=False,
                type=str,
                description="关键词",
            ),
            OpenApiParameter(
                name="createTime",
                location=OpenApiParameter.QUERY,
                required=False,
                type=str,
                description="创建时间范围：start,end",
            ),
            OpenApiParameter(
                name="pageNum",
                location=OpenApiParameter.QUERY,
                required=False,
                type=int,
                description="页码（默认 1）",
            ),
            OpenApiParameter(
                name="pageSize",
                location=OpenApiParameter.QUERY,
                required=False,
                type=int,
                description="每页记录数（默认 10）",
            ),
        ],
        responses=page_resp("LogPageResult", LogPageSerializer(many=True)),
    )
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)


class _TimeRangeMixin:
    """createTime=start,end 或 重复参数；keywords 模糊匹配用户名/IP。"""

    keyword_fields: tuple[str, ...] = ("username", "ip")

    def _apply_common_filters(self, qs, request):
        from apps.system.logs.filters import LogFilter

        keywords = (request.query_params.get("keywords") or "").strip()
        if keywords:
            q = Q()
            for f in self.keyword_fields:
                q |= Q(**{f"{f}__icontains": keywords})
            qs = qs.filter(q)
        values = request.query_params.getlist("createTime")
        if values:
            qs = LogFilter(data=request.query_params, queryset=qs).filter_create_time(
                qs, "createTime", values[0]
            )
        status = request.query_params.get("status")
        if status not in (None, "") and hasattr(qs.model, "status"):
            qs = qs.filter(status=int(status))
        return qs


class LoginLogSerializer(drf_serializers.ModelSerializer):
    userId = BigIntAsStringField(source="user_id", read_only=True)
    companyId = BigIntAsStringField(source="company_id", read_only=True)
    loginType = drf_serializers.CharField(source="login_type")
    eventLabel = drf_serializers.CharField(source="get_event_display")
    createTime = drf_serializers.DateTimeField(source="create_time", format="%Y-%m-%d %H:%M:%S")

    class Meta:
        model = LoginLog
        fields = [
            "id",
            "userId",
            "username",
            "companyId",
            "loginType",
            "event",
            "eventLabel",
            "status",
            "msg",
            "ip",
            "location",
            "device",
            "os",
            "browser",
            "createTime",
        ]


class SecurityLogSerializer(drf_serializers.ModelSerializer):
    userId = BigIntAsStringField(source="user_id", read_only=True)
    companyId = BigIntAsStringField(source="company_id", read_only=True)
    targetCompanyId = BigIntAsStringField(source="target_company_id", read_only=True)
    eventType = drf_serializers.CharField(source="event_type")
    eventLabel = drf_serializers.CharField(source="get_event_type_display")
    riskLevel = drf_serializers.IntegerField(source="risk_level")
    requestUri = drf_serializers.CharField(source="request_uri")
    requestMethod = drf_serializers.CharField(source="request_method")
    traceId = drf_serializers.CharField(source="trace_id")
    createTime = drf_serializers.DateTimeField(source="create_time", format="%Y-%m-%d %H:%M:%S")

    class Meta:
        model = SecurityLog
        fields = [
            "id",
            "eventType",
            "eventLabel",
            "riskLevel",
            "userId",
            "username",
            "companyId",
            "targetCompanyId",
            "resource",
            "requestUri",
            "requestMethod",
            "ip",
            "detail",
            "traceId",
            "createTime",
        ]


@extend_schema(tags=["09.日志接口"])
class LoginLogViewSet(_TimeRangeMixin, BaseModelViewSet):
    """登录日志（只读）"""

    permission_classes = [IsAuthenticated, HasPerm]
    pagination_class = StandardResultsPagination
    serializer_class = LoginLogSerializer
    http_method_names = ["get"]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return LoginLog.objects.none()
        qs = LoginLog.objects.filter(log_scope_q(require_current_tenant())).order_by("-create_time")
        return self._apply_common_filters(qs, self.request)

    @permission_required(["sys:login-log:list"])
    @extend_schema(
        summary="登录日志分页列表",
        responses=page_resp("LoginLogPageResult", LoginLogSerializer(many=True)),
    )
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)


@extend_schema(tags=["09.日志接口"])
class SecurityLogViewSet(_TimeRangeMixin, BaseModelViewSet):
    """安全日志（只读）"""

    permission_classes = [IsAuthenticated, HasPerm]
    pagination_class = StandardResultsPagination
    serializer_class = SecurityLogSerializer
    http_method_names = ["get"]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return SecurityLog.objects.none()
        qs = SecurityLog.objects.filter(security_log_scope_q(require_current_tenant())).order_by(
            "-create_time"
        )
        event_type = self.request.query_params.get("eventType")
        if event_type:
            qs = qs.filter(event_type=event_type)
        risk = self.request.query_params.get("riskLevel")
        if risk:
            qs = qs.filter(risk_level=int(risk))
        return self._apply_common_filters(qs, self.request)

    @permission_required(["sys:security-log:list"])
    @extend_schema(
        summary="安全日志分页列表",
        responses=page_resp("SecurityLogPageResult", SecurityLogSerializer(many=True)),
    )
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)
