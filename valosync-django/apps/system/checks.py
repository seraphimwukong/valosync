"""启动自检：初始密码强提醒（manage.py check / runserver / check --deploy 都会执行）。

- 任何仍使用初始密码（123456）或处于“必须改密”状态的平台超管/管理员账号 → 警告；
- 生产环境（DJANGO_ENV=prod）下 admin 仍是 123456 → 错误，阻止 check --deploy 通过。
"""

from django.conf import settings
from django.core import checks

WEAK_DEFAULTS = ("123456",)


@checks.register(checks.Tags.security, deploy=False)
def check_initial_passwords(app_configs, **kwargs):
    from django.contrib.auth.hashers import check_password
    from django.db import DatabaseError

    messages = []
    try:
        from apps.system.users.models import User

        admins = (
            User.objects.filter(is_deleted=0, status=1).filter(admin_type=9)
            | User.objects.filter(is_deleted=0, status=1, is_superuser=True)
            | User.objects.filter(is_deleted=0, status=1, username="admin")
        )
        for user in admins.distinct():
            # 用无副作用的 check_password（不触发哈希升级写库）
            weak = (
                any(check_password(p, user.password) for p in WEAK_DEFAULTS)
                if user.has_usable_password()
                else False
            )
            if not weak and not user.pwd_must_change:
                continue
            reason = "仍在使用初始密码 123456" if weak else "尚未修改初始密码"
            hint = (
                "登录后在【个人中心】修改密码，或执行 python manage.py changepassword "
                + user.username
            )
            if weak and getattr(settings, "DJANGO_ENV", "dev") == "prod":
                messages.append(
                    checks.Error(
                        f"管理员账号 {user.username} {reason}", hint=hint, id="valosync.E001"
                    )
                )
            else:
                messages.append(
                    checks.Warning(
                        f"管理员账号 {user.username} {reason}", hint=hint, id="valosync.W001"
                    )
                )
    except DatabaseError:
        return []  # 库未初始化（如首次 migrate 前）时跳过
    except Exception:
        return []
    return messages
