"""工作流视图（骨架）。

列表接口已具备完整的租户隔离：当前公司 + 数据范围（TenantModelViewSet / filter_by_scope），
按钮权限 workflow:definition:list。增删改在二期实现。
"""

from drf_spectacular.utils import extend_schema

from core.openapi import page_resp
from core.permissions.decorators import permission_required
from core.viewsets import TenantModelViewSet

from . import permissions as perms
from .filters import WorkflowDefFilter
from .models import WorkflowDef
from .serializers import WorkflowDefSerializer


@extend_schema(tags=["20.工作流"])
class WorkflowDefViewSet(TenantModelViewSet):
    serializer_class = WorkflowDefSerializer
    filterset_class = WorkflowDefFilter
    http_method_names = ["get"]

    def get_queryset(self):
        return WorkflowDef.objects.all().order_by("-id")

    @permission_required([perms.LIST])
    @extend_schema(
        summary="流程定义分页列表（骨架）",
        responses=page_resp("WorkflowDefPage", WorkflowDefSerializer(many=True)),
    )
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)
