"""打印模板序列化器（只读骨架，二期补充写入校验）。"""

from rest_framework import serializers

from core.serializers import BigIntAsStringField

from .models import PrintTemplate


class PrintTemplateSerializer(serializers.ModelSerializer):
    id = BigIntAsStringField(read_only=True)
    companyId = BigIntAsStringField(source="company_id", read_only=True)
    deptId = BigIntAsStringField(source="dept_id", read_only=True)
    bizKey = serializers.ModelField(
        model_field=PrintTemplate._meta.get_field("biz_key"), source="biz_key", required=False
    )
    templateJson = serializers.ModelField(
        model_field=PrintTemplate._meta.get_field("template_json"),
        source="template_json",
        required=False,
    )
    paperSize = serializers.ModelField(
        model_field=PrintTemplate._meta.get_field("paper_size"), source="paper_size", required=False
    )
    isDefault = serializers.ModelField(
        model_field=PrintTemplate._meta.get_field("is_default"), source="is_default", required=False
    )
    createTime = serializers.DateTimeField(
        source="create_time", read_only=True, format="%Y-%m-%d %H:%M:%S"
    )

    class Meta:
        model = PrintTemplate
        fields = [
            "id",
            "companyId",
            "deptId",
            "code",
            "name",
            "module",
            "bizKey",
            "templateJson",
            "paperSize",
            "isDefault",
            "status",
            "createTime",
        ]
