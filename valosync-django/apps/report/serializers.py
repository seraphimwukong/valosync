"""报表系统序列化器：报表定义（报表设计器保存的 schema 也在这里）。"""

import re

from rest_framework import serializers

from core.serializers import BigIntAsStringField
from core.tenant.context import require_current_tenant

from .models import ReportDefinition
from .schema import validate_report_schema

BIZ_RE = re.compile(r"^[A-Za-z][\w-]{0,63}$")
# 与 urls.py 的固定路径冲突的编码
RESERVED_BIZ = {"providers"}


class ReportDefinitionSerializer(serializers.ModelSerializer):
    id = BigIntAsStringField(read_only=True)
    companyId = BigIntAsStringField(source="company_id", read_only=True)
    deptId = BigIntAsStringField(source="dept_id", read_only=True)
    biz = serializers.CharField(max_length=64)
    name = serializers.CharField(max_length=100)
    module = serializers.CharField(max_length=32, required=False, default="report")
    dimensions = serializers.JSONField(required=False, allow_null=True)
    metrics = serializers.JSONField(required=False, allow_null=True)
    schema = serializers.JSONField(required=False, allow_null=True)
    allowCross = serializers.ChoiceField(
        source="allow_cross", choices=[0, 1], required=False, default=0
    )
    status = serializers.ChoiceField(choices=[0, 1], required=False, default=1)
    createTime = serializers.DateTimeField(
        source="create_time", read_only=True, format="%Y-%m-%d %H:%M:%S"
    )

    class Meta:
        model = ReportDefinition
        fields = [
            "id",
            "companyId",
            "deptId",
            "biz",
            "name",
            "module",
            "dimensions",
            "metrics",
            "schema",
            "allowCross",
            "status",
            "createTime",
        ]

    def validate_biz(self, value: str) -> str:
        value = value.strip()
        if not BIZ_RE.match(value):
            raise serializers.ValidationError(
                "报表编码以字母开头，只能包含字母、数字、下划线和 -，最长 64 位"
            )
        if value.lower() in RESERVED_BIZ:
            raise serializers.ValidationError(f"报表编码不能使用保留字 {value}")
        # 唯一索引是 (group_id, biz)：同一集团内唯一，跨公司也不能重复
        ctx = require_current_tenant()
        qs = ReportDefinition.all_objects.filter(group_id=ctx.group_id, biz=value, is_deleted=0)
        if self.instance is not None:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError("报表编码在本集团内已存在")
        return value

    def validate_schema(self, value):
        return validate_report_schema(value)


class ReportDefinitionListSerializer(ReportDefinitionSerializer):
    """列表不返回 schema（可能较大），详情 GET /{id}/form 才返回。"""

    class Meta(ReportDefinitionSerializer.Meta):
        fields = [f for f in ReportDefinitionSerializer.Meta.fields if f != "schema"]
