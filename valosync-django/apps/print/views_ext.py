"""打印模板扩展点：渲染测试（占位实现）。

POST /api/v1/print/render-test
  {"templateId": "1"}                       用已保存的模板
  {"templateJson": {"html": "..."}, "paperSize": "A4"}   用临时模板
  "data": {"orderNo": "W001", ...}           业务数据

占位渲染：把 html 中的 {{key}} 替换为 data[key]（HTML 转义），返回 {html, paperSize}。
二期替换为 hiprint 模板 JSON（前端渲染）或 WeasyPrint 出 PDF（后端渲染）。
"""

import re

from django.utils.html import escape
from drf_spectacular.utils import extend_schema, inline_serializer
from rest_framework import serializers
from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView

from core.exceptions.business import BusinessException
from core.permissions.decorators import permission_required
from core.permissions.perms import HasPerm
from core.permissions.tenant_perms import TenantRequired
from core.response import success

from . import permissions as perms
from .models import PrintTemplate

_PLACEHOLDER = re.compile(r"\{\{\s*([A-Za-z_][A-Za-z0-9_.]*)\s*\}\}")
PAPER_SIZES = {"A4", "A5", "B5", "80mm", "58mm"}


def render_placeholder(html: str, data: dict) -> str:
    def lookup(path: str):
        cur = data
        for part in path.split("."):
            if not isinstance(cur, dict):
                return ""
            cur = cur.get(part, "")
        return "" if cur is None else cur

    return _PLACEHOLDER.sub(lambda m: escape(str(lookup(m.group(1)))), html or "")


class RenderTestView(APIView):
    permission_classes = [IsAuthenticated, TenantRequired, HasPerm]
    action = "post"  # 让 HasPerm 读取 post 上声明的权限

    @permission_required([perms.PRINT_TEMPLATE_RENDER])
    @extend_schema(
        tags=["20.打印模板"],
        summary="模板渲染测试（占位）",
        request=inline_serializer(
            "PrintRenderRequest",
            fields={
                "templateId": serializers.CharField(required=False),
                "templateJson": serializers.JSONField(required=False),
                "paperSize": serializers.CharField(required=False),
                "data": serializers.JSONField(required=False),
            },
        ),
    )
    def post(self, request, *args, **kwargs):
        body = request.data or {}
        data = body.get("data") or {}
        if not isinstance(data, dict):
            raise BusinessException("data 必须是对象", code="A0400", status=400)
        if body.get("templateId"):
            tpl = PrintTemplate.objects.filter(
                id=int(body["templateId"])
            ).first()  # TenantManager：只查当前公司
            if tpl is None:
                raise BusinessException("模板不存在", code="C0113", status=404)
            template_json, paper = tpl.template_json or {}, tpl.paper_size
        else:
            template_json, paper = body.get("templateJson") or {}, body.get("paperSize") or "A4"
        if not isinstance(template_json, dict):
            raise BusinessException("templateJson 必须是对象", code="A0400", status=400)
        if paper not in PAPER_SIZES and not re.fullmatch(r"\d{2,4}x\d{2,4}mm", str(paper)):
            raise BusinessException("不支持的纸张规格", code="A0400", status=400)
        return success(
            {
                "html": render_placeholder(template_json.get("html", ""), data),
                "paperSize": paper,
                "engine": "placeholder",
            }
        )
