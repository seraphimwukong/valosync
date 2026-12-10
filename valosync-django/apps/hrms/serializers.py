"""人力资源序列化器（只读骨架，二期补充写入校验）。"""

from rest_framework import serializers

from core.audit.masking import mask_id_card, mask_mobile
from core.serializers import BigIntAsStringField

from .models import Employee


class EmployeeSerializer(serializers.ModelSerializer):
    id = BigIntAsStringField(read_only=True)
    companyId = BigIntAsStringField(source="company_id", read_only=True)
    deptId = BigIntAsStringField(source="dept_id", read_only=True)
    userId = BigIntAsStringField(source="user_id", required=False, allow_null=True)
    empNo = serializers.ModelField(
        model_field=Employee._meta.get_field("emp_no"), source="emp_no", required=False
    )
    mobile = serializers.SerializerMethodField(help_text="已脱敏")
    idCardNo = serializers.SerializerMethodField(help_text="已脱敏")
    createTime = serializers.DateTimeField(
        source="create_time", read_only=True, format="%Y-%m-%d %H:%M:%S"
    )

    class Meta:
        model = Employee
        fields = [
            "id",
            "companyId",
            "deptId",
            "userId",
            "empNo",
            "name",
            "mobile",
            "idCardNo",
            "status",
            "remark",
            "createTime",
        ]

    @staticmethod
    def get_mobile(obj) -> str | None:
        return mask_mobile(obj.mobile)

    @staticmethod
    def get_idCardNo(obj) -> str | None:
        return mask_id_card(obj.id_card_no)
