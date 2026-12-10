"""车辆管理提供给报表系统的数据源（在 VehicleConfig.ready() 里注册）。

vehicle_summary：按 公司 / 部门 / 月份（创建时间）统计车辆数、启用数、待审批数。
只按调用方传入的 company_ids 取数（报表系统已做权限与跨公司校验）。
"""

from django.db.models import Count, F, Q
from django.db.models.functions import TruncMonth

from core.report_registry import register_report_provider

from .models import Car

METRICS = [
    {"key": "total", "label": "车辆数"},
    {"key": "enabled", "label": "启用"},
    {"key": "pending", "label": "待审批"},
]
DIMENSION_LABEL = {"company": "公司", "dept": "部门", "month": "月份"}


@register_report_provider(biz="vehicle_summary", name="车辆统计", module="vehicle", metrics=METRICS)
def vehicle_summary(*, ctx, company_ids, group_by, date_from, date_to):
    qs = Car.all_objects.filter(company_id__in=company_ids, is_deleted=0)
    if date_from:
        qs = qs.filter(create_time__date__gte=date_from)
    if date_to:
        qs = qs.filter(create_time__date__lte=date_to)

    aggregates = {
        "total": Count("id"),
        "enabled": Count("id", filter=Q(status=1)),
        "pending": Count("id", filter=Q(approve_status=0)),
    }
    if group_by == "month":
        grouped = (
            qs.annotate(dim=TruncMonth("create_time"))
            .values("dim")
            .annotate(**aggregates)
            .order_by("dim")
        )
        labels = {}
    else:
        field = "company_id" if group_by == "company" else "dept_id"
        grouped = qs.values(dim=F(field)).annotate(**aggregates).order_by("dim")
        labels = _labels(group_by, [row["dim"] for row in grouped])

    rows = []
    for row in grouped:
        dim = row["dim"]
        if group_by == "month":
            key = label = dim.strftime("%Y-%m") if dim else "-"
        else:
            key = str(dim) if dim is not None else ""
            label = labels.get(dim, "未分配" if dim is None else key)
        rows.append({"key": key, "label": label, **{m["key"]: row[m["key"]] for m in METRICS}})

    columns = [{"key": "label", "label": DIMENSION_LABEL[group_by]}, *METRICS]
    summary = {m["key"]: sum(r[m["key"]] for r in rows) for m in METRICS}
    return columns, rows, summary


def _labels(group_by, ids):
    ids = [i for i in ids if i is not None]
    if not ids:
        return {}
    if group_by == "company":
        from apps.system.company.models import Company

        return dict(Company.objects.filter(id__in=ids).values_list("id", "name"))
    from apps.system.dept.models import Department

    return dict(Department.objects.filter(id__in=ids).values_list("id", "name"))
