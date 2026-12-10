"""数据权限模块（租户化改造版）。

两层过滤，先租户后数据范围（docs/architecture/01-architecture.md §3.4）：
1. 租户层：company_id = 当前公司（强制）。
2. 数据范围层：当前公司内，按用户在该公司生效角色的并集过滤。
   1/6/7 → 公司内全部；2 → 本部门子树；3 → 本部门；5 → 自定义部门；4 → create_by = 本人。

对外保留 youlai 原有函数名（apply_data_permission / data_permission_required / DataPermission ...），
旧视图无需改调用方式即可获得租户隔离。新代码请直接用 filter_by_scope()。
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from functools import wraps

from django.db.models import Q, QuerySet

from core.tenant.constants import COMPANY_WIDE_SCOPES, DataScope, normalize_scope
from core.tenant.context import TenantContext, get_current_tenant


# ---------------------------------------------------------------------------
# 兼容 youlai 的枚举与数据结构
# ---------------------------------------------------------------------------
class DataScopeEnum:
    ALL = DataScope.ALL
    DEPT_AND_SUB = DataScope.DEPT_AND_CHILD
    DEPT = DataScope.DEPT
    SELF = DataScope.SELF
    CUSTOM = DataScope.CUSTOM
    GROUP_ALL = DataScope.GROUP_ALL
    COMPANY_AND_SUB = DataScope.COMPANY_AND_CHILD


@dataclass
class RoleDataScope:
    role_code: str
    data_scope: int
    custom_dept_ids: list[int] | None = None

    @classmethod
    def from_role(cls, role) -> RoleDataScope:
        from apps.system.roles.models import RoleDept

        custom = None
        if normalize_scope(role.data_scope) == DataScope.CUSTOM:
            custom = list(
                RoleDept.objects.filter(role_id=role.id).values_list("dept_id", flat=True)
            )
        return cls(
            role_code=role.code,
            data_scope=int(normalize_scope(role.data_scope)),
            custom_dept_ids=custom,
        )


# ---------------------------------------------------------------------------
# 上下文
# ---------------------------------------------------------------------------
def _ctx_for(user=None) -> TenantContext | None:
    """取当前请求的租户上下文；传入的 user 与上下文不是同一人时，为该用户临时解析一份（主公司）。"""
    ctx = get_current_tenant()
    if user is None:
        return ctx
    if ctx is not None and ctx.user_id == getattr(user, "id", None):
        return ctx
    if user is None or not getattr(user, "is_authenticated", False):
        return None
    from core.tenant.resolver import TenantSwitchDenied, build_tenant_context

    try:
        return build_tenant_context(user)
    except TenantSwitchDenied:
        return None


def get_user_data_scopes(user) -> list[RoleDataScope]:
    ctx = _ctx_for(user)
    if ctx is None:
        return []
    if ctx.is_platform_admin:
        return [RoleDataScope(role_code="SUPER", data_scope=int(DataScope.ALL))]
    custom = sorted(ctx.custom_dept_ids)
    result = []
    for code, scope in zip(ctx.role_codes, _scopes_of_roles(ctx)):
        result.append(
            RoleDataScope(
                role_code=code,
                data_scope=scope,
                custom_dept_ids=custom if scope == DataScope.CUSTOM else None,
            )
        )
    if not result and ctx.scopes:
        result = [RoleDataScope(role_code="USER", data_scope=s) for s in ctx.scopes]
    return result


def _scopes_of_roles(ctx: TenantContext) -> list[int]:
    from apps.system.roles.models import Role

    scope_by_id = dict(Role.objects.filter(id__in=ctx.role_ids).values_list("id", "data_scope"))
    return [int(normalize_scope(scope_by_id.get(rid))) for rid in ctx.role_ids]


def has_all_data_scope(data_scopes: list[RoleDataScope]) -> bool:
    return any(ds.data_scope in COMPANY_WIDE_SCOPES for ds in data_scopes)


def get_dept_and_sub_ids(dept_id: int) -> list[int]:
    from apps.system.dept.models import Department

    return Department.subtree_ids(dept_id, include_self=True)


# ---------------------------------------------------------------------------
# 核心：filter_by_scope
# ---------------------------------------------------------------------------
def _model_has_field(qs: QuerySet, name: str) -> bool:
    try:
        qs.model._meta.get_field(name)
        return True
    except Exception:
        # dept_id 这类 FK attname
        return any(getattr(f, "attname", None) == name for f in qs.model._meta.concrete_fields)


def scope_q(
    ctx: TenantContext, *, dept_field: str = "dept_id", owner_field: str = "create_by"
) -> Q | None:
    """数据范围层的 Q；返回 None 表示公司内不再过滤。"""
    if ctx.sees_whole_company:
        return None
    q = Q(pk__in=[])
    for s in ctx.scopes:
        if s == DataScope.DEPT_AND_CHILD and ctx.dept_id:
            q |= Q(**{f"{dept_field}__in": get_dept_and_sub_ids(ctx.dept_id)})
        elif s == DataScope.DEPT and ctx.dept_id:
            q |= Q(**{dept_field: ctx.dept_id})
        elif s == DataScope.CUSTOM and ctx.custom_dept_ids:
            q |= Q(**{f"{dept_field}__in": list(ctx.custom_dept_ids)})
        elif s == DataScope.SELF:
            q |= Q(**{owner_field: ctx.user_id})
    return q


def filter_by_scope(
    qs: QuerySet,
    user=None,
    ctx: TenantContext | None = None,
    *,
    dept_field: str = "dept_id",
    owner_field: str = "create_by",
    company_field: str | None = "company_id",
    with_deleted: bool = False,
) -> QuerySet:
    ctx = ctx or _ctx_for(user)
    if ctx is None:
        return qs.none()
    if company_field and _model_has_field(qs, company_field):
        if ctx.company_id is None:
            return qs.none()
        qs = qs.filter(**{company_field: ctx.company_id})
    if not with_deleted and _model_has_field(qs, "is_deleted"):
        qs = qs.filter(is_deleted=0)
    q = scope_q(ctx, dept_field=dept_field, owner_field=owner_field)
    return qs if q is None else qs.filter(q)


# ---------------------------------------------------------------------------
# youlai 兼容 API
# ---------------------------------------------------------------------------
class DataPermissionHandler:
    @staticmethod
    def build_q_expression(
        data_scopes,
        dept_field="dept_id",
        user_field="id",
        current_user_id=None,
        current_dept_id=None,
    ) -> Q:
        ctx = get_current_tenant()
        if ctx is None:
            return Q(pk__in=[])
        q = scope_q(ctx, dept_field=dept_field, owner_field=user_field)
        return Q() if q is None else q


def apply_data_permission(
    queryset: QuerySet, user, dept_field: str = "dept_id", user_field: str = "id"
) -> QuerySet:
    return filter_by_scope(queryset, user=user, dept_field=dept_field, owner_field=user_field)


class DataPermission:
    """视图方法装饰器：声明本接口启用数据权限及字段映射（BaseViewSet.filter_queryset 读取）。"""

    def __init__(self, dept_field: str = "dept_id", user_field: str = "create_by"):
        self.dept_field = dept_field
        self.user_field = user_field

    def __call__(self, func: Callable) -> Callable:
        @wraps(func)
        def wrapper(view, request, *args, **kwargs):
            request._data_permission_config = {
                "dept_field": self.dept_field,
                "user_field": self.user_field,
            }
            return func(view, request, *args, **kwargs)

        return wrapper


class SkipDataPermission:
    def __call__(self, func: Callable) -> Callable:
        @wraps(func)
        def wrapper(view, request, *args, **kwargs):
            request._skip_data_permission = True
            return func(view, request, *args, **kwargs)

        return wrapper


def company_member_user_ids(company_id: int) -> QuerySet:
    from apps.system.users.models import UserCompany

    return UserCompany.objects.filter(company_id=company_id, status=1).values_list(
        "user_id", flat=True
    )


def get_viewable_user_ids(user) -> list[int]:
    """当前公司内可见的用户 ID（公司成员 = sys_user_company，含兼职）。始终返回列表，不再返回 "all"。"""
    from apps.system.users.models import User, UserCompany

    ctx = _ctx_for(user)
    if ctx is None or ctx.company_id is None:
        return [getattr(user, "id", 0)] if user is not None else []

    members = UserCompany.objects.filter(company_id=ctx.company_id, status=1)
    if ctx.sees_whole_company:
        ids = set(members.values_list("user_id", flat=True))
    else:
        ids = set()
        for s in ctx.scopes:
            if s == DataScope.DEPT_AND_CHILD and ctx.dept_id:
                ids.update(
                    members.filter(dept_id__in=get_dept_and_sub_ids(ctx.dept_id)).values_list(
                        "user_id", flat=True
                    )
                )
            elif s == DataScope.DEPT and ctx.dept_id:
                ids.update(members.filter(dept_id=ctx.dept_id).values_list("user_id", flat=True))
            elif s == DataScope.CUSTOM and ctx.custom_dept_ids:
                ids.update(
                    members.filter(dept_id__in=list(ctx.custom_dept_ids)).values_list(
                        "user_id", flat=True
                    )
                )
            elif s == DataScope.SELF:
                ids.update(
                    User.objects.filter(
                        create_by=ctx.user_id, id__in=members.values_list("user_id", flat=True)
                    ).values_list("id", flat=True)
                )
        ids.add(ctx.user_id)
    alive = User.objects.filter(id__in=ids, is_deleted=0).values_list("id", flat=True)
    return list(alive)


def has_permission_to_user(current_user, target_user_id: int) -> bool:
    if current_user is None:
        return False
    if getattr(current_user, "id", None) == target_user_id:
        return True
    return int(target_user_id) in set(get_viewable_user_ids(current_user))


def data_permission_required(user_or_token, operation: str = None, target_user_id: int = None):
    """youlai 原入口：select 返回可见用户 ID 列表；add/update/delete 返回 bool。"""
    from rest_framework.exceptions import ValidationError

    from apps.system.users.models import User

    user = user_or_token
    if isinstance(user_or_token, str) and user_or_token:
        from rest_framework_simplejwt.tokens import AccessToken

        try:
            token = AccessToken(user_or_token.split(" ")[-1])
            user = User.objects.get(id=token.get("user_id"))
        except User.DoesNotExist:
            raise ValidationError({"code": "A0201", "msg": "用户不存在"})
        except Exception as exc:
            raise ValidationError({"code": "A0230", "msg": f"令牌解析失败: {exc}"})

    if user is None:
        return [] if operation == "select" else False
    if getattr(user, "is_deleted", 0) == 1:
        raise ValidationError({"code": "A0301", "msg": "用户已删除"})
    if getattr(user, "status", 1) == 0:
        raise ValidationError({"code": "A0301", "msg": "用户已禁用"})

    if operation == "select":
        return get_viewable_user_ids(user)
    if operation in ("add", "update", "delete"):
        if target_user_id is None:
            raise ValidationError({"code": "A0402", "msg": "未提供目标用户ID"})
        return has_permission_to_user(user, target_user_id)
    raise ValidationError({"code": "A0402", "msg": f"不支持的操作: {operation}"})


__all__ = [
    "DataScopeEnum",
    "RoleDataScope",
    "DataPermission",
    "SkipDataPermission",
    "DataPermissionHandler",
    "apply_data_permission",
    "data_permission_required",
    "filter_by_scope",
    "scope_q",
    "get_user_data_scopes",
    "get_viewable_user_ids",
    "has_all_data_scope",
    "has_permission_to_user",
    "get_dept_and_sub_ids",
    "company_member_user_ids",
]
