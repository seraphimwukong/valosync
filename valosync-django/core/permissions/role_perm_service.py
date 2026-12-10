"""角色权限缓存（按角色 ID）。

youlai 原实现按角色编码缓存；集团化后不同集团可以有同编码的角色，按编码缓存会串权限，
所以改为 Redis Hash `system:role:perms:v2`，field = 角色 ID。保留按编码的旧函数名作为兼容入口
（编码只在当前租户可见的角色范围内解析）。
"""

from __future__ import annotations

import json
from collections.abc import Iterable
from typing import Any

from django.db.models import Q

from apps.system.menus.models import Menu
from apps.system.roles.models import Role

ROLE_PERMS_CACHE_KEY = "system:role:perms:v2"


def _get_redis_client():
    from django_redis import get_redis_connection

    return get_redis_connection("default")


def _normalize_perms(perms: Any) -> list[str]:
    if perms is None:
        return []
    if isinstance(perms, str):
        return [perms]
    if isinstance(perms, (list, tuple, set)):
        return [str(p) for p in perms if p]
    return [str(perms)]


def get_role_perms_from_db_by_ids(role_ids: Iterable[int]) -> dict[int, list[str]]:
    role_ids = [int(r) for r in role_ids]
    if not role_ids:
        return {}
    alive_ids = set(
        Role.objects.filter(id__in=role_ids, is_deleted=0, status=1).values_list("id", flat=True)
    )
    result: dict[int, list[str]] = {rid: [] for rid in role_ids}
    rows = (
        Menu.objects.filter(rolemenu__role_id__in=alive_ids, type="B")
        .exclude(Q(perm__isnull=True) | Q(perm=""))
        .values_list("rolemenu__role_id", "perm")
    )
    for rid, perm in rows:
        result.setdefault(rid, []).append(perm)
    return {rid: sorted(set(p)) for rid, p in result.items()}


def get_role_perms_by_ids(role_ids: Iterable[int]) -> list[str]:
    role_ids = [int(r) for r in role_ids]
    if not role_ids:
        return []
    perms: set[str] = set()
    try:
        client = _get_redis_client()
        missing = []
        cached = client.hmget(ROLE_PERMS_CACHE_KEY, [str(r) for r in role_ids])
        for rid, raw in zip(role_ids, cached):
            if raw:
                perms.update(json.loads(raw))
            else:
                missing.append(rid)
        if missing:
            fresh = get_role_perms_from_db_by_ids(missing)
            for rid in missing:
                p = fresh.get(rid, [])
                perms.update(p)
                client.hset(ROLE_PERMS_CACHE_KEY, str(rid), json.dumps(p))
    except Exception:
        for p in get_role_perms_from_db_by_ids(role_ids).values():
            perms.update(p)
    return sorted(perms)


def refresh_role_perms_cache_by_ids(role_ids: Iterable[int]) -> None:
    role_ids = [int(r) for r in role_ids]
    if not role_ids:
        return
    try:
        client = _get_redis_client()
        fresh = get_role_perms_from_db_by_ids(role_ids)
        for rid in role_ids:
            client.hset(ROLE_PERMS_CACHE_KEY, str(rid), json.dumps(fresh.get(rid, [])))
    except Exception:
        pass


# ---- 兼容旧接口（按编码） ----
def _role_ids_for_codes(role_codes: Iterable[str]) -> list[int]:
    from core.tenant.context import get_current_tenant
    from core.tenant.resolver import visible_role_q

    codes = [c for c in role_codes if c]
    if not codes:
        return []
    qs = Role.objects.filter(code__in=codes, is_deleted=0)
    ctx = get_current_tenant()
    if ctx is not None:
        qs = qs.filter(visible_role_q(ctx))
    return list(qs.values_list("id", flat=True))


def get_role_perms_from_db(role_codes: list[str]) -> dict[str, list[str]]:
    result: dict[str, list[str]] = {c: [] for c in role_codes}
    rows = Role.objects.filter(id__in=_role_ids_for_codes(role_codes)).values_list("id", "code")
    by_id = get_role_perms_from_db_by_ids([r[0] for r in rows])
    for rid, code in rows:
        result.setdefault(code, [])
        result[code] = sorted(set(result[code]) | set(by_id.get(rid, [])))
    return result


def get_role_perms(role_codes: list[str]) -> list[str]:
    return get_role_perms_by_ids(_role_ids_for_codes(role_codes))


def refresh_role_perms_cache(role_code: str) -> None:
    ids = list(Role.objects.filter(code=role_code).values_list("id", flat=True))
    refresh_role_perms_cache_by_ids(ids)


def refresh_role_perms_cache_batch(role_codes: list[str]) -> None:
    ids = list(Role.objects.filter(code__in=list(role_codes)).values_list("id", flat=True))
    refresh_role_perms_cache_by_ids(ids)
