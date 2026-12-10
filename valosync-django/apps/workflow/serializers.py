"""工作流序列化器（只读骨架，二期补充写入校验）。"""

from rest_framework import serializers

from core.serializers import BigIntAsStringField

from .models import WorkflowDef


class WorkflowDefSerializer(serializers.ModelSerializer):
    id = BigIntAsStringField(read_only=True)
    companyId = BigIntAsStringField(source="company_id", read_only=True)
    deptId = BigIntAsStringField(source="dept_id", read_only=True)
    bizKey = serializers.ModelField(
        model_field=WorkflowDef._meta.get_field("biz_key"), source="biz_key", required=False
    )
    definitionJson = serializers.ModelField(
        model_field=WorkflowDef._meta.get_field("definition_json"),
        source="definition_json",
        required=False,
    )
    createTime = serializers.DateTimeField(
        source="create_time", read_only=True, format="%Y-%m-%d %H:%M:%S"
    )

    class Meta:
        model = WorkflowDef
        fields = [
            "id",
            "companyId",
            "deptId",
            "code",
            "name",
            "module",
            "bizKey",
            "version",
            "definitionJson",
            "status",
            "createTime",
        ]
