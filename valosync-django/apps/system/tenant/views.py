"""集团管理（仅平台超管）。"""

from django.db import transaction
from django.db.models import Q
from drf_spectacular.utils import extend_schema
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated

from apps.system.company.models import Company, CompanyType
from apps.system.dept.models import Department
from apps.system.logs.models import ActionType, LogModule
from apps.system.tenant.models import TenantGroup
from apps.system.utils.decorators import operation_log
from core.exceptions.business import BusinessException
from core.openapi import page_resp, resp
from core.permissions.decorators import permission_required
from core.permissions.perms import HasPerm
from core.permissions.tenant_perms import PlatformAdminOnly
from core.response import success
from core.security.reauth import require_reauth
from core.viewsets import BaseModelViewSet

from .serializers import TenantGroupSerializer


@extend_schema(tags=["02.集团管理"])
class TenantGroupViewSet(BaseModelViewSet):
    permission_classes = [IsAuthenticated, PlatformAdminOnly, HasPerm]
    serializer_class = TenantGroupSerializer

    def get_queryset(self):
        qs = TenantGroup.objects.filter(is_deleted=0).order_by("sort", "id")
        keywords = (self.request.query_params.get("keywords") or "").strip()
        if keywords:
            qs = qs.filter(Q(name__icontains=keywords) | Q(code__icontains=keywords))
        status = self.request.query_params.get("status")
        if status not in (None, ""):
            qs = qs.filter(status=int(status))
        return qs

    @permission_required(["sys:group:list"])
    @extend_schema(
        summary="集团分页列表",
        responses=page_resp("TenantGroupPage", TenantGroupSerializer(many=True)),
    )
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)

    @permission_required(["sys:group:create"])
    @operation_log("新增集团", module=LogModule.TENANT, action_type=ActionType.INSERT)
    @extend_schema(
        summary="新增集团（自动创建“集团总部”公司及其根部门）",
        request=TenantGroupSerializer,
        responses=resp("TenantGroupCreate", TenantGroupSerializer()),
    )
    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        with transaction.atomic():
            group = serializer.save(create_by=request.user.id)
            hq = Company.objects.create(
                group_id=group.id,
                parent_id=0,
                tree_path="0",
                level=1,
                code="HQ",
                name=f"{group.name}总部",
                short_name="总部",
                company_type=CompanyType.HEADQUARTERS,
                create_by=request.user.id,
            )
            Department.objects.create(
                group_id=group.id,
                company_id=hq.id,
                name=hq.name,
                code="HQ",
                parent_id=0,
                tree_path="0",
                level=1,
                create_by=request.user.id,
            )
        return success(TenantGroupSerializer(group).data, msg="集团创建成功")

    @permission_required(["sys:group:update"])
    @operation_log(
        "修改集团", module=LogModule.TENANT, action_type=ActionType.UPDATE, diff_model=TenantGroup
    )
    @require_reauth
    @extend_schema(
        summary="修改集团",
        request=TenantGroupSerializer,
        responses=resp("TenantGroupUpdate", TenantGroupSerializer()),
    )
    def update(self, request, *args, **kwargs):
        kwargs["partial"] = True
        return super().update(request, *args, **kwargs)

    @permission_required(["sys:group:delete"])
    @operation_log(
        "删除集团", module=LogModule.TENANT, action_type=ActionType.DELETE, diff_model=TenantGroup
    )
    @require_reauth
    @extend_schema(summary="删除集团（集团下无公司时才允许）")
    def destroy(self, request, *args, **kwargs):
        ids = [int(i) for i in str(kwargs.get("pk", "")).split(",") if i.strip().isdigit()]
        for gid in ids:
            if (
                Company.objects.filter(group_id=gid, is_deleted=0)
                .exclude(code="HQ", parent_id=0)
                .exists()
            ):
                raise BusinessException("集团下仍有分公司，不能删除", code="A0400", status=400)
            from apps.system.users.models import User

            if User.objects.filter(group_id=gid, is_deleted=0).exists():
                raise BusinessException("集团下仍有用户，不能删除", code="A0400", status=400)
        with transaction.atomic():
            TenantGroup.objects.filter(id__in=ids).update(is_deleted=1, update_by=request.user.id)
            Company.objects.filter(group_id__in=ids).update(is_deleted=1)
            Department.objects.filter(group_id__in=ids).update(is_deleted=1)
        return success(None, msg="删除成功")

    @permission_required(["sys:group:update"])
    @extend_schema(
        summary="集团表单数据", responses=resp("TenantGroupForm", TenantGroupSerializer())
    )
    @action(methods=["get"], detail=True, url_path="form")
    def form(self, request, pk=None, *args, **kwargs):
        return success(TenantGroupSerializer(self.get_object()).data)

    @extend_schema(summary="集团下拉选项（平台超管切换集团用）")
    @action(methods=["get"], detail=False, url_path="options")
    def options(self, request, *args, **kwargs):
        rows = (
            TenantGroup.objects.filter(is_deleted=0, status=1)
            .order_by("sort", "id")
            .values("id", "name", "code")
        )
        return success(
            [{"value": str(r["id"]), "label": r["name"], "code": r["code"]} for r in rows]
        )
