"""车辆管理视图（P2：示例 CRUD，作为其余 8 个业务模块的样板）。

- 列表 / 详情（GET /{id}/form）/ 新增 / 修改 / 删除 都走 TenantModelViewSet：当前公司 + 数据范围 + 按钮权限 + 对象级数据权限；
- 新增时 group_id / company_id / dept_id / create_by 取上下文，请求体里传了也无效；
- 删除为软删除，支持批量（DELETE /api/v1/vehicle/1,2,3）；写操作记操作日志（含修改前后 diff）。
"""

from drf_spectacular.utils import extend_schema
from rest_framework.decorators import action

from apps.system.logs.models import ActionType, LogModule
from apps.system.utils.decorators import operation_log
from core.openapi import page_resp, resp
from core.permissions.decorators import permission_required
from core.viewsets import TenantModelViewSet

from . import permissions as perms
from .filters import CarFilter
from .models import Car
from .serializers import CarSerializer


@extend_schema(tags=["20.车辆管理"])
class CarViewSet(TenantModelViewSet):
    serializer_class = CarSerializer
    filterset_class = CarFilter
    http_method_names = ["get", "post", "put", "delete"]

    def get_queryset(self):
        return Car.objects.all().order_by("-id")

    @permission_required([perms.LIST])
    @extend_schema(
        summary="车辆档案分页列表", responses=page_resp("CarPage", CarSerializer(many=True))
    )
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)

    # 项目路由约定（core.routers.AppRouter）：不开放 GET /{id}，详情统一走 GET /{id}/form
    @permission_required([perms.LIST])
    @extend_schema(summary="车辆档案详情（表单回显）", responses=resp("CarForm", CarSerializer()))
    @action(methods=["get"], detail=True, url_path="form")
    def form(self, request, *args, **kwargs):
        return self.retrieve(request, *args, **kwargs)

    @permission_required([perms.CREATE])
    @operation_log("新增车辆", module=LogModule.VEHICLE, action_type=ActionType.INSERT)
    @extend_schema(
        summary="新增车辆", request=CarSerializer, responses=resp("CarCreate", CarSerializer())
    )
    def create(self, request, *args, **kwargs):
        return super().create(request, *args, **kwargs)

    @permission_required([perms.UPDATE])
    @operation_log(
        "修改车辆", module=LogModule.VEHICLE, action_type=ActionType.UPDATE, diff_model=Car
    )
    @extend_schema(
        summary="修改车辆", request=CarSerializer, responses=resp("CarUpdate", CarSerializer())
    )
    def update(self, request, *args, **kwargs):
        kwargs["partial"] = True
        return super().update(request, *args, **kwargs)

    @permission_required([perms.DELETE])
    @operation_log(
        "删除车辆", module=LogModule.VEHICLE, action_type=ActionType.DELETE, diff_model=Car
    )
    @extend_schema(summary="删除车辆（支持逗号分隔批量）", responses=resp("CarDelete", None))
    def destroy(self, request, *args, **kwargs):
        return super().destroy(request, *args, **kwargs)
