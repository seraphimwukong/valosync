"""租户上下文解析：根据用户 + 请求头算出当前集团/公司、生效角色、数据范围、可切换公司。

口径与 scripts/db/verify_dev.sql、docs/architecture/03-data-scope-matrix.md 保持一致。
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass

from django.db.models import Q

from core.tenant.constants import AdminType, DataScope, normalize_scope
from core.tenant.context import TenantContext


class TenantSwitchDenied(Exception):
    """请求的集团/公司不在用户可访问范围内。"""

    def __init__(self, msg: str, *, target_company_id=None, target_group_id=None):
        super().__init__(msg)
        self.msg = msg
        self.target_company_id = target_company_id
        self.target_group_id = target_group_id


class TenantHeaderInvalid(Exception):
    pass


@dataclass
class _RoleRow:
    id: int
    code: str
    data_scope: int | None
    group_id: int | None
    company_id: int | None
    effective_company_id: int | None  # sys_user_role.company_id


def parse_id_header(value) -> int | None:
    if value is None:
        return None
    value = str(value).strip()
    if value == "" or value.lower() in {"null", "undefined"}:
        return None
    if not value.isdigit():
        raise TenantHeaderInvalid("X-Company-ID / X-Group-ID 必须是数字")
    return int(value)


def _load_user_roles(user_id: int) -> list[_RoleRow]:
    from apps.system.users.models import UserRole

    rows = UserRole.objects.filter(user_id=user_id, role__is_deleted=0, role__status=1).values_list(
        "role_id",
        "role__code",
        "role__data_scope",
        "role__group_id",
        "role__company_id",
        "company_id",
    )
    return [_RoleRow(*r) for r in rows]


def _roles_effective_in(
    roles: Iterable[_RoleRow], group_id: int | None, company_id: int | None
) -> list[_RoleRow]:
    result = []
    for r in roles:
        if r.effective_company_id is not None and r.effective_company_id != company_id:
            continue
        if r.group_id is not None and r.group_id != group_id:
            continue
        if r.company_id is not None and r.company_id != company_id:
            continue
        result.append(r)
    return result


def switchable_company_ids(user, roles: list[_RoleRow] | None = None) -> frozenset[int] | None:
    """None 表示全平台（平台超管）。"""
    from apps.system.company.models import Company
    from apps.system.users.models import UserCompany

    if user.is_superuser or user.admin_type == AdminType.PLATFORM:
        return None

    ids: set[int] = set(
        UserCompany.objects.filter(user_id=user.id, status=1).values_list("company_id", flat=True)
    )
    if user.company_id:
        ids.add(int(user.company_id))

    if roles is None:
        roles = _load_user_roles(user.id)
    scopes = {normalize_scope(r.data_scope) for r in roles}
    if user.data_scope is not None:
        scopes = {normalize_scope(user.data_scope)}

    if user.group_id and (DataScope.ALL in scopes or DataScope.GROUP_ALL in scopes):
        ids.update(
            Company.objects.filter(group_id=user.group_id, is_deleted=0, status=1).values_list(
                "id", flat=True
            )
        )
    elif DataScope.COMPANY_AND_CHILD in scopes and user.company_id:
        ids.update(Company.subtree_ids(int(user.company_id), include_self=True))

    # 只保留仍然有效的公司
    alive = set(
        Company.objects.filter(id__in=ids, is_deleted=0, status=1).values_list("id", flat=True)
    )
    return frozenset(int(i) for i in alive)


def _dept_in_company(user, company_id: int | None) -> int | None:
    from apps.system.users.models import UserCompany

    if company_id is None:
        return None
    link = (
        UserCompany.objects.filter(user_id=user.id, company_id=company_id)
        .values_list("dept_id", flat=True)
        .first()
    )
    if link:
        return int(link)
    if user.company_id and int(user.company_id) == int(company_id):
        return user.dept_id
    return None


def build_tenant_context(
    user,
    *,
    requested_company_id: int | None = None,
    requested_group_id: int | None = None,
    trace_id: str = "",
    ip: str = "",
) -> TenantContext:
    from apps.system.company.models import Company
    from apps.system.roles.models import RoleDept

    is_platform = bool(user.is_superuser) or user.admin_type == AdminType.PLATFORM

    if requested_group_id is not None and not is_platform and requested_group_id != user.group_id:
        raise TenantSwitchDenied("无权访问其他集团", target_group_id=requested_group_id)

    target_company_id = requested_company_id
    if (
        target_company_id is None
        and requested_group_id is not None
        and requested_group_id != user.group_id
    ):
        # 平台超管只指定了集团：进入该集团的第一家顶级公司
        target_company_id = (
            Company.objects.filter(group_id=requested_group_id, parent_id=0, is_deleted=0, status=1)
            .order_by("sort", "id")
            .values_list("id", flat=True)
            .first()
        )
        if target_company_id is None:
            raise TenantSwitchDenied("目标集团下没有可用公司", target_group_id=requested_group_id)
    if target_company_id is None:
        target_company_id = user.company_id

    group_id = user.group_id
    if target_company_id is not None:
        company = (
            Company.objects.filter(id=target_company_id, is_deleted=0)
            .values("group_id", "status")
            .first()
        )
        if company is None or (company["status"] != 1 and not is_platform):
            raise TenantSwitchDenied("目标公司不存在或已停用", target_company_id=target_company_id)
        group_id = company["group_id"]
        if requested_group_id is not None and requested_group_id != group_id:
            raise TenantSwitchDenied(
                "X-Group-ID 与 X-Company-ID 不匹配",
                target_company_id=target_company_id,
                target_group_id=requested_group_id,
            )

    roles = _load_user_roles(user.id)
    switchable = switchable_company_ids(user, roles)
    if (
        target_company_id is not None
        and switchable is not None
        and int(target_company_id) not in switchable
    ):
        raise TenantSwitchDenied(
            "无权访问该公司", target_company_id=target_company_id, target_group_id=group_id
        )

    effective = _roles_effective_in(roles, group_id, target_company_id)
    if user.data_scope is not None:
        scopes = {int(normalize_scope(user.data_scope))}
    else:
        scopes = {int(normalize_scope(r.data_scope)) for r in effective}
    if is_platform:
        scopes.add(int(DataScope.ALL))

    custom_role_ids = [r.id for r in effective if normalize_scope(r.data_scope) == DataScope.CUSTOM]
    custom_dept_ids: frozenset[int] = frozenset()
    if custom_role_ids:
        custom_dept_ids = frozenset(
            RoleDept.objects.filter(role_id__in=custom_role_ids).values_list("dept_id", flat=True)
        )

    return TenantContext(
        user_id=user.id,
        username=user.username,
        group_id=group_id,
        company_id=int(target_company_id) if target_company_id is not None else None,
        dept_id=_dept_in_company(user, target_company_id),
        home_company_id=int(user.company_id) if user.company_id else None,
        is_superuser=bool(user.is_superuser),
        admin_type=int(user.admin_type or 0),
        role_ids=tuple(r.id for r in effective),
        role_codes=tuple(r.code for r in effective),
        scopes=frozenset(scopes),
        custom_dept_ids=custom_dept_ids,
        switchable_company_ids=switchable,
        pwd_must_change=bool(getattr(user, "pwd_must_change", 0)),
        trace_id=trace_id,
        ip=ip,
    )


def visible_role_q(ctx: TenantContext) -> Q:
    """当前上下文可见/可分配的角色范围：平台内置 + 本集团角色 + 当前公司私有角色。"""
    q = Q(group_id__isnull=True)
    if ctx.group_id is not None:
        q |= Q(group_id=ctx.group_id, company_id__isnull=True)
        if ctx.company_id is not None:
            q |= Q(group_id=ctx.group_id, company_id=ctx.company_id)
    return q
