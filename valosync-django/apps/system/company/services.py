"""公司业务逻辑：树维护、可见范围、切换公司。"""

from __future__ import annotations

from django.db import transaction
from django.db.models import Q

from apps.system.company.models import Company
from core.exceptions.business import BusinessException
from core.tenant.constants import AdminType
from core.tenant.context import TenantContext


def visible_companies(ctx: TenantContext):
    """公司管理页可见的公司：当前集团内、且在可切换范围内（平台超管看当前集团全部）。"""
    qs = Company.objects.filter(group_id=ctx.group_id, is_deleted=0)
    if ctx.switchable_company_ids is not None:
        qs = qs.filter(id__in=list(ctx.switchable_company_ids))
    return qs.order_by("level", "sort", "id")


def assert_company_manageable(
    company: Company, ctx: TenantContext, *, for_parent: bool = False
) -> None:
    """平台超管：任意；集团管理员：本集团；分公司管理员：本公司子树（作为父节点时含本公司，修改时不含本公司）。"""
    if ctx.is_platform_admin:
        return
    if company.group_id != ctx.group_id:
        raise BusinessException("无权操作其他集团的公司", code="A0301", status=403)
    if ctx.admin_type >= AdminType.GROUP:
        return
    if ctx.admin_type == AdminType.COMPANY and ctx.home_company_id:
        allowed = set(Company.subtree_ids(ctx.home_company_id, include_self=for_parent))
        if company.id in allowed:
            return
    raise BusinessException("无权操作该公司", code="A0301", status=403)


def _path_of(parent_id: int) -> tuple[str, int]:
    if not parent_id:
        return "0", 1
    parent = Company.objects.get(id=parent_id)
    return f"{parent.tree_path},{parent.id}", parent.level + 1


@transaction.atomic
def create_company(*, data: dict, ctx: TenantContext, operator_id: int) -> Company:
    from apps.system.dept.models import Department
    from apps.system.tenant.models import TenantGroup

    parent_id = int(data.get("parent_id") or 0)
    if parent_id:
        parent = Company.objects.filter(id=parent_id, is_deleted=0).first()
        if parent is None or parent.group_id != ctx.group_id:
            raise BusinessException("上级公司不存在", code="A0400", status=400)
        assert_company_manageable(parent, ctx, for_parent=True)
    elif not (ctx.is_platform_admin or ctx.admin_type >= AdminType.GROUP):
        raise BusinessException("只有集团管理员可以创建顶级公司", code="A0301", status=403)

    group = TenantGroup.objects.filter(id=ctx.group_id, is_deleted=0).first()
    if group is None:
        raise BusinessException("当前集团不存在", code="A0400", status=400)
    if (
        group.max_companies
        and Company.objects.filter(group_id=group.id, is_deleted=0).count() >= group.max_companies
    ):
        raise BusinessException(
            f"集团公司数量已达上限 {group.max_companies}", code="A0400", status=400
        )
    if Company.objects.filter(group_id=group.id, code=data["code"], is_deleted=0).exists():
        raise BusinessException("公司编码已存在", code="A0400", status=400)

    tree_path, level = _path_of(parent_id)
    company = Company.objects.create(
        group_id=group.id,
        parent_id=parent_id,
        tree_path=tree_path,
        level=level,
        create_by=operator_id,
        **{
            k: v
            for k, v in data.items()
            if k not in {"parent_id", "group_id", "tree_path", "level", "id"}
        },
    )
    # 新公司自动建根部门，方便直接挂人
    Department.objects.create(
        group_id=group.id,
        company_id=company.id,
        name=company.name,
        code=company.code,
        parent_id=0,
        tree_path="0",
        level=1,
        create_by=operator_id,
    )
    return company


@transaction.atomic
def update_company(
    *, company: Company, data: dict, ctx: TenantContext, operator_id: int
) -> Company:
    assert_company_manageable(company, ctx)
    new_parent = data.pop("parent_id", None)
    if "code" in data and data["code"] != company.code:
        if (
            Company.objects.filter(group_id=company.group_id, code=data["code"], is_deleted=0)
            .exclude(id=company.id)
            .exists()
        ):
            raise BusinessException("公司编码已存在", code="A0400", status=400)
    for k, v in data.items():
        if k in {"group_id", "tree_path", "level", "id"}:
            continue
        setattr(company, k, v)
    if new_parent is not None and int(new_parent) != company.parent_id:
        new_parent = int(new_parent)
        if new_parent:
            parent = Company.objects.filter(
                id=new_parent, group_id=company.group_id, is_deleted=0
            ).first()
            if parent is None:
                raise BusinessException("上级公司不存在", code="A0400", status=400)
            if new_parent == company.id or new_parent in Company.subtree_ids(company.id):
                raise BusinessException(
                    "不能把公司移动到自己或下级公司下", code="A0400", status=400
                )
            assert_company_manageable(parent, ctx, for_parent=True)
        old_prefix = company.descendant_prefix
        company.parent_id = new_parent
        company.tree_path, company.level = _path_of(new_parent)
        new_prefix = company.descendant_prefix
        level_delta = company.level - Company.objects.get(id=company.id).level
        for child in Company.objects.filter(
            Q(tree_path=old_prefix) | Q(tree_path__startswith=old_prefix + ",")
        ):
            child.tree_path = new_prefix + child.tree_path[len(old_prefix) :]
            child.level = child.level + level_delta
            child.save(update_fields=["tree_path", "level"])
    company.update_by = operator_id
    company.save()
    return company


@transaction.atomic
def delete_companies(*, ids: list[int], ctx: TenantContext, operator_id: int) -> int:
    from apps.system.dept.models import Department
    from apps.system.users.models import UserCompany

    companies = list(Company.objects.filter(id__in=ids, is_deleted=0))
    for c in companies:
        assert_company_manageable(c, ctx)
        if c.id == ctx.home_company_id:
            raise BusinessException(f"不能删除自己所在的公司【{c.name}】", code="A0400", status=400)
        if Company.objects.filter(parent_id=c.id, is_deleted=0).exists():
            raise BusinessException(f"公司【{c.name}】下还有下级公司", code="A0400", status=400)
        if UserCompany.objects.filter(company_id=c.id, status=1).exists():
            raise BusinessException(f"公司【{c.name}】下还有人员", code="A0400", status=400)
    found = [c.id for c in companies]
    Company.objects.filter(id__in=found).update(is_deleted=1, update_by=operator_id)
    Department.objects.filter(company_id__in=found).update(is_deleted=1)
    return len(found)


def switch_company(*, user, company_id: int, group_id: int | None, request) -> dict:
    """校验并签发带新 cid 的令牌；前端后续请求也可直接带 X-Company-ID，两种方式等价。"""
    from apps.auth.utils.auth_utils import build_token_response
    from core.audit.security import write_login_log, write_security_log
    from core.tenant.resolver import TenantSwitchDenied, build_tenant_context

    try:
        ctx = build_tenant_context(
            user, requested_company_id=company_id, requested_group_id=group_id
        )
    except TenantSwitchDenied as exc:
        write_security_log(
            "TENANT_SWITCH_DENIED",
            request=request,
            user=user,
            risk_level=3,
            target_company_id=company_id,
            target_group_id=group_id,
            detail={"reason": exc.msg},
        )
        raise BusinessException(exc.msg, code="A0301", status=403)

    write_login_log(
        request=request,
        user=user,
        event=4,
        status=1,
        login_type="switch",
        msg=f"切换到公司 {company_id}",
        company_id=ctx.company_id,
        group_id=ctx.group_id,
    )
    tokens = build_token_response(user, company_id=ctx.company_id, group_id=ctx.group_id)
    company = Company.objects.filter(id=ctx.company_id).values("id", "name", "code").first()
    return {
        **tokens,
        "companyId": str(ctx.company_id),
        "companyName": company["name"] if company else None,
        "groupId": str(ctx.group_id),
    }
