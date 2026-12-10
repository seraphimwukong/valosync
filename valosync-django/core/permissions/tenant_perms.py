"""租户相关的 DRF 权限类。"""

from __future__ import annotations

from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import BasePermission

from core.audit.security import write_security_log
from core.tenant.context import get_current_tenant


class TenantRequired(BasePermission):
    """必须带有效的租户上下文（已登录且解析出当前公司）。"""

    message = "缺少租户上下文"

    def has_permission(self, request, view) -> bool:
        ctx = getattr(request, "tenant", None) or get_current_tenant()
        return ctx is not None and ctx.company_id is not None


class PlatformAdminOnly(BasePermission):
    """仅平台超管（is_superuser 或 admin_type=9）。"""

    message = "仅平台超级管理员可操作"

    def has_permission(self, request, view) -> bool:
        ctx = getattr(request, "tenant", None) or get_current_tenant()
        ok = bool(ctx and ctx.is_platform_admin)
        if not ok and ctx is not None:
            write_security_log(
                "PERMISSION_DENIED",
                request=request,
                ctx=ctx,
                risk_level=2,
                resource=f"{view.__class__.__name__}.{getattr(view, 'action', '')}",
                detail={"reason": "platform_only"},
            )
        return ok


class DataScopePermission(BasePermission):
    """对象级数据权限：对象不在当前公司或不在数据范围 → 403 + 安全日志 DATA_SCOPE_DENIED。

    列表接口靠 get_queryset 过滤；本类兜底 retrieve/update/destroy 等按 ID 直达的操作。
    视图可通过 data_scope_fields = {"dept_field": ..., "owner_field": ...} 定制字段。
    """

    def has_object_permission(self, request, view, obj) -> bool:
        from core.permissions.data_scope import filter_by_scope

        ctx = getattr(request, "tenant", None) or get_current_tenant()
        if ctx is None:
            return False
        obj_company = getattr(obj, "company_id", None)
        if obj_company is not None and obj_company != ctx.company_id:
            self._deny(request, view, ctx, obj, "cross_company")
        fields = getattr(view, "data_scope_fields", {}) or {}
        qs = type(obj)._default_manager.filter(pk=obj.pk)
        if not filter_by_scope(
            qs,
            ctx=ctx,
            dept_field=fields.get("dept_field", "dept_id"),
            owner_field=fields.get("owner_field", "create_by"),
        ).exists():
            self._deny(request, view, ctx, obj, "out_of_scope")
        return True

    @staticmethod
    def _deny(request, view, ctx, obj, reason):
        write_security_log(
            "DATA_SCOPE_DENIED",
            request=request,
            ctx=ctx,
            risk_level=3,
            target_company_id=getattr(obj, "company_id", None),
            resource=f"{obj._meta.db_table}:{obj.pk}",
            detail={"reason": reason, "action": getattr(view, "action", None)},
        )
        raise PermissionDenied("无权访问该数据")
