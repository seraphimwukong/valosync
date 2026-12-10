"""工作流扩展点：审批回调（占位实现）。

POST /api/v1/workflow/callback
  Header: Idempotency-Key（必填，同一回调重复投递只处理一次）
  Body:   {"instanceId": "1", "taskId": "1", "action": "approve|reject|transfer|withdraw", "comment": "..."}

首期只做：鉴权（登录 + workflow:task:approve）、参数校验、幂等、写操作日志，返回 accepted。
二期接入引擎后在 handle_callback() 中推进实例状态，并回调业务模块（按 biz_key 分发）。
"""

from django.core.cache import cache
from drf_spectacular.utils import OpenApiParameter, extend_schema, inline_serializer
from rest_framework import serializers
from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView

from apps.system.logs.models import ActionType, LogModule
from apps.system.utils.decorators import operation_log
from core.exceptions.business import BusinessException
from core.permissions.decorators import permission_required
from core.permissions.perms import HasPerm
from core.permissions.tenant_perms import TenantRequired
from core.response import success
from core.tenant.context import require_current_tenant

from . import permissions as perms

ACTIONS = {"approve", "reject", "transfer", "withdraw"}


def handle_callback(*, ctx, instance_id: int, task_id: int, action: str, comment: str) -> dict:
    """TODO(二期)：推进 wf_instance / wf_task，并通知业务模块。"""
    return {
        "instanceId": str(instance_id),
        "taskId": str(task_id),
        "action": action,
        "status": "accepted",
    }


class WorkflowCallbackView(APIView):
    permission_classes = [IsAuthenticated, TenantRequired, HasPerm]
    action = "post"

    @permission_required([perms.WORKFLOW_TASK_APPROVE])
    @operation_log("审批回调", module=LogModule.OTHER, action_type=ActionType.OTHER)
    @extend_schema(
        tags=["20.工作流"],
        summary="审批回调（占位）",
        parameters=[
            OpenApiParameter(
                "Idempotency-Key", location=OpenApiParameter.HEADER, required=True, type=str
            )
        ],
        request=inline_serializer(
            "WorkflowCallbackRequest",
            fields={
                "instanceId": serializers.CharField(),
                "taskId": serializers.CharField(),
                "action": serializers.ChoiceField(choices=sorted(ACTIONS)),
                "comment": serializers.CharField(required=False),
            },
        ),
    )
    def post(self, request, *args, **kwargs):
        ctx = require_current_tenant()
        key = (request.headers.get("Idempotency-Key") or "").strip()
        if not key or len(key) > 128:
            raise BusinessException("缺少 Idempotency-Key 请求头", code="A0400", status=400)
        body = request.data or {}
        try:
            instance_id, task_id = int(body.get("instanceId")), int(body.get("taskId"))
        except (TypeError, ValueError):
            raise BusinessException("instanceId / taskId 格式不正确", code="A0400", status=400)
        action = body.get("action")
        if action not in ACTIONS:
            raise BusinessException(f"action 只能是 {sorted(ACTIONS)}", code="A0400", status=400)

        cache_key = f"wf:callback:{ctx.company_id}:{key}"
        cached = cache.get(cache_key)
        if cached is not None:
            return success(cached, msg="重复回调，已忽略")
        result = handle_callback(
            ctx=ctx,
            instance_id=instance_id,
            task_id=task_id,
            action=action,
            comment=str(body.get("comment") or "")[:500],
        )
        cache.set(cache_key, result, timeout=24 * 3600)
        return success(result)
