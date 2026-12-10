"""ERP对接序列化器（只读骨架，二期补充写入校验）。"""

from rest_framework import serializers

from core.serializers import BigIntAsStringField

from .models import ErpSyncLog


class ErpSyncLogSerializer(serializers.ModelSerializer):
    id = BigIntAsStringField(read_only=True)
    companyId = BigIntAsStringField(source="company_id", read_only=True)
    deptId = BigIntAsStringField(source="dept_id", read_only=True)
    systemCode = serializers.ModelField(
        model_field=ErpSyncLog._meta.get_field("system_code"), source="system_code", required=False
    )
    bizType = serializers.ModelField(
        model_field=ErpSyncLog._meta.get_field("biz_type"), source="biz_type", required=False
    )
    bizId = serializers.ModelField(
        model_field=ErpSyncLog._meta.get_field("biz_id"), source="biz_id", required=False
    )
    requestBody = serializers.ModelField(
        model_field=ErpSyncLog._meta.get_field("request_body"),
        source="request_body",
        required=False,
    )
    responseBody = serializers.ModelField(
        model_field=ErpSyncLog._meta.get_field("response_body"),
        source="response_body",
        required=False,
    )
    retryCount = serializers.ModelField(
        model_field=ErpSyncLog._meta.get_field("retry_count"), source="retry_count", required=False
    )
    errorMsg = serializers.ModelField(
        model_field=ErpSyncLog._meta.get_field("error_msg"), source="error_msg", required=False
    )
    createTime = serializers.DateTimeField(
        source="create_time", read_only=True, format="%Y-%m-%d %H:%M:%S"
    )

    class Meta:
        model = ErpSyncLog
        fields = [
            "id",
            "companyId",
            "deptId",
            "systemCode",
            "direction",
            "bizType",
            "bizId",
            "requestBody",
            "responseBody",
            "status",
            "retryCount",
            "errorMsg",
            "createTime",
        ]
