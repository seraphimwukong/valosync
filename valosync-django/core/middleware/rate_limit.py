"""三档滑动窗口限流（Redis ZSet + Lua，原子）。

| 档位 | 键 | 默认 |
|---|---|---|
| login | 登录类接口，按 IP | 5 次/分钟（RATE_LIMIT_LOGIN） |
| user  | 带 Bearer 令牌的请求，按用户 ID | 300 次/分钟（RATE_LIMIT_USER） |
| anon  | 其他请求，按 IP | 60 次/分钟（RATE_LIMIT_ANON） |

用户 ID 取自令牌载荷（这里只用于分桶，不做鉴权；伪造的令牌后续会被认证拒绝）。
超限返回 429 {code:"A0502"} 并写安全日志 RATE_LIMITED（同一键每分钟最多记一次）。
Redis 不可用时放行（fail-open），避免限流组件拖垮业务；可用 RATE_LIMIT_FAIL_CLOSED=true 改为拒绝。
"""

import base64
import json
import logging
import time
import uuid

from django.conf import settings
from django.core.cache import cache
from django.http import HttpRequest, JsonResponse
from django_redis import get_redis_connection

logger = logging.getLogger(__name__)

LUA_SLIDING_WINDOW = """
local key = KEYS[1]
local now = tonumber(ARGV[1])
local window = tonumber(ARGV[2])
local member = ARGV[3]
redis.call('ZREMRANGEBYSCORE', key, 0, now - window)
redis.call('ZADD', key, now, member)
redis.call('PEXPIRE', key, window + 1000)
return redis.call('ZCARD', key)
"""

LOGIN_PATHS = (
    "/api/v1/auth/login",
    "/api/v1/auth/sms/login",
    "/api/v1/auth/sms/code",
    "/api/v1/auth/qr-code/login",
    "/api/v1/auth/wxma/",
    "/api/v1/auth/reauth",
)
EXEMPT_PATHS = ("/api/healthz",)


def client_ip(request: HttpRequest) -> str:
    # 只有部署在可信反向代理之后（TRUST_X_FORWARDED_FOR=true）才信任 X-Forwarded-For，防止伪造 IP 绕过限流
    if getattr(settings, "TRUST_X_FORWARDED_FOR", False):
        xff = request.META.get("HTTP_X_FORWARDED_FOR")
        if xff:
            return xff.split(",")[0].strip()[:45]
    return (request.META.get("REMOTE_ADDR") or "")[:45]


def _user_id_from_bearer(request) -> str | None:
    auth = request.META.get("HTTP_AUTHORIZATION", "")
    if not auth.startswith("Bearer "):
        return None
    token = auth[7:].strip()
    parts = token.split(".")
    if len(parts) != 3:
        return f"t:{token[:16]}"  # redis-token 模式：用令牌前缀分桶
    try:
        payload = parts[1] + "=" * (-len(parts[1]) % 4)
        uid = json.loads(base64.urlsafe_b64decode(payload)).get("user_id")
        return str(int(uid)) if uid is not None else None
    except Exception:
        return None


class RateLimitMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request: HttpRequest):
        if request.method == "OPTIONS" or not getattr(settings, "RATE_LIMIT_IP_ENABLED", True):
            return self.get_response(request)
        path = request.path or ""
        if not path.startswith("/api/") or path.startswith(EXEMPT_PATHS):
            return self.get_response(request)

        window = int(getattr(settings, "RATE_LIMIT_WINDOW", 60))
        ip = client_ip(request)
        if path.startswith(LOGIN_PATHS):
            tier, key, limit = (
                "login",
                f"rl:login:{ip}",
                int(getattr(settings, "RATE_LIMIT_LOGIN", 5)),
            )
        else:
            uid = _user_id_from_bearer(request)
            if uid:
                tier, key, limit = (
                    "user",
                    f"rl:user:{uid}",
                    int(getattr(settings, "RATE_LIMIT_USER", 300)),
                )
            else:
                tier, key, limit = (
                    "anon",
                    f"rl:anon:{ip}",
                    int(getattr(settings, "RATE_LIMIT_ANON", 60)),
                )

        count = self._hit(key, window)
        if count is None and getattr(settings, "RATE_LIMIT_FAIL_CLOSED", False):
            return JsonResponse(
                {"code": "B0210", "msg": "系统繁忙，请稍后再试", "data": None}, status=503
            )
        if count is not None and count > limit:
            self._audit(request, tier, key, limit)
            resp = JsonResponse(
                {"code": "A0502", "msg": "请求过于频繁，请稍后再试", "data": None},
                status=429,
                json_dumps_params={"ensure_ascii": False},
            )
            resp["Retry-After"] = str(window)
            resp["X-RateLimit-Limit"] = str(limit)
            resp["X-RateLimit-Remaining"] = "0"
            return resp

        response = self.get_response(request)
        if count is not None:
            response["X-RateLimit-Limit"] = str(limit)
            response["X-RateLimit-Remaining"] = str(max(0, limit - count))
        return response

    @staticmethod
    def _hit(key: str, window: int):
        try:
            redis_conn = get_redis_connection("default")
            return int(
                redis_conn.eval(
                    LUA_SLIDING_WINDOW,
                    1,
                    key,
                    int(time.time() * 1000),
                    window * 1000,
                    uuid.uuid4().hex,
                )
            )
        except Exception:
            logger.warning("rate limit redis unavailable, key=%s", key)
            return None

    @staticmethod
    def _audit(request, tier, key, limit):
        try:
            if not cache.add(f"rl:audit:{key}", 1, 60):
                return
        except Exception:
            return
        from core.audit.security import write_security_log

        write_security_log(
            "RATE_LIMITED",
            request=request,
            risk_level=2 if tier == "login" else 1,
            resource=request.path[:255],
            detail={"tier": tier, "limit": limit},
        )
