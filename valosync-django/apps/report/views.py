"""报表系统视图：报表定义（报表中心列表 + 报表设计器保存的 schema）。

- 列表 / 详情（GET /{id}/form）/ 新增 / 修改 / 删除 走 TenantModelViewSet：当前公司 + 数据范围 + 按钮权限；
- 报表编码 biz 在集团内唯一，且不能是纯数字（GET /api/v1/report/<biz> 是汇总查询，见 views_ext）；
- 列表不返回 schema，详情才返回；删除为软删除，支持逗号分隔批量。
"""

from drf_spectacular.utils import extend_schema
from rest_framework.decorators import action

from apps.system.logs.models import ActionType, LogModule
from apps.system.utils.decorators import operation_log
from core.openapi import page_resp, resp
from core.permissions.decorators import permission_required
from core.viewsets import TenantModelViewSet

from . import permissions as perms
from .filters import ReportDefinitionFilter
from .models import ReportDefinition
from .serializers import ReportDefinitionListSerializer, ReportDefinitionSerializer


@extend_schema(tags=["20.报表系统"])
class ReportDefinitionViewSet(TenantModelViewSet):
    serializer_class = ReportDefinitionSerializer
    filterset_class = ReportDefinitionFilter
    http_method_names = ["get", "post", "put", "delete"]
    # 只匹配数字 id（含批量删除的逗号），把 /api/v1/report/<biz> 留给汇总查询
    lookup_value_regex = r"[0-9][0-9,]*"

    def get_queryset(self):
        return ReportDefinition.objects.all().order_by("-id")

    def get_serializer_class(self):
        if self.action == "list":
            return ReportDefinitionListSerializer
        return ReportDefinitionSerializer

    @permission_required([perms.LIST])
    @extend_schema(
        summary="报表定义分页列表",
        responses=page_resp("ReportDefinitionPage", ReportDefinitionListSerializer(many=True)),
    )
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)

    @permission_required([perms.LIST])
    @extend_schema(
        summary="报表定义详情（含设计 schema）",
        responses=resp("ReportDefinitionForm", ReportDefinitionSerializer()),
    )
    @action(methods=["get"], detail=True, url_path="form")
    def form(self, request, *args, **kwargs):
        return self.retrieve(request, *args, **kwargs)

    @permission_required([perms.CREATE])
    @operation_log("新增报表", module=LogModule.REPORT, action_type=ActionType.INSERT)
    @extend_schema(
        summary="新增报表定义",
        request=ReportDefinitionSerializer,
        responses=resp("ReportDefinitionCreate", ReportDefinitionSerializer()),
    )
    def create(self, request, *args, **kwargs):
        return super().create(request, *args, **kwargs)

    @permission_required([perms.UPDATE])
    @operation_log(
        "修改报表",
        module=LogModule.REPORT,
        action_type=ActionType.UPDATE,
        diff_model=ReportDefinition,
    )
    @extend_schema(
        summary="修改报表定义 / 保存设计",
        request=ReportDefinitionSerializer,
        responses=resp("ReportDefinitionUpdate", ReportDefinitionSerializer()),
    )
    def update(self, request, *args, **kwargs):
        kwargs["partial"] = True
        return super().update(request, *args, **kwargs)

    @permission_required([perms.DELETE])
    @operation_log(
        "删除报表",
        module=LogModule.REPORT,
        action_type=ActionType.DELETE,
        diff_model=ReportDefinition,
    )
    @extend_schema(
        summary="删除报表定义（支持逗号分隔批量）", responses=resp("ReportDefinitionDelete", None)
    )
    def destroy(self, request, *args, **kwargs):
        return super().destroy(request, *args, **kwargs)
