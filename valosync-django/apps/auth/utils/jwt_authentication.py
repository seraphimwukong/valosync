"""JWT 认证（带吊销）。

在 SimpleJWT 基础上增加：
1. 令牌版本号：claim.tokenVersion < max(Redis 版本, 数据库 sys_user.token_version) → 失效
   （注销全部会话 / 改密 / 禁用 / 角色数据范围变化时版本号 +1；Redis 被清空时数据库版本兜底）。
2. jti 黑名单（单个令牌注销）。
3. 账号状态：禁用 / 删除 / 锁定中 → 失效。
"""

from django.utils import timezone
from django_redis import get_redis_connection
from rest_framework.exceptions import AuthenticationFailed
from rest_framework_simplejwt.authentication import JWTAuthentication


def current_token_version(user) -> int:
    redis_v = 0
    try:
        raw = get_redis_connection("default").get(f"auth:user:token_version:{user.id}")
        redis_v = int(raw) if raw is not None else 0
    except Exception:
        pass
    return max(redis_v, int(getattr(user, "token_version", 0) or 0))


class VersionedJWTAuthentication(JWTAuthentication):
    def get_validated_token(self, raw_token):
        validated_token = super().get_validated_token(raw_token)
        jti = validated_token.get("jti")
        if jti is not None:
            try:
                if get_redis_connection("default").exists(f"auth:token:blacklist:{jti}"):
                    raise AuthenticationFailed(
                        "访问令牌已失效，请重新登录", code="token_blacklisted"
                    )
            except AuthenticationFailed:
                raise
            except Exception:
                pass
        return validated_token

    def get_user(self, validated_token):
        user = super().get_user(validated_token)
        if getattr(user, "is_deleted", 0) == 1 or getattr(user, "status", 1) == 0:
            raise AuthenticationFailed("账号已停用，请联系管理员", code="user_inactive")
        if user.lock_until and user.lock_until > timezone.now():
            raise AuthenticationFailed("账号已锁定，请稍后再试", code="user_locked")
        if int(validated_token.get("tokenVersion", 0) or 0) < current_token_version(user):
            raise AuthenticationFailed("访问令牌已失效，请重新登录", code="token_invalidated")
        return user
