"""租户上下文（请求级）。

TenantMiddleware 解析出 TenantContext 后写入 contextvar，ORM、审计、数据范围都从这里取。
后台任务没有请求，可用 `use_tenant(ctx)` 显式指定，或 `tenant_bypass()` 显式绕过（调用处须审计）。
"""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass, field, replace

from core.tenant.constants import COMPANY_WIDE_SCOPES, DataScope


@dataclass(frozen=True)
class TenantContext:
    user_id: int
    username: str
    group_id: int | None
    company_id: int | None
    dept_id: int | None  # 用户在当前公司的部门
    home_company_id: int | None  # 主公司
    is_superuser: bool = False
    admin_type: int = 0
    role_ids: tuple[int, ...] = ()
    role_codes: tuple[str, ...] = ()
    scopes: frozenset[int] = frozenset()
    custom_dept_ids: frozenset[int] = frozenset()
    switchable_company_ids: frozenset[int] | None = None  # None = 全平台
    bypass: bool = False
    pwd_must_change: bool = False
    trace_id: str = ""
    ip: str = ""
    extra: dict = field(default_factory=dict, compare=False, hash=False)

    # ---- 派生属性 ----
    @property
    def is_platform_admin(self) -> bool:
        return self.is_superuser or self.admin_type == 9

    @property
    def switched(self) -> bool:
        return self.company_id is not None and self.company_id != self.home_company_id

    @property
    def sees_whole_company(self) -> bool:
        """当前公司内是否不再按部门/本人过滤。"""
        return self.is_platform_admin or bool(self.scopes & COMPANY_WIDE_SCOPES)

    def can_access_company(self, company_id: int | None) -> bool:
        if company_id is None:
            return False
        if self.switchable_company_ids is None:
            return True
        return int(company_id) in self.switchable_company_ids

    def widest_scope(self) -> DataScope:
        from core.tenant.constants import SCOPE_RANK

        if self.is_platform_admin:
            return DataScope.ALL
        if not self.scopes:
            return DataScope.SELF
        return min((DataScope(s) for s in self.scopes), key=lambda s: SCOPE_RANK[s])

    def with_bypass(self) -> TenantContext:
        return replace(self, bypass=True)


_current: ContextVar[TenantContext | None] = ContextVar("valosync_tenant", default=None)


def get_current_tenant() -> TenantContext | None:
    return _current.get()


def require_current_tenant() -> TenantContext:
    ctx = _current.get()
    if ctx is None:
        from rest_framework.exceptions import NotAuthenticated

        raise NotAuthenticated("缺少租户上下文，请先登录")
    return ctx


def set_current_tenant(ctx: TenantContext | None):
    return _current.set(ctx)


def reset_current_tenant(token) -> None:
    try:
        _current.reset(token)
    except (ValueError, LookupError):
        _current.set(None)


@contextmanager
def use_tenant(ctx: TenantContext | None) -> Iterator[TenantContext | None]:
    token = _current.set(ctx)
    try:
        yield ctx
    finally:
        reset_current_tenant(token)


@contextmanager
def tenant_bypass() -> Iterator[TenantContext | None]:
    """在当前上下文内临时关闭 TenantManager 的自动公司过滤（报表汇总、后台任务）。"""
    ctx = _current.get()
    token = _current.set(ctx.with_bypass() if ctx else None)
    try:
        yield ctx
    finally:
        reset_current_tenant(token)
