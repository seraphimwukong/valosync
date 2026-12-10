"""敏感操作二次校验。

流程：前端弹框让用户再输一次密码 → POST /api/v1/auth/reauth {password} → 拿到 reauthToken（5 分钟有效）
→ 调敏感接口时带请求头 X-Reauth-Token。令牌与用户绑定，可在有效期内重复使用（批量操作不用反复输密码）。

被保护的接口：跨公司报表、用户导出、集团/公司/部门的修改与删除、角色删除。
"""

from __future__ import annotations

import secrets
from functools import wraps

from django.conf import settings
from django.core.cache import cache

from core.exceptions.business import BusinessException

REAUTH_TTL = 300
HEADER = "HTTP_X_REAUTH_TOKEN"


def issue_reauth_token(user_id: int) -> str:
    token = secrets.token_urlsafe(32)
    cache.set(f"auth:reauth:{user_id}:{token}", 1, REAUTH_TTL)
    return token


def has_valid_reauth(request) -> bool:
    if not getattr(settings, "REAUTH_ENABLED", True):
        return True
    user = getattr(request, "user", None)
    token = (request.META.get(HEADER) or "").strip()
    if not user or not getattr(user, "is_authenticated", False) or not token or len(token) > 100:
        return False
    return bool(cache.get(f"auth:reauth:{user.id}:{token}"))


def assert_reauth(request) -> None:
    if not has_valid_reauth(request):
        raise BusinessException(
            "敏感操作需要再次验证身份（X-Reauth-Token）",
            code="A0313",
            status=403,
            data={"reauthRequired": True},
        )


def require_reauth(func):
    """视图方法装饰器：放在 @permission_required 之下即可。"""

    @wraps(func)
    def wrapper(view, request, *args, **kwargs):
        assert_reauth(request)
        return func(view, request, *args, **kwargs)

    return wrapper
