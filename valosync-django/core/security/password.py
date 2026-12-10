"""密码策略：复杂度、历史不重复、过期提醒、统一改密入口。

所有改密路径（本人修改、管理员重置、新建用户、导入用户）都走 set_user_password()，
保证：复杂度校验 → 历史 N 次不重复 → 写哈希（argon2）→ 记录历史 → 吊销旧令牌 → 安全日志。
"""

from __future__ import annotations

import re
from datetime import timedelta

from django.core.exceptions import ValidationError
from django.utils import timezone

from core.security.policy import get_policy

_LETTER = re.compile(r"[A-Za-z]")
_DIGIT = re.compile(r"\d")
_SPECIAL = re.compile(r"[^A-Za-z0-9]")


def complexity_errors(password: str, *, group_id=None) -> list[str]:
    min_len = int(get_policy("sys.security.pwdMinLength", group_id))
    errors = []
    if len(password or "") < min_len:
        errors.append(f"密码长度至少 {min_len} 位")
    if not _LETTER.search(password or ""):
        errors.append("必须包含字母")
    if not _DIGIT.search(password or ""):
        errors.append("必须包含数字")
    if not _SPECIAL.search(password or ""):
        errors.append("必须包含特殊字符")
    if password and len(password) > 128:
        errors.append("密码长度不能超过 128 位")
    return errors


class ComplexityValidator:
    """Django AUTH_PASSWORD_VALIDATORS 用：≥8 位且同时包含字母、数字、特殊字符。"""

    def validate(self, password, user=None):
        errors = complexity_errors(password, group_id=getattr(user, "group_id", None))
        if errors:
            raise ValidationError("；".join(errors), code="password_too_weak")

    def get_help_text(self):
        return "密码至少 8 位，且必须同时包含字母、数字和特殊字符"


def assert_not_reused(user, raw_password: str) -> None:
    from django.contrib.auth.hashers import check_password

    from apps.system.users.models import PasswordHistory

    n = int(get_policy("sys.security.pwdHistory", getattr(user, "group_id", None)))
    if n <= 0:
        return
    if user.pk and user.password and user.check_password(raw_password):
        raise ValidationError(f"新密码不能与最近 {n} 次使用过的密码相同", code="password_reused")
    recent = (
        PasswordHistory.objects.filter(user_id=user.pk)
        .order_by("-create_time")
        .values_list("password", flat=True)[:n]
    )
    for hashed in recent:
        if check_password(raw_password, hashed):
            raise ValidationError(
                f"新密码不能与最近 {n} 次使用过的密码相同", code="password_reused"
            )


def set_user_password(
    user,
    raw_password: str,
    *,
    must_change: bool = False,
    request=None,
    check_history: bool = True,
    invalidate: bool = True,
) -> None:
    """统一改密入口。失败抛 django ValidationError（调用方转成业务错误）。"""
    from apps.system.users.models import PasswordHistory

    errors = complexity_errors(raw_password, group_id=getattr(user, "group_id", None))
    if errors:
        raise ValidationError("；".join(errors), code="password_too_weak")
    if check_history and user.pk:
        assert_not_reused(user, raw_password)

    user.set_password(raw_password)
    user.pwd_update_time = timezone.now()
    user.pwd_must_change = 1 if must_change else 0
    user.login_fail_count = 0
    user.lock_until = None
    if user.pk:
        user.save(
            update_fields=[
                "password",
                "pwd_update_time",
                "pwd_must_change",
                "login_fail_count",
                "lock_until",
            ]
        )
    else:
        user.save()

    PasswordHistory.objects.create(user_id=user.pk, password=user.password)
    keep = max(int(get_policy("sys.security.pwdHistory", getattr(user, "group_id", None))), 1)
    stale = list(
        PasswordHistory.objects.filter(user_id=user.pk)
        .order_by("-create_time")
        .values_list("id", flat=True)[keep:]
    )
    if stale:
        PasswordHistory.objects.filter(id__in=stale).delete()

    if invalidate and user.pk:
        from apps.auth.utils.session_utils import invalidate_user_sessions

        invalidate_user_sessions(user.pk)
    from core.audit.security import write_security_log

    write_security_log(
        "PASSWORD_CHANGED",
        request=request,
        user=user,
        risk_level=1,
        resource=f"sys_user:{user.pk}",
        detail={"must_change": must_change},
    )


def password_status(user) -> dict:
    """{mustChange, expired, expireInDays}：前端据此弹改密/提醒。"""
    days = int(get_policy("sys.security.pwdExpireDays", getattr(user, "group_id", None)))
    remind = int(get_policy("sys.security.pwdExpireRemindDays", getattr(user, "group_id", None)))
    base = user.pwd_update_time or user.date_joined
    expire_in: int | None = None
    if days > 0 and base is not None:
        expire_in = (base + timedelta(days=days) - timezone.now()).days
    return {
        "mustChange": bool(user.pwd_must_change),
        "expired": expire_in is not None and expire_in < 0,
        "expireInDays": expire_in,
        "remind": expire_in is not None and expire_in <= remind,
    }
