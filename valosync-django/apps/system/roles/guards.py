"""角色的租户边界校验。"""

from __future__ import annotations

from collections.abc import Iterable

from django.db.models import Q

from core.exceptions.business import BusinessException
from core.tenant.constants import SCOPE_RANK, AdminType, DataScope, normalize_scope
from core.tenant.context import TenantContext, require_current_tenant
from core.tenant.resolver import visible_role_q

# 只允许平台超管分配/查看的内置角色
PLATFORM_ROLE_CODES = ("ROOT", "ADMIN")


def visible_roles_q(ctx: TenantContext) -> Q:
    q = visible_role_q(ctx)
    if not ctx.is_platform_admin:
        q &= ~Q(group_id__isnull=True, code__in=PLATFORM_ROLE_CODES)
    return q


def assert_role_manageable(role, ctx: TenantContext | None = None) -> None:
    """能否编辑/删除/授权该角色：平台内置角色只有平台超管能改；公司私有角色只能本公司管理员改。"""
    ctx = ctx or require_current_tenant()
    if ctx.is_platform_admin:
        return
    if role.group_id is None:
        raise BusinessException("平台内置角色不允许修改", code="A0301", status=403)
    if role.group_id != ctx.group_id:
        raise BusinessException("无权操作其他集团的角色", code="A0301", status=403)
    if (
        role.company_id is not None
        and role.company_id != ctx.company_id
        and ctx.admin_type < AdminType.GROUP
    ):
        raise BusinessException("无权操作其他公司的角色", code="A0301", status=403)


def assert_scope_grantable(data_scope, ctx: TenantContext | None = None) -> None:
    """不能授予比自己更宽的数据范围；非平台用户不能授予 1（全部）。"""
    if data_scope in (None, ""):
        return
    ctx = ctx or require_current_tenant()
    target = normalize_scope(data_scope)
    if ctx.is_platform_admin:
        return
    if target == DataScope.ALL:
        raise BusinessException("非平台管理员不能授予“全部数据”范围", code="A0301", status=403)
    mine = ctx.widest_scope()
    if SCOPE_RANK[target] < SCOPE_RANK[mine]:
        raise BusinessException(
            f"不能授予高于自身的数据范围（当前最高：{mine.label}）", code="A0301", status=403
        )


def new_role_owner(ctx: TenantContext | None = None) -> dict:
    """新建角色归属：平台超管/集团管理员 → 集团级；其余 → 当前公司私有。"""
    ctx = ctx or require_current_tenant()
    if ctx.is_platform_admin or ctx.admin_type >= AdminType.GROUP:
        return {"group_id": ctx.group_id, "company_id": None}
    return {"group_id": ctx.group_id, "company_id": ctx.company_id}


def assert_roles_assignable(role_ids: Iterable, ctx: TenantContext | None = None) -> list[int]:
    """给用户分配角色时：角色必须在可见范围内，且数据范围不超过操作者。"""
    from apps.system.roles.models import Role

    ctx = ctx or require_current_tenant()
    ids = sorted({int(r) for r in (role_ids or []) if str(r).strip()})
    if not ids:
        return []
    roles = list(Role.objects.filter(visible_roles_q(ctx), id__in=ids, is_deleted=0))
    if len(roles) != len(ids):
        raise BusinessException("包含不存在或无权分配的角色", code="A0301", status=403)
    for role in roles:
        assert_scope_grantable(role.data_scope, ctx)
    return ids


def assert_menus_grantable(menu_ids: Iterable[int], ctx: TenantContext | None = None) -> list[int]:
    """非平台用户只能把自己拥有的、非平台专属的菜单授给角色（防止提权）。"""
    from apps.system.menus.models import Menu
    from apps.system.roles.models import RoleMenu

    ctx = ctx or require_current_tenant()
    ids = sorted({int(m) for m in menu_ids})
    if ctx.is_platform_admin or not ids:
        return ids
    own = set(RoleMenu.objects.filter(role_id__in=ctx.role_ids).values_list("menu_id", flat=True))
    platform_only = set(
        Menu.objects.filter(id__in=ids, platform_only=1).values_list("id", flat=True)
    )
    illegal = [m for m in ids if m not in own or m in platform_only]
    if illegal:
        raise BusinessException(
            "包含无权授予的菜单权限", code="A0301", status=403, data={"menuIds": illegal}
        )
    return ids
