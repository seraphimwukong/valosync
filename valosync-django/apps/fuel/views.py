"""油料管理视图（骨架）。

列表接口已具备完整的租户隔离：当前公司 + 数据范围（TenantModelViewSet / filter_by_scope），
按钮权限 fuel:card:list。增删改在二期实现。
"""

from drf_spectacular.utils import extend_schema

from core.openapi import page_resp
from core.permissions.decorators import permission_required
from core.viewsets import TenantModelViewSet

from . import permissions as perms
from .filters import FuelCardFilter
from .models import FuelCard
from .serializers import FuelCardSerializer


@extend_schema(tags=["20.油料管理"])
class FuelCardViewSet(TenantModelViewSet):
    serializer_class = FuelCardSerializer
    filterset_class = FuelCardFilter
    http_method_names = ["get"]

    def get_queryset(self):
        return FuelCard.objects.all().order_by("-id")

    @permission_required([perms.LIST])
    @extend_schema(
        summary="油卡管理分页列表（骨架）",
        responses=page_resp("FuelCardPage", FuelCardSerializer(many=True)),
    )
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)
