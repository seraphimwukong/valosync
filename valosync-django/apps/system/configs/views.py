"""系统管理-系统配置视图。"""

from django.core.cache import cache
from django.shortcuts import get_object_or_404
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import serializers
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import IsAuthenticated

from apps.system.configs.models import SysConfig
from apps.system.logs.models import ActionType, LogModule
from apps.system.utils.decorators import operation_log
from core.openapi import page_resp, resp
from core.permissions.decorators import permission_required
from core.permissions.perms import HasPerm
from core.response import error, success
from core.tenant.context import require_current_tenant
from core.viewsets import BaseModelViewSet

from .filters import ConfigFilter
from .serializers import (
    ConfigCreateSerializer,
    ConfigFormSerializer,
    ConfigPageSerializer,
    ConfigUpdateSerializer,
)


@extend_schema(tags=["07.系统配置"])
class ConfigViewSet(BaseModelViewSet):
    """系统管理-系统配置ViewSet。"""

    # 使用 settings 中的默认认证类（VersionedJWT / RedisToken），支持令牌吊销
    permission_classes = [IsAuthenticated, HasPerm]
    queryset = SysConfig.objects.filter(is_deleted=0).order_by("-create_time")
    filterset_class = ConfigFilter

    # 参数可见：平台级（group_id 空）+ 本集团覆盖；平台级参数只有平台超管能改
    def get_queryset(self):
        from django.db.models import Q

        ctx = require_current_tenant()
        qs = SysConfig.objects.filter(is_deleted=0)
        if not ctx.is_platform_admin:
            qs = qs.filter(Q(group_id__isnull=True) | Q(group_id=ctx.group_id))
        return qs.order_by("-create_time")

    @staticmethod
    def _assert_editable(config):
        ctx = require_current_tenant()
        if ctx.is_platform_admin:
            return
        if config.group_id is None or config.group_id != ctx.group_id:
            raise PermissionDenied(
                "平台级参数只能由平台超级管理员修改，可新增同名参数作为本集团覆盖"
            )

    def get_serializer_class(self):
        if self.action == "list":
            return ConfigPageSerializer
        if self.action == "create":
            return ConfigCreateSerializer
        if self.action in ["update", "partial_update"]:
            return ConfigUpdateSerializer
        if self.action == "form":
            return ConfigFormSerializer
        return ConfigPageSerializer

    @permission_required(["sys:config:list"])
    @operation_log("配置列表", module=LogModule.CONFIG, action_type=ActionType.LIST)
    @extend_schema(
        summary="系统配置分页列表",
        parameters=[
            OpenApiParameter(
                name="configName",
                location=OpenApiParameter.QUERY,
                required=False,
                type=str,
                description="配置名称关键字",
            ),
            OpenApiParameter(
                name="configKey",
                location=OpenApiParameter.QUERY,
                required=False,
                type=str,
                description="配置键关键字",
            ),
            OpenApiParameter(
                name="pageNum",
                location=OpenApiParameter.QUERY,
                required=False,
                type=int,
                description="页码（默认 1）",
            ),
            OpenApiParameter(
                name="pageSize",
                location=OpenApiParameter.QUERY,
                required=False,
                type=int,
                description="每页记录数（默认 10）",
            ),
        ],
        responses=page_resp("ConfigPageResult", ConfigPageSerializer(many=True)),
    )
    def list(self, request, *args, **kwargs):
        resp = super().list(request, *args, **kwargs)
        if isinstance(getattr(resp, "data", None), dict) and "msg" in resp.data:
            resp.data["msg"] = "操作成功"
        return resp

    @permission_required(["sys:config:create"])
    @operation_log("新增配置", module=LogModule.CONFIG, action_type=ActionType.INSERT)
    @extend_schema(
        summary="新增系统配置",
        request=ConfigCreateSerializer,
        responses=resp(
            "ConfigCreateResult", serializers.JSONField(required=False, allow_null=True)
        ),
    )
    def create(self, request, *args, **kwargs):
        serializer = ConfigCreateSerializer(data=request.data, context={"request": request})
        if not serializer.is_valid():
            return error(serializer.errors, code="A0400", status=400)

        ctx = require_current_tenant()
        serializer.save(group_id=None if ctx.is_platform_admin else ctx.group_id)
        cache.delete("sys_config_all")
        return success(None, msg="新增成功")

    @permission_required(["sys:config:update"])
    @operation_log("修改配置", module=LogModule.CONFIG, action_type=ActionType.UPDATE)
    @extend_schema(
        summary="修改系统配置",
        request=ConfigUpdateSerializer,
        responses=resp(
            "ConfigUpdateResult", serializers.JSONField(required=False, allow_null=True)
        ),
    )
    def update(self, request, *args, **kwargs):
        config = self.get_object()
        self._assert_editable(config)
        data = request.data.copy() if hasattr(request.data, "copy") else dict(request.data)
        # clearable 字段：前端丢 key = 清空，补 None
        for field in ["remark", "configValue"]:
            if field not in data:
                data[field] = None
        serializer = ConfigUpdateSerializer(
            config, data=data, context={"request": request}, partial=True
        )
        if not serializer.is_valid():
            return error(serializer.errors, code="A0400", status=400)

        serializer.save()
        cache.delete("sys_config_all")
        return success(None, msg="修改成功")

    @permission_required(["sys:config:delete"])
    @operation_log("删除配置", module=LogModule.CONFIG, action_type=ActionType.DELETE)
    @extend_schema(
        summary="删除系统配置",
        parameters=[
            OpenApiParameter(
                name="ids",
                location=OpenApiParameter.PATH,
                required=True,
                type=str,
                description="配置ID，多个以英文逗号(,)分割",
            ),
        ],
        responses=resp(
            "ConfigDeleteResult", serializers.JSONField(required=False, allow_null=True)
        ),
    )
    def destroy(self, request, *args, **kwargs):
        ids = kwargs.get(self.lookup_url_kwarg or self.lookup_field)
        if not ids:
            return error("请指定要删除的配置ID", code="A0400", status=400)

        id_list = str(ids).split(",")
        try:
            id_list = [int(i) for i in id_list if i]
        except ValueError:
            return error("配置ID格式不正确", code="A0400", status=400)

        if not id_list:
            return error("请指定要删除的配置ID", code="A0400", status=400)

        configs = self.get_queryset().filter(id__in=id_list)
        for config in configs:
            self._assert_editable(config)
        for config in configs:
            config.is_deleted = 1
            config.update_by = (
                request.user.id if hasattr(request, "user") and request.user else None
            )
            config.save(update_fields=["is_deleted", "update_by"])

        cache.delete("sys_config_all")
        return success(None, msg="删除成功")

    @permission_required(["sys:config:list"])
    @extend_schema(
        summary="系统配置表单数据",
        responses=resp("ConfigFormResult", ConfigFormSerializer()),
    )
    @action(methods=["get"], detail=True, url_path="form")
    def form(self, request, pk=None, *args, **kwargs):
        config = get_object_or_404(self.get_queryset(), id=pk)
        serializer = ConfigFormSerializer(config)
        return success(serializer.data, msg="操作成功")

    @permission_required(["sys:config:refresh"])
    @extend_schema(
        summary="刷新系统配置缓存",
        responses=resp(
            "ConfigRefreshResult", serializers.JSONField(required=False, allow_null=True)
        ),
    )
    @action(methods=["put"], detail=False, url_path="refresh")
    def refresh(self, request, *args, **kwargs):
        cache.delete("sys_config_all")
        configs = SysConfig.objects.filter(is_deleted=0)
        config_dict = {config.config_key: config.config_value for config in configs}
        cache.set("sys_config_all", config_dict, timeout=3600)
        return success(None, msg="刷新缓存成功")
