"""平台-认证序列化器。"""

from datetime import timedelta

from django.conf import settings
from django.contrib.auth import get_user_model
from django_redis import get_redis_connection
from rest_framework.exceptions import AuthenticationFailed, ValidationError
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer, TokenRefreshSerializer
from rest_framework_simplejwt.tokens import RefreshToken

User = get_user_model()


class CustomTokenObtainPairSerializer(TokenObtainPairSerializer):
    @classmethod
    def get_token(cls, user):
        """在基础 JWT 上附加自定义声明"""
        from apps.auth.utils.auth_utils import apply_custom_claims

        token = super().get_token(user)
        apply_custom_claims(token, user)
        return token

    def validate(self, attrs):
        if getattr(settings, "CAPTCHA_ENABLED", True):
            captcha_key = self.initial_data.get("captchaId")
            captcha_code = self.initial_data.get("captchaCode")
            if not captcha_key or not captcha_code:
                raise ValidationError(
                    {"code": "A0410", "msg": "缺少验证码信息（captchaId/captchaCode）"}
                )

            redis_conn = get_redis_connection("default")
            redis_key = f"captcha:image:{captcha_key}"
            # 原子取删：无论校验成败验证码都作废，且并发请求只有一个能取到值
            stored_value = redis_conn.getdel(redis_key)
            if not stored_value:
                raise ValidationError({"code": "A0242", "msg": "用户验证码过期"})

            if captcha_code.lower() != stored_value.decode("utf-8").lower():
                raise ValidationError({"code": "A0240", "msg": "验证码错误"})

        # 检查用户状态 + 登录失败锁定
        from django.utils import timezone

        from core.security.policy import get_policy

        username = attrs.get("username")
        candidate = User.objects.filter(username=username).first()
        if candidate is not None:
            if candidate.is_deleted == 1:
                raise ValidationError(
                    {"code": "A0210", "msg": "用户名或密码错误"}
                )  # 不暴露账号是否存在
            if candidate.status == 0:
                raise ValidationError({"code": "A0202", "msg": "用户账户被冻结"})
            if candidate.lock_until and candidate.lock_until > timezone.now():
                minutes = max(
                    1, int((candidate.lock_until - timezone.now()).total_seconds() // 60) + 1
                )
                raise ValidationError(
                    {
                        "code": "A0211",
                        "msg": f"连续登录失败次数过多，账号已锁定，请 {minutes} 分钟后再试",
                    }
                )

        try:
            data = super().validate(attrs)
        except AuthenticationFailed:
            if candidate is not None:
                _register_login_failure(candidate, self.context.get("request"))
                candidate.refresh_from_db(fields=["login_fail_count", "lock_until"])
                if candidate.lock_until and candidate.lock_until > timezone.now():
                    lock_minutes = int(get_policy("sys.security.lockMinutes", candidate.group_id))
                    raise ValidationError(
                        {
                            "code": "A0211",
                            "msg": f"连续登录失败次数过多，账号已锁定 {lock_minutes} 分钟",
                        }
                    )
                max_fail = int(get_policy("sys.security.loginMaxFail", candidate.group_id))
                left = max(0, max_fail - int(candidate.login_fail_count))
                raise ValidationError(
                    {"code": "A0210", "msg": f"用户名或密码错误，还可尝试 {left} 次"}
                )
            raise ValidationError({"code": "A0210", "msg": "用户名或密码错误"})

        # 登录成功：清零失败计数
        if self.user.login_fail_count or self.user.lock_until:
            User.objects.filter(id=self.user.id).update(login_fail_count=0, lock_until=None)
        from core.security.password import password_status

        pwd = password_status(self.user)

        session_type = getattr(settings, "SESSION_TYPE", "jwt")

        # JWT 会话模式
        if session_type != "redis-token":
            token_type = "Bearer"
            access_token = data.get("access")
            refresh_token = data.get("refresh")
            access_token_lifetime = settings.SIMPLE_JWT.get(
                "ACCESS_TOKEN_LIFETIME", timedelta(minutes=5)
            )
            expires_in = int(access_token_lifetime.total_seconds())

            return {
                "code": "00000",
                "data": {
                    "tokenType": token_type,
                    "accessToken": access_token,
                    "refreshToken": refresh_token,
                    "expiresIn": expires_in,
                    # 前端据此：mustChange=true 强制跳改密页；remind=true 弹过期提醒
                    "pwdMustChange": pwd["mustChange"],
                    "pwdExpireInDays": pwd["expireInDays"],
                    "pwdRemind": pwd["remind"],
                },
                "msg": "成功",
            }

        # Redis 会话模式
        import uuid

        redis_conn = get_redis_connection("default")

        user = self.user
        user_id = user.id

        access_token = uuid.uuid4().hex
        refresh_token = uuid.uuid4().hex

        access_token_lifetime = settings.SIMPLE_JWT.get(
            "ACCESS_TOKEN_LIFETIME", timedelta(minutes=5)
        )
        refresh_token_lifetime = settings.SIMPLE_JWT.get(
            "REFRESH_TOKEN_LIFETIME", timedelta(days=30)
        )
        access_expires_in = int(access_token_lifetime.total_seconds())
        refresh_expires_in = int(refresh_token_lifetime.total_seconds())

        from core.permissions.data_scope import get_user_data_scopes

        data_scopes = get_user_data_scopes(user)
        roles = list(user.roles.values_list("code", flat=True))

        online_user = {
            "userId": user_id,
            "username": user.username,
            "deptId": getattr(user, "dept_id", None),
            "dataScopes": [
                {
                    "roleCode": ds.role_code,
                    "dataScope": ds.data_scope,
                    "customDeptIds": ds.custom_dept_ids,
                }
                for ds in data_scopes
            ],
            "roles": roles,
        }

        redis_conn.setex(f"auth:token:access:{access_token}", access_expires_in, str(online_user))
        redis_conn.setex(
            f"auth:token:refresh:{refresh_token}", refresh_expires_in, str(online_user)
        )
        redis_conn.setex(f"auth:user:access:{user_id}", access_expires_in, access_token)
        redis_conn.setex(f"auth:user:refresh:{user_id}", refresh_expires_in, refresh_token)

        return {
            "code": "00000",
            "data": {
                "tokenType": "Bearer",
                "accessToken": access_token,
                "refreshToken": refresh_token,
                "expiresIn": access_expires_in,
                "pwdMustChange": pwd["mustChange"],
                "pwdExpireInDays": pwd["expireInDays"],
                "pwdRemind": pwd["remind"],
            },
            "msg": "成功",
        }


class CustomTokenRefreshSerializer(TokenRefreshSerializer):
    """刷新令牌轮换 + 重放检测。

    - 每次刷新都签发新的 refresh，旧 refresh 的 jti 立即进黑名单；
    - 已进黑名单的 refresh 再次出现 = 被盗用重放：吊销该用户全部会话（令牌版本 +1）并写高风险安全日志；
    - 刷新时同样校验令牌版本号、账号状态，并保留原令牌里的当前公司（cid）。
    """

    def validate(self, attrs):
        from django.utils import timezone

        from apps.auth.utils.auth_utils import apply_custom_claims
        from apps.auth.utils.jwt_authentication import current_token_version
        from apps.auth.utils.session_utils import invalidate_user_sessions
        from core.audit.security import write_login_log, write_security_log
        from core.tenant.constants import CLAIM_COMPANY, CLAIM_GROUP

        request = self.context.get("request")
        try:
            old = RefreshToken(attrs["refresh"])
        except TokenError:
            raise ValidationError({"code": "A0231", "msg": "刷新令牌无效或已过期"})

        user_id = old.get("user_id")
        jti = old.get("jti")
        redis_conn = get_redis_connection("default")
        if jti and redis_conn.exists(f"auth:token:blacklist:{jti}"):
            user = User.objects.filter(id=user_id).first()
            if user is not None:
                invalidate_user_sessions(user.id)
                write_security_log(
                    "TOKEN_REUSE",
                    request=request,
                    user=user,
                    risk_level=3,
                    resource=f"refresh:{jti}",
                    detail={"action": "all_sessions_revoked"},
                )
            raise ValidationError({"code": "A0231", "msg": "刷新令牌已失效，请重新登录"})

        user = User.objects.filter(id=user_id).first()
        if user is None or user.is_deleted == 1 or user.status == 0:
            raise ValidationError({"code": "A0231", "msg": "账号不可用，请重新登录"})
        if user.lock_until and user.lock_until > timezone.now():
            raise ValidationError({"code": "A0231", "msg": "账号已锁定，请稍后再试"})
        if int(old.get("tokenVersion", 0) or 0) < current_token_version(user):
            raise ValidationError({"code": "A0231", "msg": "登录状态已失效，请重新登录"})

        # 旧 refresh 进黑名单（剩余有效期）
        remaining = int(old["exp"] - timezone.now().timestamp())
        if jti and remaining > 0:
            redis_conn.setex(f"auth:token:blacklist:{jti}", remaining, "1")

        new_refresh = RefreshToken.for_user(user)
        apply_custom_claims(
            new_refresh, user, company_id=old.get(CLAIM_COMPANY), group_id=old.get(CLAIM_GROUP)
        )
        write_login_log(
            request=request, user=user, event=3, status=1, login_type="refresh", msg="刷新令牌"
        )
        return {
            "code": "00000",
            "data": {
                "tokenType": "Bearer",
                "accessToken": str(new_refresh.access_token),
                "refreshToken": str(new_refresh),
                "expiresIn": int(settings.SIMPLE_JWT.get("ACCESS_TOKEN_LIFETIME").total_seconds()),
            },
            "msg": "成功",
        }


def _register_login_failure(user, request) -> None:
    """失败计数 +1；达到阈值锁定并写安全日志。用 F 表达式原子递增，防并发绕过。"""
    from datetime import timedelta

    from django.db.models import F
    from django.utils import timezone

    from core.audit.security import write_security_log
    from core.security.policy import get_policy

    max_fail = int(get_policy("sys.security.loginMaxFail", user.group_id))
    lock_minutes = int(get_policy("sys.security.lockMinutes", user.group_id))
    User.objects.filter(id=user.id).update(login_fail_count=F("login_fail_count") + 1)
    count = User.objects.filter(id=user.id).values_list("login_fail_count", flat=True).first() or 0
    if count >= max_fail:
        User.objects.filter(id=user.id).update(
            lock_until=timezone.now() + timedelta(minutes=lock_minutes), login_fail_count=0
        )
        write_security_log(
            "ACCOUNT_LOCKED",
            request=request,
            user=user,
            risk_level=3,
            resource=f"sys_user:{user.id}",
            detail={"fail_count": count, "lock_minutes": lock_minutes},
        )


__all__ = [
    "CustomTokenObtainPairSerializer",
    "CustomTokenRefreshSerializer",
]
