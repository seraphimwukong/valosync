"""写操作兜底审计：所有 /api/ 下的 POST/PUT/PATCH/DELETE 都记 who/when/ip/company。

已被 @operation_log 记录过的请求（request._op_logged=True）跳过，避免重复。
请求参数脱敏后存 sys_log.request_params；登录/改密等含密码的接口参数一律不记录。
"""

import json
import logging
import time

from core.audit.masking import mask_data

logger = logging.getLogger(__name__)

WRITE_METHODS = {"POST", "PUT", "PATCH", "DELETE"}
NO_PARAMS_PREFIXES = ("/api/v1/auth/", "/api/v1/users/password")
SKIP_PREFIXES = ("/api/v1/auth/captcha",)


class OperationAuditMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        path = request.path or ""
        if (
            request.method not in WRITE_METHODS
            or not path.startswith("/api/")
            or path.startswith(SKIP_PREFIXES)
        ):
            return self.get_response(request)
        start = time.time()
        params = None
        if not path.startswith(NO_PARAMS_PREFIXES):
            ctype = request.META.get("CONTENT_TYPE", "")
            try:
                if "json" in ctype and request.body and len(request.body) <= 64 * 1024:
                    params = mask_data(json.loads(request.body))
            except Exception:
                params = None
        response = self.get_response(request)
        if getattr(request, "_op_logged", False):
            return response
        try:
            from apps.system.logs.models import ActionType, Log, LogModule
            from core.middleware.rate_limit import client_ip

            action = {
                "POST": ActionType.INSERT,
                "PUT": ActionType.UPDATE,
                "PATCH": ActionType.UPDATE,
                "DELETE": ActionType.DELETE,
            }[request.method]
            status_ok = response.status_code < 400
            Log.objects.create(
                module=LogModule.OTHER,
                action_type=action,
                title=f"{request.method} {path}"[:100],
                request_uri=request.get_full_path()[:255],
                request_method=request.method,
                request_params=params,
                ip=client_ip(request) or None,
                status=1 if status_ok else 0,
                error_msg=None if status_ok else f"HTTP {response.status_code}",
                execution_time=int((time.time() - start) * 1000),
            )
        except Exception as exc:  # pragma: no cover
            logger.warning("operation audit failed: %s", exc)
        return response
