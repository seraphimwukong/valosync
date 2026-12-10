"""按钮级功能权限（HasPerm）。

与 youlai 一致：视图方法用 @permission_required(["sys:user:create"]) 声明所需权限，支持通配符。
集团化后，角色取“用户在当前公司生效的角色”（TenantContext.role_ids），而不是用户全部角色。
"""

from __future__ import annotations

import fnmatch

from rest_framework.exceptions import NotAuthenticated, PermissionDenied
from rest_framework.permissions import BasePermission

from core.permissions.role_perm_service import _normalize_perms, get_role_perms_by_ids
from core.tenant.context import get_current_tenant


def current_role_ids(request) -> tuple[list[int], list[str]]:
    ctx = getattr(request, "tenant", None) or get_current_tenant()
    user = getattr(request, "user", None)
    if ctx is not None and user is not None and ctx.user_id == getattr(user, "id", None):
        return list(ctx.role_ids), list(ctx.role_codes)
    if user is None:
        return [], []
    rows = list(user.roles.filter(is_deleted=0, status=1).values_list("id", "code"))
    return [r[0] for r in rows], [r[1] for r in rows]


def user_perms(request) -> list[str]:
    role_ids, _ = current_role_ids(request)
    return get_role_perms_by_ids(role_ids)


class HasPerm(BasePermission):
    def has_permission(self, request, view) -> bool:
        action = getattr(view, "action", None)
        if not action:
            return True

        handler = getattr(view, action, None)
        perms = _normalize_perms(getattr(handler, "required_perms", None))
        if not perms:
            return True

        user = getattr(request, "user", None)
        if user is None or not getattr(user, "is_authenticated", False):
            raise NotAuthenticated("未认证，请先登录")

        if getattr(user, "is_superuser", False):
            return True

        role_ids, role_codes = current_role_ids(request)
        if not role_ids:
            self._audit(request, view, perms, "no_role")
            raise PermissionDenied("当前公司下未分配任何角色")
        if "ROOT" in role_codes:
            return True

        patterns = get_role_perms_by_ids(role_ids)
        for required in perms:
            if not any(fnmatch.fnmatchcase(required, p) for p in patterns):
                self._audit(request, view, perms, "missing_perm")
                raise PermissionDenied("权限不足，无法执行此操作")
        return True

    @staticmethod
    def _audit(request, view, perms, reason):
        from core.audit.security import write_security_log

        write_security_log(
            "PERMISSION_DENIED",
            request=request,
            risk_level=1,
            resource=f"{view.__class__.__name__}.{getattr(view, 'action', '')}",
            detail={"required": perms, "reason": reason},
        )
