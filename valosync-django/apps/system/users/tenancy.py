"""用户的租户归属维护：新建用户入当前公司、兼职公司分配、部门校验、初始密码。"""

from __future__ import annotations

from collections.abc import Iterable

from django.db import transaction

from core.exceptions.business import BusinessException
from core.tenant.context import TenantContext, require_current_tenant

DEFAULT_INIT_PASSWORD = "Valo@2026Init"


def init_password(group_id: int | None = None) -> str:
    """初始密码：sys_config 的 sys.user.initPassword（集团覆盖优先），取不到用内置默认值。"""
    from django.db.models import Q

    from apps.system.configs.models import SysConfig

    q = Q(group_id__isnull=True)
    if group_id is not None:
        q |= Q(group_id=group_id)
    rows = list(
        SysConfig.objects.filter(q, config_key="sys.user.initPassword", is_deleted=0).values_list(
            "group_id", "config_value"
        )
    )
    rows.sort(key=lambda r: r[0] is None)  # 集团配置优先
    return rows[0][1] if rows and rows[0][1] else DEFAULT_INIT_PASSWORD


def assert_dept_in_company(dept_id, company_id) -> int | None:
    from apps.system.dept.models import Department

    if dept_id in (None, "", 0, "0"):
        return None
    if not Department.objects.filter(id=int(dept_id), company_id=company_id, is_deleted=0).exists():
        raise BusinessException("部门不存在或不属于当前公司", code="A0400", status=400)
    return int(dept_id)


def onboard_user(user, *, dept_id=None, ctx: TenantContext | None = None, operator_id=None) -> None:
    """新用户归属当前公司（主公司），并写 sys_user_company 主记录。调用前 user 已 save。"""
    from apps.system.users.models import UserCompany

    ctx = ctx or require_current_tenant()
    dept_id = assert_dept_in_company(dept_id, ctx.company_id)
    user.group_id = ctx.group_id
    user.company_id = ctx.company_id
    user.dept_id = dept_id
    user.save(update_fields=["group_id", "company_id", "dept_id"])
    UserCompany.objects.update_or_create(
        user_id=user.id,
        company_id=ctx.company_id,
        defaults={
            "group_id": ctx.group_id,
            "dept_id": dept_id,
            "is_primary": 1,
            "status": 1,
            "create_by": operator_id or ctx.user_id,
        },
    )


def sync_current_company_dept(user, dept_id, ctx: TenantContext | None = None) -> None:
    """在当前公司下修改用户部门：主公司改 sys_user.dept_id，兼职公司只改关联表。"""
    from apps.system.users.models import UserCompany

    ctx = ctx or require_current_tenant()
    dept_id = assert_dept_in_company(dept_id, ctx.company_id)
    UserCompany.objects.filter(user_id=user.id, company_id=ctx.company_id).update(dept_id=dept_id)
    if user.company_id == ctx.company_id:
        user.dept_id = dept_id
        user.save(update_fields=["dept_id"])


@transaction.atomic
def assign_companies(user, items: Iterable[dict], ctx: TenantContext | None = None) -> list[int]:
    """设置用户兼职公司。items: [{companyId, deptId}]；主公司始终保留。只能分配到操作者可访问的公司。"""
    from apps.system.company.models import Company
    from apps.system.users.models import UserCompany, UserRole

    ctx = ctx or require_current_tenant()
    wanted: dict[int, int | None] = {}
    for item in items or []:
        cid = int(item.get("companyId"))
        if not ctx.can_access_company(cid):
            raise BusinessException(f"无权分配到公司 {cid}", code="A0301", status=403)
        company = Company.objects.filter(id=cid, is_deleted=0).values("group_id").first()
        if company is None or company["group_id"] != user.group_id:
            raise BusinessException("兼职公司必须与用户在同一集团", code="A0400", status=400)
        wanted[cid] = assert_dept_in_company(item.get("deptId"), cid)

    if user.company_id:
        wanted.setdefault(int(user.company_id), user.dept_id)

    existing = set(UserCompany.objects.filter(user_id=user.id).values_list("company_id", flat=True))
    removable = existing - set(wanted)
    # 只能移除自己可访问的公司下的兼职关系
    removable = {c for c in removable if ctx.can_access_company(c)}
    UserCompany.objects.filter(user_id=user.id, company_id__in=removable).delete()
    UserRole.objects.filter(user_id=user.id, company_id__in=removable).delete()

    for cid, dept_id in wanted.items():
        UserCompany.objects.update_or_create(
            user_id=user.id,
            company_id=cid,
            defaults={
                "group_id": user.group_id,
                "dept_id": dept_id,
                "is_primary": 1 if cid == user.company_id else 0,
                "status": 1,
            },
        )
    return sorted(wanted)


def set_user_posts(user, post_ids, ctx: TenantContext | None = None) -> None:
    """替换用户在当前公司可见范围内的岗位（集团通用 + 当前公司私有），其他公司的岗位不动。"""
    from django.db.models import Q

    from apps.system.post.models import Post
    from apps.system.users.models import UserPost

    if post_ids is None:
        return
    ctx = ctx or require_current_tenant()
    visible = set(
        Post.objects.filter(
            Q(group_id=ctx.group_id) & (Q(company_id__isnull=True) | Q(company_id=ctx.company_id)),
            is_deleted=0,
        ).values_list("id", flat=True)
    )
    wanted = {int(p) for p in post_ids if str(p).strip()}
    if wanted - visible:
        raise BusinessException("包含无效岗位", code="A0400", status=400)
    UserPost.objects.filter(user_id=user.id, post_id__in=visible - wanted).delete()
    existing = set(UserPost.objects.filter(user_id=user.id).values_list("post_id", flat=True))
    UserPost.objects.bulk_create([UserPost(user_id=user.id, post_id=p) for p in wanted - existing])
