"""租户模型基类。

- TenantAutoFillMixin：系统表（部门、通知、日志等）在 save() 时从上下文补齐 group_id / company_id / 审计人。
- TenantBaseModel：业务表抽象基类（9 个预留模块及以后的业务表都继承它）。
  * objects：有请求上下文时自动按“当前公司 + 未删除”过滤；没有上下文（后台任务、shell）不过滤。
  * all_objects：不做任何过滤，报表跨公司汇总、数据修复使用，调用处必须写安全/操作日志。
  * 新增时 group_id / company_id / dept_id / create_by 一律取自上下文，请求体传入的值无效（防伪造）。
"""

from __future__ import annotations

from django.db import models
from django.utils import timezone

from core.tenant.context import get_current_tenant


class TenantAutoFillMixin:
    """save() 时补齐租户与审计字段（只补空值，不覆盖）。"""

    tenant_fill_fields: tuple[str, ...] = ("group_id", "company_id")

    def _tenant_autofill(self) -> None:
        ctx = get_current_tenant()
        if ctx is None:
            return
        field_names = {f.attname for f in self._meta.concrete_fields}  # type: ignore[attr-defined]
        values = {"group_id": ctx.group_id, "company_id": ctx.company_id, "dept_id": ctx.dept_id}
        for name in self.tenant_fill_fields:
            if (
                name in field_names
                and getattr(self, name, None) is None
                and values.get(name) is not None
            ):
                setattr(self, name, values[name])
        is_new = getattr(self, "pk", None) is None or getattr(
            getattr(self, "_state", None), "adding", False
        )
        if is_new and "create_by" in field_names and getattr(self, "create_by", None) is None:
            self.create_by = ctx.user_id
        if not is_new and "update_by" in field_names:
            self.update_by = ctx.user_id

    def save(self, *args, **kwargs):
        self._tenant_autofill()
        return super().save(*args, **kwargs)  # type: ignore[misc]


class TenantQuerySet(models.QuerySet):
    def alive(self):
        return self.filter(is_deleted=0)

    def in_company(self, company_id):
        return self.filter(company_id=company_id)

    def in_current_company(self):
        ctx = get_current_tenant()
        if ctx is None or ctx.company_id is None:
            return self.none()
        return self.filter(company_id=ctx.company_id)

    def scoped(self, user=None, **kwargs):
        """当前公司 + 数据范围过滤，参数同 core.permissions.data_scope.filter_by_scope。"""
        from core.permissions.data_scope import filter_by_scope

        return filter_by_scope(self, user=user, **kwargs)

    def soft_delete(self, user_id=None):
        values = {"is_deleted": 1, "update_time": timezone.now()}
        if user_id is not None:
            values["update_by"] = user_id
        return self.update(**values)


class TenantManager(models.Manager.from_queryset(TenantQuerySet)):  # type: ignore[misc]
    """有上下文 → 当前公司 + 未删除；上下文 bypass 或不存在 → 不过滤。"""

    def get_queryset(self):
        qs = super().get_queryset()
        ctx = get_current_tenant()
        if ctx is None or ctx.bypass:
            return qs
        if ctx.company_id is None:
            return qs.none()
        return qs.filter(company_id=ctx.company_id, is_deleted=0)


class RawTenantManager(models.Manager.from_queryset(TenantQuerySet)):  # type: ignore[misc]
    pass


class TenantBaseModel(TenantAutoFillMixin, models.Model):
    """业务表抽象基类，字段与 SQL 中的租户公共列一一对应。"""

    tenant_fill_fields = ("group_id", "company_id", "dept_id")

    group_id = models.BigIntegerField(verbose_name="集团ID", db_index=True)
    company_id = models.BigIntegerField(verbose_name="公司ID", db_index=True)
    dept_id = models.BigIntegerField(null=True, blank=True, verbose_name="部门ID")
    create_by = models.BigIntegerField(null=True, blank=True, verbose_name="创建人ID")
    create_time = models.DateTimeField(default=timezone.now, verbose_name="创建时间")
    update_by = models.BigIntegerField(null=True, blank=True, verbose_name="更新人ID")
    update_time = models.DateTimeField(null=True, blank=True, verbose_name="更新时间")
    is_deleted = models.SmallIntegerField(default=0, verbose_name="逻辑删除")

    objects = TenantManager()
    all_objects = RawTenantManager()

    class Meta:
        abstract = True
        base_manager_name = "all_objects"
        default_manager_name = "all_objects"

    def save(self, *args, **kwargs):
        if self.pk is not None and not self._state.adding:
            self.update_time = timezone.now()
        return super().save(*args, **kwargs)

    def soft_delete(self, user_id=None):
        self.is_deleted = 1
        if user_id is not None:
            self.update_by = user_id
        self.save(update_fields=["is_deleted", "update_by", "update_time"])
