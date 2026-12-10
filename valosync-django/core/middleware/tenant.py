"""TenantMiddleware：解析租户上下文。

流程（docs/architecture/01-architecture.md §3.3）：
1. 只处理 /api/ 请求；用项目配置的 DRF 认证类识别用户（JWT 或 redis-token），识别不了按匿名放行，交给 DRF 返回 401。
2. 目标公司 = X-Company-ID ?? JWT.cid ?? 用户主公司；X-Group-ID 仅平台超管可用。
3. 不在可切换公司白名单内 → 403 + 安全日志 TENANT_SWITCH_DENIED。
4. 平台超管进入非本人主公司 → 安全日志 CROSS_COMPANY_ACCESS（同一用户同一公司 10 分钟记一次）。
5. request.tenant = TenantContext，并写入 contextvar（ORM 自动填充、数据范围过滤、审计都从这里取）。
"""

from __future__ import annotations

import logging

from django.core.cache import cache
from django.http import JsonResponse

from core.audit.security import client_ip, write_security_log
from core.tenant.constants import CLAIM_COMPANY, HEADER_COMPANY, HEADER_GROUP
from core.tenant.context import reset_current_tenant, set_current_tenant
from core.tenant.resolver import (
    TenantHeaderInvalid,
    TenantSwitchDenied,
    build_tenant_context,
    parse_id_header,
)

logger = logging.getLogger(__name__)

# 不需要租户上下文的公开路径前缀
_SKIP_PREFIXES = (
    "/api/v1/auth/login",
    "/api/v1/auth/captcha",
    "/api/v1/auth/sms",
    "/api/v1/auth/refresh-token",
    "/api/v1/auth/qr-code",
    "/api/v1/auth/wxma",
    "/api/schema",
    "/api/docs",
    "/api/healthz",
)


# pwd_must_change 时仍允许访问的接口
PWD_CHANGE_ALLOWED = (
    "/api/v1/users/password",
    "/api/v1/users/me",
    "/api/v1/users/profile",
    "/api/v1/auth/logout",
    "/api/v1/menus/routes",
)


def _authenticate(request):
    """复用 DRF 认证类识别用户；返回 (user, token_payload) 或 (None, None)。"""
    from rest_framework.request import Request
    from rest_framework.settings import api_settings

    if not request.META.get("HTTP_AUTHORIZATION"):
        return None, None
    drf_request = Request(request)
    for auth_cls in api_settings.DEFAULT_AUTHENTICATION_CLASSES:
        try:
            result = auth_cls().authenticate(drf_request)
        except Exception:
            return None, None
        if result is not None:
            user, token = result
            payload = {}
            try:
                payload = dict(getattr(token, "payload", {}) or {})
            except Exception:
                payload = {}
            return user, payload
    return None, None


def _deny(status: int, code: str, msg: str) -> JsonResponse:
    return JsonResponse(
        {"code": code, "msg": msg, "data": None},
        status=status,
        json_dumps_params={"ensure_ascii": False},
    )


class TenantMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        request.tenant = None
        path = request.path or ""
        if not path.startswith("/api/") or path.startswith(_SKIP_PREFIXES):
            return self.get_response(request)

        user, payload = _authenticate(request)
        if user is None or not getattr(user, "is_authenticated", False):
            return self.get_response(request)

        if getattr(user, "is_deleted", 0) == 1 or getattr(user, "status", 1) == 0:
            return _deny(401, "A0230", "账号不可用，请重新登录")

        try:
            requested_company = parse_id_header(request.META.get(HEADER_COMPANY))
            requested_group = parse_id_header(request.META.get(HEADER_GROUP))
        except TenantHeaderInvalid as exc:
            return _deny(400, "A0400", str(exc))

        if requested_company is None and payload:
            try:
                requested_company = parse_id_header(payload.get(CLAIM_COMPANY))
            except TenantHeaderInvalid:
                requested_company = None

        try:
            from core.middleware.request_context import request_id_var

            ctx = build_tenant_context(
                user,
                requested_company_id=requested_company,
                requested_group_id=requested_group,
                trace_id=request_id_var.get(),
                ip=client_ip(request),
            )
        except TenantSwitchDenied as exc:
            # JWT.cid 指向的公司失效（被停用/被移出）时，回落到主公司，而不是把用户挡在门外
            if request.META.get(HEADER_COMPANY) is None and request.META.get(HEADER_GROUP) is None:
                try:
                    ctx = build_tenant_context(user, trace_id="", ip=client_ip(request))
                except TenantSwitchDenied:
                    ctx = None
                if ctx is not None:
                    return self._run(request, ctx)
            write_security_log(
                "TENANT_SWITCH_DENIED",
                request=request,
                user=user,
                risk_level=3,
                target_company_id=exc.target_company_id,
                target_group_id=exc.target_group_id,
                detail={"reason": exc.msg},
            )
            return _deny(403, "A0301", exc.msg)

        if ctx.is_platform_admin and ctx.switched:
            key = f"tenant:cross_audit:{ctx.user_id}:{ctx.company_id}"
            try:
                first_time = cache.add(key, 1, timeout=600)
            except Exception:
                first_time = True
            if first_time:
                write_security_log(
                    "CROSS_COMPANY_ACCESS",
                    request=request,
                    ctx=ctx,
                    risk_level=1,
                    target_company_id=ctx.company_id,
                    target_group_id=ctx.group_id,
                    detail={"home_company_id": ctx.home_company_id},
                )

        return self._run(request, ctx)

    def _run(self, request, ctx):
        # 首次登录 / 管理员重置后：除改密相关接口外一律拒绝
        if ctx.pwd_must_change and not (request.path or "").startswith(PWD_CHANGE_ALLOWED):
            return JsonResponse(
                {"code": "A0214", "msg": "请先修改初始密码", "data": {"pwdMustChange": True}},
                status=403,
                json_dumps_params={"ensure_ascii": False},
            )
        request.tenant = ctx
        token = set_current_tenant(ctx)
        try:
            response = self.get_response(request)
            try:
                response["X-Company-ID"] = str(ctx.company_id or "")
            except Exception:
                pass
            return response
        finally:
            reset_current_tenant(token)
