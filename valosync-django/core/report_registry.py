"""报表数据源注册表（report 模块与各业务模块之间的约定，放在 core 里，双方都不互相 import）。

业务模块在自己的 AppConfig.ready() 里注册数据源：

    from core.report_registry import register_report_provider

    @register_report_provider(
        biz="vehicle_summary", name="车辆统计", module="vehicle",
        metrics=[{"key": "total", "label": "车辆数"}, ...],
    )
    def vehicle_summary(*, ctx, company_ids, group_by, date_from, date_to):
        ...
        return columns, rows, summary

- 调用方（apps.report.views_ext.ReportQueryView）已做完权限、跨公司校验，并在 tenant_bypass() 中调用；
  数据源只能按传入的 company_ids 取数，不得自行扩大范围。
- columns：[{"key": "label", "label": "公司"}, {"key": "total", "label": "车辆数"}]，第一列是维度。
- rows：[{"key": "2", "label": "A 分公司", "total": 12}]；summary：{"total": 30}。
- metrics：给报表设计器展示可选指标，key 必须出现在 rows 里。
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field

ProviderFunc = Callable[..., tuple[list[dict], list[dict], dict]]


@dataclass(frozen=True)
class ReportProvider:
    biz: str
    name: str
    module: str
    metrics: list[dict] = field(default_factory=list)
    func: ProviderFunc | None = None

    def describe(self) -> dict:
        return {
            "biz": self.biz,
            "name": self.name,
            "module": self.module,
            "metrics": list(self.metrics),
        }


_PROVIDERS: dict[str, ReportProvider] = {}


def register_report_provider(*, biz: str, name: str, module: str, metrics: list[dict]):
    """装饰器：注册报表数据源（同名重复注册以后者为准，便于开发期热重载）。"""

    def decorator(func: ProviderFunc) -> ProviderFunc:
        _PROVIDERS[biz] = ReportProvider(
            biz=biz, name=name, module=module, metrics=list(metrics), func=func
        )
        return func

    return decorator


def get_report_provider(biz: str) -> ReportProvider | None:
    return _PROVIDERS.get(biz)


def list_report_providers() -> list[ReportProvider]:
    return sorted(_PROVIDERS.values(), key=lambda p: (p.module, p.biz))
