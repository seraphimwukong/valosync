"""打印模板视图（骨架）。

列表接口已具备完整的租户隔离：当前公司 + 数据范围（TenantModelViewSet / filter_by_scope），
按钮权限 print:template:list。增删改在二期实现。
"""

from drf_spectacular.utils import extend_schema

from core.openapi import page_resp
from core.permissions.decorators import permission_required
from core.viewsets import TenantModelViewSet

from . import permissions as perms
from .filters import PrintTemplateFilter
from .models import PrintTemplate
from .serializers import PrintTemplateSerializer


@extend_schema(tags=["20.打印模板"])
class PrintTemplateViewSet(TenantModelViewSet):
    serializer_class = PrintTemplateSerializer
    filterset_class = PrintTemplateFilter
    http_method_names = ["get"]

    def get_queryset(self):
        return PrintTemplate.objects.all().order_by("-id")

    @permission_required([perms.LIST])
    @extend_schema(
        summary="模板设置分页列表（骨架）",
        responses=page_resp("PrintTemplatePage", PrintTemplateSerializer(many=True)),
    )
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)
