"""公司管理 + 切换公司。"""

from collections import defaultdict

from drf_spectacular.utils import extend_schema, inline_serializer
from rest_framework import serializers
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated

from apps.system.company.models import Company
from apps.system.logs.models import ActionType, LogModule
from apps.system.utils.decorators import operation_log
from core.exceptions.business import BusinessException
from core.openapi import resp
from core.permissions.decorators import permission_required
from core.permissions.perms import HasPerm
from core.permissions.tenant_perms import TenantRequired
from core.response import success
from core.security.reauth import require_reauth
from core.tenant.context import require_current_tenant
from core.viewsets import BaseModelViewSet

from .serializers import CompanySerializer
from .services import (
    assert_company_manageable,
    create_company,
    delete_companies,
    switch_company,
    update_company,
    visible_companies,
)


@extend_schema(tags=["02.公司管理"])
class CompanyViewSet(BaseModelViewSet):
    permission_classes = [IsAuthenticated, TenantRequired, HasPerm]
    serializer_class = CompanySerializer

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):  # 生成接口文档时没有租户上下文
            return Company.objects.none()
        return visible_companies(require_current_tenant())

    @permission_required(["sys:company:list"])
    @extend_schema(
        summary="公司树（当前集团内可访问的公司）",
        responses=resp("CompanyTree", CompanySerializer(many=True)),
    )
    def list(self, request, *args, **kwargs):
        qs = list(self.get_queryset())
        keywords = (request.query_params.get("keywords") or "").strip()
        if keywords:
            qs = [c for c in qs if keywords in c.name or keywords.upper() in c.code]
        ids = {c.id for c in qs}
        children_map = defaultdict(list)
        roots = []
        for c in qs:
            if c.parent_id in ids:
                children_map[c.parent_id].append(c)
            else:
                roots.append(c)
        data = CompanySerializer(roots, many=True, context={"children_map": children_map}).data
        return success(data)

    @permission_required(["sys:company:create"])
    @operation_log("新增公司", module=LogModule.COMPANY, action_type=ActionType.INSERT)
    @extend_schema(
        summary="新增公司（自动创建根部门）",
        request=CompanySerializer,
        responses=resp("CompanyCreate", CompanySerializer()),
    )
    def create(self, request, *args, **kwargs):
        serializer = CompanySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        company = create_company(
            data=dict(serializer.validated_data),
            ctx=require_current_tenant(),
            operator_id=request.user.id,
        )
        return success(CompanySerializer(company).data, msg="公司创建成功")

    @permission_required(["sys:company:update"])
    @operation_log(
        "修改公司", module=LogModule.COMPANY, action_type=ActionType.UPDATE, diff_model=Company
    )
    @require_reauth
    @extend_schema(
        summary="修改公司",
        request=CompanySerializer,
        responses=resp("CompanyUpdate", CompanySerializer()),
    )
    def update(self, request, *args, **kwargs):
        company = self.get_object()
        serializer = CompanySerializer(company, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        company = update_company(
            company=company,
            data=dict(serializer.validated_data),
            ctx=require_current_tenant(),
            operator_id=request.user.id,
        )
        return success(CompanySerializer(company).data, msg="公司更新成功")

    @permission_required(["sys:company:delete"])
    @operation_log(
        "删除公司", module=LogModule.COMPANY, action_type=ActionType.DELETE, diff_model=Company
    )
    @require_reauth
    @extend_schema(summary="删除公司（无下级公司、无人员时才允许）")
    def destroy(self, request, *args, **kwargs):
        ids = [int(i) for i in str(kwargs.get("pk", "")).split(",") if i.strip().isdigit()]
        if not ids:
            raise BusinessException("请指定要删除的公司", code="A0400", status=400)
        count = delete_companies(ids=ids, ctx=require_current_tenant(), operator_id=request.user.id)
        return success(None, msg=f"成功删除{count}家公司")

    @permission_required(["sys:company:update"])
    @extend_schema(summary="公司表单数据", responses=resp("CompanyForm", CompanySerializer()))
    @action(methods=["get"], detail=True, url_path="form")
    def form(self, request, pk=None, *args, **kwargs):
        company = self.get_object()
        assert_company_manageable(company, require_current_tenant(), for_parent=True)
        return success(CompanySerializer(company).data)

    @extend_schema(summary="当前用户可切换的公司（顶栏下拉）")
    @action(methods=["get"], detail=False, url_path="switchable")
    def switchable(self, request, *args, **kwargs):
        ctx = require_current_tenant()
        qs = Company.objects.filter(is_deleted=0, status=1)
        if ctx.switchable_company_ids is None:
            qs = qs.filter(group_id=ctx.group_id)  # 平台超管：先列当前集团，换集团用 X-Group-ID
        else:
            qs = qs.filter(id__in=list(ctx.switchable_company_ids))
        rows = qs.order_by("group_id", "level", "sort", "id").values(
            "id", "name", "code", "group_id", "parent_id", "level"
        )
        return success(
            [
                {
                    "value": str(r["id"]),
                    "label": r["name"],
                    "code": r["code"],
                    "groupId": str(r["group_id"]),
                    "parentId": str(r["parent_id"]),
                    "level": r["level"],
                    "current": r["id"] == ctx.company_id,
                    "home": r["id"] == ctx.home_company_id,
                }
                for r in rows
            ]
        )

    # 切换公司不需要按钮权限：白名单（主属/兼职/管理范围）由 build_tenant_context 校验
    @extend_schema(
        summary="切换当前公司（返回带新公司上下文的令牌）",
        request=inline_serializer(
            "SwitchCompanyRequest",
            fields={
                "companyId": serializers.CharField(),
                "groupId": serializers.CharField(required=False),
            },
        ),
    )
    @action(methods=["post"], detail=False, url_path="switch")
    def switch(self, request, *args, **kwargs):
        try:
            company_id = int(request.data.get("companyId"))
            group_id = int(request.data["groupId"]) if request.data.get("groupId") else None
        except (TypeError, ValueError):
            raise BusinessException("companyId 格式不正确", code="A0400", status=400)
        return success(
            switch_company(
                user=request.user, company_id=company_id, group_id=group_id, request=request
            ),
            msg="切换成功",
        )
