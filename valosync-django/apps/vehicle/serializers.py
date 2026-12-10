"""车辆管理序列化器（P2：示例 CRUD，前后端联调样板）。"""

import re

from rest_framework import serializers

from core.serializers import BigIntAsStringField

from .models import Car

# 车牌：省份简称 + 字母 + 5~6 位字母数字（含新能源）；只做格式粗校验
PLATE_RE = re.compile(r"^[一-龥][A-Z][A-Z0-9]{5,6}$")


class CarSerializer(serializers.ModelSerializer):
    id = BigIntAsStringField(read_only=True)
    companyId = BigIntAsStringField(source="company_id", read_only=True)
    deptId = BigIntAsStringField(source="dept_id", read_only=True)
    plateNo = serializers.CharField(source="plate_no", max_length=20)
    vin = serializers.CharField(max_length=32, required=False, allow_blank=True, allow_null=True)
    brandModel = serializers.CharField(
        source="brand_model", max_length=100, required=False, allow_blank=True, allow_null=True
    )
    vehicleType = serializers.CharField(
        source="vehicle_type", max_length=20, required=False, allow_blank=True, allow_null=True
    )
    driverUserId = BigIntAsStringField(source="driver_user_id", required=False, allow_null=True)
    status = serializers.ChoiceField(choices=[0, 1], required=False, default=1)
    approveStatus = serializers.IntegerField(source="approve_status", read_only=True)
    remark = serializers.CharField(
        max_length=255, required=False, allow_blank=True, allow_null=True
    )
    createTime = serializers.DateTimeField(
        source="create_time", read_only=True, format="%Y-%m-%d %H:%M:%S"
    )

    class Meta:
        model = Car
        fields = [
            "id",
            "companyId",
            "deptId",
            "plateNo",
            "vin",
            "brandModel",
            "vehicleType",
            "driverUserId",
            "status",
            "approveStatus",
            "remark",
            "createTime",
        ]

    def validate_plateNo(self, value: str) -> str:
        value = value.strip().upper()
        if not PLATE_RE.match(value):
            raise serializers.ValidationError("车牌号格式不正确，例如 粤B12345")
        # 同一公司内车牌唯一（当前公司由 TenantManager 限定；编辑时排除自己）
        qs = Car.objects.filter(plate_no=value)
        if self.instance is not None:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError("该车牌号已存在")
        return value
