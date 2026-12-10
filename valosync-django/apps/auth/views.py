"""认证相关的视图函数。"""

import logging
import time

import jwt
from django.conf import settings
from django.contrib.auth import get_user_model
from django_redis import get_redis_connection
from drf_spectacular.utils import extend_schema, inline_serializer
from rest_framework import serializers
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.viewsets import ViewSet
from rest_framework_simplejwt.backends import TokenBackend

from apps.system.logs.models import ActionType, LogModule
from apps.system.utils.decorators import operation_log
from apps.utils.mobile_utils import send_mobile_code, verify_mobile_code
from core.audit.security import client_ip, write_login_log
from core.openapi import resp
from core.response import error, success

from .serializers import CustomTokenObtainPairSerializer, CustomTokenRefreshSerializer
from .utils.auth_utils import build_token_response, generate_captcha

logger = logging.getLogger(__name__)

User = get_user_model()


@extend_schema(tags=["01.认证中心"])
class AuthViewSet(ViewSet):
    """平台-认证视图。"""

    authentication_classes = []
    permission_classes = [AllowAny]

    @extend_schema(summary="登录")
    def login(self, request, *args, **kwargs):
        serializer = CustomTokenObtainPairSerializer(
            data=request.data, context={"request": request}
        )
        username = str(request.data.get("username") or "")[:150]
        try:
            serializer.is_valid(raise_exception=True)
        except ValidationError as exc:
            detail = exc.detail if isinstance(exc.detail, dict) else {}
            msg = detail.get("msg") if isinstance(detail.get("msg"), str) else "登录失败"
            user = User.objects.filter(username=username).first() if username else None
            write_login_log(request=request, user=user, username=username, status=0, msg=str(msg))
            raise

        # 登录日志（sys_login_log）
        user = serializer.user
        write_login_log(request=request, user=user, status=1, msg="账号密码登录")
        User.objects.filter(id=user.id).update(last_login_ip=client_ip(request) or None)

        return Response(serializer.validated_data)

    @extend_schema(summary="发送登录短信验证码")
    def send_sms_login_code(self, request, *args, **kwargs):
        mobile = (request.query_params.get("mobile") or "").strip()
        if not mobile:
            return error("缺少 mobile 参数", code="A0410", status=400)

        # 单手机号 60 秒内仅允许请求一次短信验证码
        redis_conn = get_redis_connection("default")
        sms_key = f"rate_limit:api:sms:{mobile}"
        if redis_conn.exists(sms_key):
            return error("操作过于频繁，请稍后再试", code="A0502", status=429)
        redis_conn.setex(sms_key, 60, "1")

        send_mobile_code(mobile)

        return success(None)

    @extend_schema(summary="短信验证码登录")
    def login_by_sms(self, request, *args, **kwargs):
        mobile = (request.query_params.get("mobile") or "").strip()
        code = (request.query_params.get("code") or "").strip()

        if not mobile or not code:
            return error("缺少 mobile/code 参数", code="A0410", status=400)

        session_type = getattr(settings, "SESSION_TYPE", "jwt")
        if session_type == "redis-token":
            return error("当前会话模式不支持短信验证码登录", code="A0500", status=500)

        ok = verify_mobile_code(mobile, code)
        if not ok:
            return error("验证码错误或已过期", code="A0240", status=400)

        try:
            user = User.objects.get(mobile=mobile)
        except User.DoesNotExist:
            return error("用户账户不存在", code="A0201", status=400)

        if getattr(user, "is_deleted", 0) == 1:
            return error("用户账户不存在", code="A0201", status=400)

        if getattr(user, "status", 1) == 0:
            return error("用户账户被冻结", code="A0202", status=400)

        token_data = build_token_response(user)
        write_login_log(
            request=request, user=user, status=1, msg="短信验证码登录", login_type="sms"
        )

        return success(token_data)

    @extend_schema(summary="令牌刷新")
    def refresh_token(self, request, *args, **kwargs):
        # 优先读 JSON 请求体（前端 api-client 的做法，令牌不进访问日志）；兼容旧的 query 参数
        body = request.data if isinstance(getattr(request, "data", None), dict) else {}
        refresh_token = body.get("refreshToken") or request.query_params.get("refreshToken")
        if not refresh_token:
            return error("缺少 refreshToken 参数", code="A0410", status=400)
        # 刷新令牌
        serializer = CustomTokenRefreshSerializer(
            data={"refresh": refresh_token}, context={"request": request}
        )
        serializer.is_valid(raise_exception=True)
        return Response(serializer.validated_data)

    @extend_schema(
        summary="获取验证码",
        responses=resp(
            "CaptchaResult",
            inline_serializer(
                name="CaptchaData",
                fields={
                    "captchaId": serializers.CharField(),
                    "captchaBase64": serializers.CharField(),
                },
            ),
        ),
    )
    def captcha(self, request, *args, **kwargs):
        captcha_data = generate_captcha()
        return success(captcha_data)

    @operation_log("退出登录", module=LogModule.LOGIN, action_type=ActionType.LOGOUT)
    @extend_schema(
        summary="退出登录",
        responses=resp("LogoutResult", serializers.JSONField(required=False, allow_null=True)),
    )
    def logout(self, request, *args, **kwargs):
        # 获取请求头中的 Authorization 信息
        auth_header = request.headers.get("Authorization")
        if not auth_header or not auth_header.startswith("Bearer "):
            return success(None)

        # 提取 token 字符串
        token = auth_header.split()[1]

        # 解码 token 获取过期时间
        token_backend = TokenBackend(algorithm="HS256")
        try:
            # 忽略过期时间的验证
            token_data = token_backend.decode(token, verify=False)
        except jwt.DecodeError:
            return success(None)

        now = int(time.time())
        exp = token_data.get("exp", now)
        remaining_seconds = exp - now
        if remaining_seconds <= 0:
            remaining_seconds = 0

        # 将 token 存入黑名单
        redis_conn = get_redis_connection("default")
        jti = token_data.get("jti")
        if remaining_seconds and jti:
            redis_conn.setex(f"auth:token:blacklist:{jti}", remaining_seconds, "1")

        # 同时注销 refresh（前端退出时带上 refreshToken），防止退出后仍能续期
        refresh_raw = (
            request.data.get("refreshToken")
            if hasattr(request, "data") and isinstance(request.data, dict)
            else None
        ) or request.query_params.get("refreshToken")
        if refresh_raw:
            try:
                refresh_data = token_backend.decode(refresh_raw, verify=False)
                r_jti, r_exp = refresh_data.get("jti"), refresh_data.get("exp", now)
                if (
                    r_jti
                    and r_exp > now
                    and refresh_data.get("user_id") == token_data.get("user_id")
                ):
                    redis_conn.setex(f"auth:token:blacklist:{r_jti}", r_exp - now, "1")
            except jwt.DecodeError:
                pass

        user_id = token_data.get("user_id")
        write_login_log(
            request=request,
            user=User.objects.filter(id=user_id).first() if user_id else None,
            event=2,
            status=1,
            msg="退出登录",
        )

        return success(None)


class ReauthView(APIView):
    """敏感操作二次校验：再输一次密码，换取 5 分钟有效的 reauthToken（请求头 X-Reauth-Token）。"""

    permission_classes = [IsAuthenticated]

    @extend_schema(
        tags=["01.认证中心"],
        summary="敏感操作二次校验",
        request=inline_serializer("ReauthRequest", fields={"password": serializers.CharField()}),
        responses=resp(
            "ReauthResult",
            inline_serializer(
                "ReauthData",
                fields={
                    "reauthToken": serializers.CharField(),
                    "expiresIn": serializers.IntegerField(),
                },
            ),
        ),
    )
    def post(self, request, *args, **kwargs):
        from apps.auth.serializers import _register_login_failure
        from core.security.reauth import REAUTH_TTL, issue_reauth_token

        password = (request.data or {}).get("password") or ""
        user = request.user
        if not password or not user.check_password(password):
            _register_login_failure(user, request)
            return error("密码不正确", code="A0210", status=400)
        if user.login_fail_count:
            User.objects.filter(id=user.id).update(login_fail_count=0)
        return success({"reauthToken": issue_reauth_token(user.id), "expiresIn": REAUTH_TTL})


__all__ = [
    "AuthViewSet",
    "ReauthView",
]
