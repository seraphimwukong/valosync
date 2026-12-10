"""安全策略参数：优先取 sys_config（集团覆盖 > 平台），缓存 60 秒；取不到用默认值。

可在【系统配置】里调整，无需重启：
  sys.security.pwdMinLength / pwdExpireDays / pwdHistory / loginMaxFail / lockMinutes
  sys.upload.maxSizeMb / allowedExt
"""

from __future__ import annotations

from django.core.cache import cache

DEFAULTS = {
    "sys.security.pwdMinLength": 8,
    "sys.security.pwdExpireDays": 90,
    "sys.security.pwdExpireRemindDays": 7,
    "sys.security.pwdHistory": 3,
    "sys.security.loginMaxFail": 5,
    "sys.security.lockMinutes": 30,
    "sys.upload.maxSizeMb": 20,
    "sys.upload.allowedExt": "jpg,jpeg,png,gif,webp,pdf,doc,docx,xls,xlsx,csv,txt,zip",
}
_TTL = 60


def get_policy(key: str, group_id=None):
    default = DEFAULTS.get(key)
    cache_key = f"sec:policy:{group_id or 0}:{key}"
    try:
        cached = cache.get(cache_key)
    except Exception:
        cached = None
    if cached is not None:
        return cached
    value = default
    try:
        from django.db.models import Q

        from apps.system.configs.models import SysConfig

        q = Q(group_id__isnull=True)
        if group_id:
            q |= Q(group_id=group_id)
        rows = list(
            SysConfig.objects.filter(q, config_key=key, is_deleted=0).values_list(
                "group_id", "config_value"
            )
        )
        rows.sort(key=lambda r: r[0] is None)  # 集团覆盖优先
        if rows and rows[0][1] not in (None, ""):
            raw = rows[0][1]
            value = int(raw) if isinstance(default, int) else raw
    except Exception:
        value = default
    try:
        cache.set(cache_key, value, _TTL)
    except Exception:
        pass
    return value
