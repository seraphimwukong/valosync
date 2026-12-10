"""操作日志装饰器。

@operation_log("修改部门", module=LogModule.DEPT, action_type=ActionType.UPDATE, diff_model=Department)

- 记录 who/when/ip/company/耗时/结果，请求参数脱敏后入 sys_log.request_params；
- 传 diff_model 时，按 URL 中的 pk（支持逗号分隔多个）在执行前后各取一次快照，
  脱敏后写入 data_before / data_after，满足“敏感操作记录 diff”；
- 标记 request._op_logged，兜底审计中间件不再重复记录。
"""

import json
import time
from functools import wraps

from django.forms.models import model_to_dict
from django.utils.timezone import now
from user_agents import parse

from apps.system.logs.models import ActionType, Log, LogModule
from apps.system.utils.utils import get_ip_location
from core.audit.masking import mask_data

_SECRET_FIELDS = {"password", "token_version"}
_PARAM_SKIP_ACTIONS = {
    ActionType.LOGIN,
    ActionType.CHANGE_PASSWORD,
    ActionType.CHANGE_PWD,
    ActionType.RESET_PASSWORD,
}


def _snapshot(model, ids):
    if model is None or not ids:
        return None
    rows = []
    for obj in model._default_manager.filter(pk__in=ids):
        data = model_to_dict(obj)
        for f in _SECRET_FIELDS:
            data.pop(f, None)
        rows.append(json.loads(json.dumps(data, default=str)))
    return mask_data(rows) if rows else None


def _ids_from_kwargs(kwargs):
    raw = kwargs.get("pk") or kwargs.get("id") or kwargs.get("ids")
    if raw is None:
        return []
    return [int(x) for x in str(raw).split(",") if x.strip().isdigit()]


def _params(request, action_type):
    if action_type in _PARAM_SKIP_ACTIONS:
        return None
    try:
        data = request.data
        if hasattr(data, "dict"):
            data = data.dict()
        if isinstance(data, (dict, list)) and data:
            return mask_data(json.loads(json.dumps(data, default=str)))
    except Exception:
        return None
    return None


def operation_log(content, module=LogModule.OTHER, action_type=ActionType.OTHER, diff_model=None):
    def decorator(view_func):
        @wraps(view_func)
        def wrapper(self, request, *args, **kwargs):
            from core.middleware.rate_limit import client_ip

            start_time = time.time()
            ids = _ids_from_kwargs(kwargs) if diff_model is not None else []
            before = _snapshot(diff_model, ids)
            raw_request = getattr(request, "_request", request)
            raw_request._op_logged = True

            def _write(status, error_msg=None, response=None):
                ip = client_ip(raw_request)
                location = get_ip_location(ip)
                parts = (
                    location.split() if location not in ("本地", "未知") else [location, location]
                )
                agent = parse(request.META.get("HTTP_USER_AGENT", ""))
                after = (
                    _snapshot(diff_model, ids) if (diff_model is not None and status == 1) else None
                )
                Log.objects.create(
                    action_type=action_type,
                    module=module,
                    title=content,
                    content=content,
                    request_method=request.method,
                    request_uri=request.get_full_path()[:255],
                    request_params=_params(request, action_type),
                    biz_id=",".join(map(str, ids))[:64] or None,
                    data_before=before,
                    data_after=after,
                    ip=ip or None,
                    province=parts[0] if parts else None,
                    city=parts[1] if len(parts) > 1 else None,
                    execution_time=int((time.time() - start_time) * 1000),
                    create_time=now(),
                    browser=agent.browser.family or "未知",
                    os=agent.os.family or "未知",
                    device=agent.device.family or None,
                    status=status,
                    error_msg=(error_msg or "")[:500] or None,
                )

            try:
                response = view_func(self, request, *args, **kwargs)
            except Exception as e:
                _write(0, str(e))
                raise
            code = getattr(response, "status_code", 200)
            body_code = None
            try:
                body_code = (
                    (response.data or {}).get("code")
                    if isinstance(getattr(response, "data", None), dict)
                    else None
                )
            except Exception:
                body_code = None
            ok = code < 400 and body_code in (None, "00000")
            _write(1 if ok else 0, None if ok else f"HTTP {code} {body_code or ''}".strip())
            return response

        return wrapper

    return decorator


log = operation_log
log_api = operation_log
