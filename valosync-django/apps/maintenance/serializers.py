"""维修管理序列化器（只读骨架，二期补充写入校验）。"""

from rest_framework import serializers

from core.serializers import BigIntAsStringField

from .models import MaintenanceOrder


class MaintenanceOrderSerializer(serializers.ModelSerializer):
    id = BigIntAsStringField(read_only=True)
    companyId = BigIntAsStringField(source="company_id", read_only=True)
    deptId = BigIntAsStringField(source="dept_id", read_only=True)
    orderNo = serializers.ModelField(
        model_field=MaintenanceOrder._meta.get_field("order_no"), source="order_no", required=False
    )
    carId = BigIntAsStringField(source="car_id", required=False, allow_null=True)
    faultDesc = serializers.ModelField(
        model_field=MaintenanceOrder._meta.get_field("fault_desc"),
        source="fault_desc",
        required=False,
    )
    createTime = serializers.DateTimeField(
        source="create_time", read_only=True, format="%Y-%m-%d %H:%M:%S"
    )

    class Meta:
        model = MaintenanceOrder
        fields = [
            "id",
            "companyId",
            "deptId",
            "orderNo",
            "carId",
            "faultDesc",
            "amount",
            "status",
            "remark",
            "createTime",
        ]
