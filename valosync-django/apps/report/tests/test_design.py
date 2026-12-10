"""P3b 报表设计器：报表定义 CRUD + schema 校验 + 数据源清单 + 车辆统计数据源。

依赖 sql/postgresql/upgrade/20261208_report_schema.sql（report_definition.schema 列）。
"""

import pytest

pytestmark = pytest.mark.django_db

URL = "/api/v1/report/"


def _schema(**extra):
    return {
        "version": 1,
        "title": "车辆概览",
        "widgets": [
            {
                "id": "w1",
                "type": "text",
                "span": 24,
                "height": 80,
                "props": {"content": "车辆概览", "fontSize": 20},
            },
            {
                "id": "w2",
                "type": "chart",
                "span": 12,
                "height": 320,
                "props": {"chartType": "bar"},
                "dataSource": {
                    "biz": "vehicle_summary",
                    "groupBy": "company",
                    "metrics": ["total", "enabled"],
                },
            },
            {
                "id": "w3",
                "type": "table",
                "span": 12,
                "height": 320,
                "props": {},
                "dataSource": {"biz": "vehicle_summary", "groupBy": "month", "metrics": []},
            },
        ],
        **extra,
    }


def _post(c, **body):
    return c.post(
        URL,
        {"biz": "rpt_vehicle", "name": "车辆概览", "schema": _schema(), **body},
        content_type="application/json",
    ).json()


def test_crud_roundtrip_with_schema(api):
    c = api("a_admin")
    created = _post(c)
    assert created["code"] == "00000", created
    rid = created["data"]["id"]
    assert created["data"]["companyId"] == "2"

    # 列表不带 schema，详情带
    row = next(r for r in c.get(URL).json()["data"]["list"] if r["id"] == rid)
    assert "schema" not in row
    detail = c.get(f"{URL}{rid}/form").json()["data"]
    assert detail["schema"]["widgets"][1]["dataSource"]["biz"] == "vehicle_summary"

    schema = _schema()
    schema["widgets"].pop()
    updated = c.put(
        f"{URL}{rid}", {"schema": schema, "name": "车辆概览 v2"}, content_type="application/json"
    ).json()
    assert updated["code"] == "00000", updated
    assert (
        len(updated["data"]["schema"]["widgets"]) == 2 and updated["data"]["name"] == "车辆概览 v2"
    )

    assert c.delete(f"{URL}{rid}").json()["code"] == "00000"
    assert c.get(f"{URL}{rid}/form").status_code == 404


def test_biz_unique_reserved_and_format(api):
    c = api("a_admin")
    assert _post(c)["code"] == "00000"
    assert _post(c)["code"] != "00000"  # 集团内唯一
    assert _post(c, biz="providers")["code"] != "00000"  # 与固定路径冲突
    assert _post(c, biz="123")["code"] != "00000"  # 字母开头


@pytest.mark.parametrize(
    "bad",
    [
        {"version": 2, "widgets": []},
        {"version": 1, "widgets": [{"id": "w1", "type": "iframe", "span": 24, "height": 100}]},
        {"version": 1, "widgets": [{"id": "w1", "type": "text", "span": 30, "height": 100}]},
        {
            "version": 1,
            "widgets": [
                {
                    "id": "w1",
                    "type": "chart",
                    "span": 12,
                    "height": 300,
                    "props": {"chartType": "bar"},
                }
            ],
        },
        {
            "version": 1,
            "widgets": [
                {"id": "w1", "type": "text", "span": 24, "height": 80},
                {"id": "w1", "type": "text", "span": 24, "height": 80},
            ],
        },
    ],
)
def test_invalid_schema_rejected(api, bad):
    body = _post(api("a_admin"), biz="rpt_bad", schema=bad)
    assert body["code"] != "00000", bad


def test_employee_cannot_design(api):
    resp = api("a_user").post(URL, {"biz": "rpt_x", "name": "x"}, content_type="application/json")
    assert resp.status_code == 403


def test_providers_list(api):
    body = api("a_admin").get(f"{URL}providers").json()
    assert body["code"] == "00000"
    vehicle = next(p for p in body["data"] if p["biz"] == "vehicle_summary")
    assert {m["key"] for m in vehicle["metrics"]} == {"total", "enabled", "pending"}


@pytest.mark.parametrize("group_by", ["company", "dept", "month"])
def test_vehicle_summary_provider(api, group_by):
    c = api("a_admin")
    assert (
        c.post("/api/v1/vehicle/", {"plateNo": "粤B70001"}, content_type="application/json").json()[
            "code"
        ]
        == "00000"
    )
    data = c.get(f"{URL}vehicle_summary?group_by={group_by}").json()["data"]
    assert data["provider"] == "ready"
    assert data["columns"][0]["key"] == "label"
    assert data["summary"]["total"] >= 1
    assert sum(r["total"] for r in data["rows"]) == data["summary"]["total"]


def test_vehicle_summary_only_current_company(api):
    api("a_admin").post(
        "/api/v1/vehicle/", {"plateNo": "粤B70002"}, content_type="application/json"
    )
    data = api("b_admin").get(f"{URL}vehicle_summary?group_by=company").json()["data"]
    assert all(r["key"] != "2" for r in data["rows"])  # B 公司看不到 A 公司的车


def test_put_numeric_id_not_captured_by_query_route(api):
    # PUT /api/v1/report/<数字> 必须进 CRUD，而不是汇总查询（汇总查询只接受字母开头的 biz）
    resp = api("a_admin").put(f"{URL}999999999", {"name": "x"}, content_type="application/json")
    assert resp.status_code == 404
