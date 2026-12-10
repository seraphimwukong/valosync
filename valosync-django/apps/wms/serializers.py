"""仓储管理序列化器（只读骨架，二期补充写入校验）。"""

from rest_framework import serializers

from core.serializers import BigIntAsStringField

from .models import Warehouse


class WarehouseSerializer(serializers.ModelSerializer):
    id = BigIntAsStringField(read_only=True)
    companyId = BigIntAsStringField(source="company_id", read_only=True)
    deptId = BigIntAsStringField(source="dept_id", read_only=True)
    managerUserId = BigIntAsStringField(source="manager_user_id", required=False, allow_null=True)
    createTime = serializers.DateTimeField(
        source="create_time", read_only=True, format="%Y-%m-%d %H:%M:%S"
    )

    class Meta:
        model = Warehouse
        fields = [
            "id",
            "companyId",
            "deptId",
            "code",
            "name",
            "address",
            "managerUserId",
            "status",
            "remark",
            "createTime",
        ]
