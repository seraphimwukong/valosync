"""人力资源视图（骨架）。

列表接口已具备完整的租户隔离：当前公司 + 数据范围（TenantModelViewSet / filter_by_scope），
按钮权限 hrms:employee:list。增删改在二期实现。
"""

from drf_spectacular.utils import extend_schema

from core.openapi import page_resp
from core.permissions.decorators import permission_required
from core.viewsets import TenantModelViewSet

from . import permissions as perms
from .filters import EmployeeFilter
from .models import Employee
from .serializers import EmployeeSerializer


@extend_schema(tags=["20.人力资源"])
class EmployeeViewSet(TenantModelViewSet):
    serializer_class = EmployeeSerializer
    filterset_class = EmployeeFilter
    http_method_names = ["get"]

    def get_queryset(self):
        return Employee.objects.all().order_by("-id")

    @permission_required([perms.LIST])
    @extend_schema(
        summary="员工档案分页列表（骨架）",
        responses=page_resp("EmployeePage", EmployeeSerializer(many=True)),
    )
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)
