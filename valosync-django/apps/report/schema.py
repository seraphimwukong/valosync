"""报表设计器 schema 校验（与前端 @packages/lowcode-engine 的 ReportSchema v1 对应）。

只校验结构和上限，不理解组件的样式细节：
- 顶层 {"version": 1, "widgets": [...]}，可选 "title"；
- 组件 type ∈ text / table / chart；span 1~24；height 60~1200；
- 表格 / 图表的 dataSource.biz 只能是字母开头的编码，groupBy ∈ company / dept / month；
- 组件数 ≤ 50，整体序列化后 ≤ 200 KB，防止把大对象塞进报表定义。
"""

import json
import re

from rest_framework import serializers

SCHEMA_VERSION = 1
WIDGET_TYPES = {"text", "table", "chart"}
CHART_TYPES = {"bar", "line", "pie"}
GROUP_BY = {"company", "dept", "month"}
MAX_WIDGETS = 50
MAX_BYTES = 200 * 1024
BIZ_RE = re.compile(r"^[A-Za-z][\w-]{0,63}$")
ID_RE = re.compile(r"^[\w-]{1,32}$")


def _fail(message: str):
    raise serializers.ValidationError(message)


def _int_in(value, low: int, high: int, name: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or not low <= value <= high:
        _fail(f"{name} 应为 {low}~{high} 的整数")
    return value


def validate_report_schema(value):
    if value is None:
        return None
    if not isinstance(value, dict):
        _fail("schema 必须是对象")
    if value.get("version") != SCHEMA_VERSION:
        _fail(f"schema.version 只支持 {SCHEMA_VERSION}")
    if len(json.dumps(value, ensure_ascii=False).encode("utf-8")) > MAX_BYTES:
        _fail(f"schema 过大（上限 {MAX_BYTES // 1024} KB）")
    title = value.get("title")
    if title is not None and (not isinstance(title, str) or len(title) > 100):
        _fail("schema.title 最长 100 个字符")

    widgets = value.get("widgets")
    if not isinstance(widgets, list):
        _fail("schema.widgets 必须是数组")
    if len(widgets) > MAX_WIDGETS:
        _fail(f"组件数不能超过 {MAX_WIDGETS}")

    seen: set[str] = set()
    for index, widget in enumerate(widgets, start=1):
        where = f"第 {index} 个组件"
        if not isinstance(widget, dict):
            _fail(f"{where}格式不正确")
        wid = widget.get("id")
        if not isinstance(wid, str) or not ID_RE.match(wid) or wid in seen:
            _fail(f"{where}的 id 缺失、重复或含非法字符")
        seen.add(wid)
        wtype = widget.get("type")
        if wtype not in WIDGET_TYPES:
            _fail(f"{where}的类型只能是 {sorted(WIDGET_TYPES)}")
        _int_in(widget.get("span"), 1, 24, f"{where}的宽度 span")
        _int_in(widget.get("height"), 60, 1200, f"{where}的高度 height")
        props = widget.get("props", {})
        if not isinstance(props, dict):
            _fail(f"{where}的 props 必须是对象")

        if wtype == "text":
            content = props.get("content", "")
            if not isinstance(content, str) or len(content) > 2000:
                _fail(f"{where}的文本最长 2000 个字符")
            continue

        source = widget.get("dataSource")
        if not isinstance(source, dict):
            _fail(f"{where}需要绑定数据源")
        biz = source.get("biz")
        if not isinstance(biz, str) or not BIZ_RE.match(biz):
            _fail(f"{where}的数据源编码不正确")
        if source.get("groupBy", "company") not in GROUP_BY:
            _fail(f"{where}的分组只能是 {sorted(GROUP_BY)}")
        metrics = source.get("metrics", [])
        if (
            not isinstance(metrics, list)
            or len(metrics) > 10
            or not all(isinstance(m, str) for m in metrics)
        ):
            _fail(f"{where}的指标最多 10 个")
        if wtype == "chart" and props.get("chartType", "bar") not in CHART_TYPES:
            _fail(f"{where}的图表类型只能是 {sorted(CHART_TYPES)}")
    return value
