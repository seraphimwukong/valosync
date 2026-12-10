"""日志可见范围（数据权限矩阵 §2）：
- 平台超管：全平台；
- 集团管理员 / 拥有本集团范围的角色：本集团；
- 其他（分公司管理员等）：当前公司及下级公司。
安全日志只对平台超管和集团级开放。
"""

from __future__ import annotations

from django.db.models import Q

from core.tenant.constants import AdminType, DataScope
from core.tenant.context import TenantContext


def _is_group_level(ctx: TenantContext) -> bool:
    return ctx.admin_type >= AdminType.GROUP or bool(
        ctx.scopes & {int(DataScope.ALL), int(DataScope.GROUP_ALL)}
    )


def log_scope_q(ctx: TenantContext) -> Q:
    from apps.system.company.models import Company

    if ctx.is_platform_admin:
        return Q()
    if _is_group_level(ctx):
        return Q(group_id=ctx.group_id)
    if ctx.company_id is None:
        return Q(pk__in=[])
    return Q(company_id__in=Company.subtree_ids(ctx.company_id, include_self=True))


def security_log_scope_q(ctx: TenantContext) -> Q:
    if ctx.is_platform_admin:
        return Q()
    if _is_group_level(ctx):
        return Q(group_id=ctx.group_id)
    return Q(pk__in=[])
