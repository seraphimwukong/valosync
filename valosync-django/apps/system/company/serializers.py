"""公司序列化器。"""

from rest_framework import serializers

from apps.system.company.models import Company
from core.serializers import BigIntAsStringField


class CompanySerializer(serializers.ModelSerializer):
    id = BigIntAsStringField(read_only=True)
    groupId = BigIntAsStringField(source="group_id", read_only=True)
    parentId = BigIntAsStringField(source="parent_id", required=False)
    shortName = serializers.CharField(
        source="short_name", required=False, allow_null=True, allow_blank=True
    )
    companyType = serializers.IntegerField(source="company_type", required=False)
    companyTypeLabel = serializers.CharField(source="get_company_type_display", read_only=True)
    creditCode = serializers.CharField(
        source="credit_code", required=False, allow_null=True, allow_blank=True
    )
    legalPerson = serializers.CharField(
        source="legal_person", required=False, allow_null=True, allow_blank=True
    )
    contactName = serializers.CharField(
        source="contact_name", required=False, allow_null=True, allow_blank=True
    )
    contactMobile = serializers.CharField(
        source="contact_mobile", required=False, allow_null=True, allow_blank=True
    )
    createTime = serializers.DateTimeField(
        source="create_time", read_only=True, format="%Y-%m-%d %H:%M:%S"
    )
    children = serializers.SerializerMethodField()

    class Meta:
        model = Company
        fields = [
            "id",
            "groupId",
            "parentId",
            "level",
            "code",
            "name",
            "shortName",
            "companyType",
            "companyTypeLabel",
            "creditCode",
            "legalPerson",
            "contactName",
            "contactMobile",
            "address",
            "status",
            "sort",
            "remark",
            "createTime",
            "children",
        ]
        read_only_fields = ["level"]

    def get_children(self, obj) -> list[dict]:
        tree = self.context.get("children_map")
        if tree is None:
            return []
        return CompanySerializer(tree.get(obj.id, []), many=True, context=self.context).data

    def validate_code(self, value):
        value = (value or "").strip().upper()
        if not value:
            raise serializers.ValidationError("公司编码不能为空")
        return value
