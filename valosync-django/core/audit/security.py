"""安全日志写入（尽力而为，失败不影响业务）。"""

from __future__ import annotations

import logging
from typing import Any

from core.audit.masking import mask_data

_logger = logging.getLogger("valosync.security")


def client_ip(request) -> str:
    if request is None:
        return ""
    meta = getattr(request, "META", {}) or {}
    forwarded = meta.get("HTTP_X_FORWARDED_FOR", "")
    if forwarded:
        return forwarded.split(",")[0].strip()[:45]
    return (meta.get("REMOTE_ADDR") or "")[:45]


def write_security_log(
    event_type: str,
    *,
    request=None,
    ctx=None,
    user=None,
    risk_level: int = 2,
    target_company_id: int | None = None,
    target_group_id: int | None = None,
    resource: str | None = None,
    detail: dict[str, Any] | None = None,
) -> None:
    try:
        from apps.system.logs.models import SecurityLog
        from core.middleware.request_context import request_id_var
        from core.tenant.context import get_current_tenant

        ctx = ctx or get_current_tenant()
        user_id = getattr(ctx, "user_id", None) or getattr(user, "id", None)
        username = getattr(ctx, "username", None) or getattr(user, "username", None)
        group_id = getattr(ctx, "group_id", None) if ctx else getattr(user, "group_id", None)
        company_id = getattr(ctx, "company_id", None) if ctx else getattr(user, "company_id", None)
        rid = request_id_var.get()
        SecurityLog.objects.create(
            group_id=group_id,
            company_id=company_id,
            event_type=event_type,
            risk_level=risk_level,
            user_id=user_id,
            username=username,
            target_group_id=target_group_id,
            target_company_id=target_company_id,
            resource=(resource or "")[:255] or None,
            request_uri=(request.get_full_path()[:255] if request is not None else None),
            request_method=(getattr(request, "method", None) if request is not None else None),
            ip=client_ip(request) or None,
            user_agent=(
                (request.META.get("HTTP_USER_AGENT") or "")[:500] if request is not None else None
            ),
            detail=mask_data(detail) if detail else None,
            trace_id=rid if rid and rid != "-" else None,
        )
    except Exception as exc:  # pragma: no cover - 审计失败只记日志
        _logger.warning("write_security_log failed event=%s err=%s", event_type, exc)


def write_login_log(
    *,
    request=None,
    user=None,
    username: str | None = None,
    status: int = 1,
    msg: str = "",
    login_type: str = "password",
    event: int = 1,
    company_id: int | None = None,
    group_id: int | None = None,
) -> None:
    try:
        from user_agents import parse

        from apps.system.logs.models import LoginLog

        ua = (request.META.get("HTTP_USER_AGENT") or "") if request is not None else ""
        parsed = parse(ua) if ua else None
        LoginLog.objects.create(
            group_id=group_id if group_id is not None else getattr(user, "group_id", None),
            company_id=company_id if company_id is not None else getattr(user, "company_id", None),
            user_id=getattr(user, "id", None),
            username=(username or getattr(user, "username", None)),
            login_type=login_type,
            event=event,
            status=status,
            msg=(msg or "")[:255] or None,
            ip=client_ip(request) or None,
            device=(parsed.device.family[:100] if parsed else None),
            os=(parsed.os.family[:100] if parsed else None),
            browser=(parsed.browser.family[:100] if parsed else None),
            user_agent=ua[:500] or None,
        )
    except Exception as exc:  # pragma: no cover
        _logger.warning(
            "write_login_log failed user=%s err=%s",
            username or getattr(user, "username", None),
            exc,
        )
