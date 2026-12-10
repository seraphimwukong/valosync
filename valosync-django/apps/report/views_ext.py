"""报表扩展点：统一的汇总查询规范（docs/architecture/01-architecture.md §6.3）。

GET /api/v1/report/<biz>?group_by=company|dept|month&date_from=YYYY-MM-DD&date_to=YYYY-MM-DD[&cross_company=1]

- 不带 cross_company：只统计当前公司。
- cross_company=1：需要 report:cross 权限，且报表定义 allow_cross=1（未定义的 biz 按不允许处理，
  平台超管除外）；范围 = 当前用户可切换的公司（平台超管为当前集团全部公司）；写安全日志 CROSS_COMPANY_ACCESS。
- 数据由各业务模块注册的数据源提供（core.report_registry，业务模块在 AppConfig.ready() 里注册）；
  biz 没有对应数据源时 rows 为空、provider="todo"，返回结构不变。

GET /api/v1/report/providers：可用数据源清单（报表设计器绑定数据用）。
"""

from datetime import date

from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView

from apps.system.company.models import Company
from core.audit.security import write_security_log
from core.exceptions.business import BusinessException
from core.permissions.decorators import permission_required
from core.permissions.perms import HasPerm, user_perms
from core.permissions.tenant_perms import TenantRequired
from core.report_registry import get_report_provider, list_report_providers
from core.response import success
from core.security.reauth import assert_reauth
from core.tenant.context import require_current_tenant, tenant_bypass

from . import permissions as perms
from .models import ReportDefinition

GROUP_BY = {"company", "dept", "month"}
MAX_SPAN_DAYS = 366


def _parse_date(value, name):
    if not value:
        return None
    try:
        return date.fromisoformat(value)
    except ValueError:
        raise BusinessException(f"{name} 格式应为 YYYY-MM-DD", code="A0400", status=400)


class ReportQueryView(APIView):
    permission_classes = [IsAuthenticated, TenantRequired, HasPerm]
    action = "get"

    @permission_required([perms.LIST])
    @extend_schema(
        tags=["20.报表系统"],
        summary="报表汇总查询（统一规范，首期返回空数据）",
        parameters=[
            OpenApiParameter("group_by", str, enum=sorted(GROUP_BY)),
            OpenApiParameter("date_from", str),
            OpenApiParameter("date_to", str),
            OpenApiParameter("cross_company", int, enum=[0, 1]),
        ],
    )
    def get(self, request, biz: str, *args, **kwargs):
        ctx = require_current_tenant()
        group_by = request.query_params.get("group_by") or "company"
        if group_by not in GROUP_BY:
            raise BusinessException(f"group_by 只能是 {sorted(GROUP_BY)}", code="A0400", status=400)
        date_from = _parse_date(request.query_params.get("date_from"), "date_from")
        date_to = _parse_date(request.query_params.get("date_to"), "date_to")
        if date_from and date_to:
            if date_from > date_to:
                raise BusinessException("date_from 不能晚于 date_to", code="A0400", status=400)
            if (date_to - date_from).days > MAX_SPAN_DAYS:
                raise BusinessException(
                    f"查询跨度不能超过 {MAX_SPAN_DAYS} 天", code="A0400", status=400
                )

        cross = request.query_params.get("cross_company") in ("1", "true")
        company_ids = [ctx.company_id]
        if cross:
            if not (ctx.is_platform_admin or perms.REPORT_CROSS in set(user_perms(request))):
                write_security_log(
                    "PERMISSION_DENIED",
                    request=request,
                    ctx=ctx,
                    risk_level=2,
                    resource=f"report:{biz}",
                    detail={"reason": "missing report:cross"},
                )
                raise BusinessException(
                    "没有跨公司汇总权限（report:cross）", code="A0301", status=403
                )
            assert_reauth(request)  # 跨公司汇总属于敏感操作：需要 X-Reauth-Token
            definition = ReportDefinition.all_objects.filter(
                group_id=ctx.group_id, biz=biz, is_deleted=0
            ).first()
            if not ctx.is_platform_admin and not (definition and definition.allow_cross == 1):
                raise BusinessException("该报表未开放跨公司汇总", code="A0301", status=403)
            qs = Company.objects.filter(group_id=ctx.group_id, is_deleted=0, status=1)
            if ctx.switchable_company_ids is not None:
                qs = qs.filter(id__in=list(ctx.switchable_company_ids))
            company_ids = sorted(qs.values_list("id", flat=True))
            write_security_log(
                "CROSS_COMPANY_ACCESS",
                request=request,
                ctx=ctx,
                risk_level=1,
                resource=f"report:{biz}",
                detail={"company_ids": company_ids, "group_by": group_by},
            )

        rows, columns, summary = [], [], {}
        provider = get_report_provider(biz)
        if provider is not None and provider.func is not None:
            with tenant_bypass():
                columns, rows, summary = provider.func(
                    ctx=ctx,
                    company_ids=company_ids,
                    group_by=group_by,
                    date_from=date_from,
                    date_to=date_to,
                )
        return success(
            {
                "biz": biz,
                "groupBy": group_by,
                "dateFrom": date_from.isoformat() if date_from else None,
                "dateTo": date_to.isoformat() if date_to else None,
                "scope": {"crossCompany": cross, "companyIds": [str(c) for c in company_ids]},
                "columns": columns,
                "rows": rows,
                "summary": summary,
                "provider": "ready" if provider else "todo",
            }
        )


class ReportProviderListView(APIView):
    """报表数据源清单：报表设计器里给表格 / 图表选择数据源与指标。"""

    permission_classes = [IsAuthenticated, TenantRequired, HasPerm]
    action = "get"

    @permission_required([perms.LIST])
    @extend_schema(tags=["20.报表系统"], summary="可用报表数据源（biz / 名称 / 模块 / 指标）")
    def get(self, request, *args, **kwargs):
        return success([provider.describe() for provider in list_report_providers()])
