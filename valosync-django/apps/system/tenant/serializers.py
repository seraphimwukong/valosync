"""集团序列化器。"""

from rest_framework import serializers

from apps.system.tenant.models import TenantGroup
from core.serializers import BigIntAsStringField


class TenantGroupSerializer(serializers.ModelSerializer):
    id = BigIntAsStringField(read_only=True)
    shortName = serializers.CharField(
        source="short_name", required=False, allow_null=True, allow_blank=True
    )
    contactName = serializers.CharField(
        source="contact_name", required=False, allow_null=True, allow_blank=True
    )
    contactMobile = serializers.CharField(
        source="contact_mobile", required=False, allow_null=True, allow_blank=True
    )
    contactEmail = serializers.EmailField(
        source="contact_email", required=False, allow_null=True, allow_blank=True
    )
    expireTime = serializers.DateTimeField(source="expire_time", required=False, allow_null=True)
    maxCompanies = serializers.IntegerField(
        source="max_companies", required=False, allow_null=True, min_value=1
    )
    companyCount = serializers.SerializerMethodField()
    createTime = serializers.DateTimeField(
        source="create_time", read_only=True, format="%Y-%m-%d %H:%M:%S"
    )

    class Meta:
        model = TenantGroup
        fields = [
            "id",
            "code",
            "name",
            "shortName",
            "logo",
            "contactName",
            "contactMobile",
            "contactEmail",
            "address",
            "expireTime",
            "maxCompanies",
            "status",
            "sort",
            "remark",
            "companyCount",
            "createTime",
        ]

    @staticmethod
    def get_companyCount(obj) -> int:
        from apps.system.company.models import Company

        return Company.objects.filter(group_id=obj.id, is_deleted=0).count()

    def validate_code(self, value):
        value = (value or "").strip().upper()
        if not value.replace("_", "").replace("-", "").isalnum():
            raise serializers.ValidationError("集团编码只能包含字母、数字、-、_")
        qs = TenantGroup.objects.filter(code=value, is_deleted=0)
        if self.instance is not None:
            qs = qs.exclude(id=self.instance.id)
        if qs.exists():
            raise serializers.ValidationError("集团编码已存在")
        return value
