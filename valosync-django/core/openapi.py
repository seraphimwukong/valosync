"""openapi 模块。

1. 文档响应结构辅助函数 resp / page_resp（youlai 原有）。
2. drf-spectacular 扩展：自定义认证类 VersionedJWTAuthentication、BigIntAsStringField。
   扩展在 apps.system.apps.SystemConfig.ready() 中导入本模块时注册。
"""

import re

from drf_spectacular.extensions import (
    OpenApiAuthenticationExtension,
    OpenApiSerializerFieldExtension,
)
from drf_spectacular.openapi import AutoSchema
from drf_spectacular.plumbing import build_bearer_security_scheme_object
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import inline_serializer
from rest_framework import serializers
from rest_framework.generics import GenericAPIView


def resp(name: str, data_serializer):
    """OpenAPI 标准响应结构：{code,msg,data}。

    Args:
        name: 序列化器名称
        data_serializer: 数据字段的序列化器

    Returns:
        inline_serializer 生成的响应序列化器
    """
    return inline_serializer(
        name=name,
        fields={
            "code": serializers.CharField(),
            "msg": serializers.CharField(),
            "data": data_serializer,
        },
    )


def page_resp(name: str, item_serializer):
    """OpenAPI 分页响应结构：{code,msg,data:{list,total}}。

    Args:
        name: 序列化器名称
        item_serializer: 列表项的序列化器

    Returns:
        inline_serializer 生成的分页响应序列化器
    """
    return inline_serializer(
        name=name,
        fields={
            "code": serializers.CharField(),
            "msg": serializers.CharField(),
            "data": inline_serializer(
                name=f"{name}Data",
                fields={
                    "list": item_serializer,
                    "total": serializers.IntegerField(),
                },
            ),
        },
    )


class VersionedJWTAuthenticationScheme(OpenApiAuthenticationExtension):
    target_class = "apps.auth.utils.jwt_authentication.VersionedJWTAuthentication"
    name = "jwtAuth"
    match_subclasses = True
    priority = 1

    def get_security_definition(self, auto_schema):
        return build_bearer_security_scheme_object(
            header_name="Authorization", token_prefix="Bearer", bearer_format="JWT"
        )


class BigIntAsStringFieldExtension(OpenApiSerializerFieldExtension):
    """BigInt 主键/外键以字符串传输，防止前端 JS 精度丢失。"""

    target_class = "core.serializers.BigIntAsStringField"
    match_subclasses = True

    def map_serializer_field(self, auto_schema, direction):
        return {"type": "string", "pattern": r"^\d+$", "example": "1"}


class ApiResultSerializer(serializers.Serializer):
    """统一响应外壳 {code,msg,data}；未声明响应结构的接口用它兜底（data 为任意 JSON）。"""

    code = serializers.CharField(help_text="00000 表示成功")
    msg = serializers.CharField()
    data = serializers.JSONField(allow_null=True, required=False)


_ACTIONS = ("partial_update", "retrieve", "list", "create", "update", "destroy")


class ValoAutoSchema(AutoSchema):
    """项目级 AutoSchema（REST_FRAMEWORK.DEFAULT_SCHEMA_CLASS）。

    1. 普通 APIView / ViewSet（无序列化器）未用 @extend_schema 声明时：
       请求体按任意 JSON 对象、响应按 ApiResult 外壳生成，而不是告警后丢弃接口。
    2. operationId 带上路径参数名，避免同一视图挂在多个路径时冲突
       （如 /forms/{form_id} 与 /forms/{ids} → v1_forms_by_form_id_* / v1_forms_by_ids_*）。
    """

    def _is_plain_view(self) -> bool:
        view = self.view
        if isinstance(view, GenericAPIView):
            return False
        return not (
            callable(getattr(view, "get_serializer", None))
            or callable(getattr(view, "get_serializer_class", None))
            or hasattr(view, "serializer_class")
        )

    def get_request_serializer(self):
        if self._is_plain_view():
            return OpenApiTypes.OBJECT
        return super().get_request_serializer()

    def get_response_serializers(self):
        if self._is_plain_view():
            return ApiResultSerializer
        return super().get_response_serializers()

    def get_operation_id(self):
        operation_id = super().get_operation_id()
        params = re.findall(r"{(\w+)}", self.path)
        if not params:
            return operation_id
        for action in _ACTIONS:
            suffix = "_" + action
            if operation_id.endswith(suffix):
                head = operation_id[: -len(suffix)]
                return f"{head}_by_{'_'.join(params)}{suffix}"
        return operation_id


__all__ = [
    "resp",
    "page_resp",
    "ApiResultSerializer",
    "ValoAutoSchema",
]
