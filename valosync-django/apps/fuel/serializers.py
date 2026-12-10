"""油料管理序列化器（只读骨架，二期补充写入校验）。"""

from rest_framework import serializers

from core.audit.masking import mask_card
from core.serializers import BigIntAsStringField

from .models import FuelCard


class FuelCardSerializer(serializers.ModelSerializer):
    id = BigIntAsStringField(read_only=True)
    companyId = BigIntAsStringField(source="company_id", read_only=True)
    deptId = BigIntAsStringField(source="dept_id", read_only=True)
    cardNo = serializers.SerializerMethodField(help_text="已脱敏")
    carId = BigIntAsStringField(source="car_id", required=False, allow_null=True)
    createTime = serializers.DateTimeField(
        source="create_time", read_only=True, format="%Y-%m-%d %H:%M:%S"
    )

    class Meta:
        model = FuelCard
        fields = [
            "id",
            "companyId",
            "deptId",
            "cardNo",
            "supplier",
            "carId",
            "balance",
            "status",
            "remark",
            "createTime",
        ]

    @staticmethod
    def get_cardNo(obj) -> str | None:
        return mask_card(obj.card_no)
