"""全局验收：9 个模块路由都已挂载、菜单 fixture 与数据库种子一致、租户隔离对业务表生效。"""

import json
from pathlib import Path

import pytest

pytestmark = pytest.mark.django_db

MODULES = ("hrms", "wms", "vehicle", "fuel", "maintenance", "report", "print", "workflow", "erp")
ROOT = Path(__file__).resolve().parent.parent


@pytest.mark.parametrize("name", MODULES)
def test_module_route_returns_list_not_404(api, name):
    resp = api("valosync").get(f"/api/v1/{name}/")
    assert resp.status_code == 200, (name, resp.status_code, resp.content[:200])
    assert resp.json()["code"] == "00000"


@pytest.mark.parametrize("name", MODULES)
def test_menu_fixture_matches_seed(name):
    from apps.system.menus.models import Menu

    rows = json.loads(
        (ROOT / "apps" / name / "fixtures" / f"menu_{name}.json").read_text(encoding="utf-8")
    )
    for row in rows:
        menu = Menu.objects.filter(id=row["pk"]).first()
        assert menu is not None, f"菜单 {row['pk']} 不在种子数据中"
        assert menu.module == name
        assert (menu.perm or None) == row["fields"]["perm"]


def test_vehicle_isolation_between_companies(api):
    """dev 演示数据：A、B 各一辆车。A 看不到 B，B 看不到 A；超管切到 B 能看到 B。"""
    a = api("a_admin").get("/api/v1/vehicle/").json()["data"]["list"]
    b = api("b_admin").get("/api/v1/vehicle/").json()["data"]["list"]
    assert {r["plateNo"] for r in a} == {"苏A12345"}
    assert {r["plateNo"] for r in b} == {"苏B67890"}
    s = api("valosync", company=3).get("/api/v1/vehicle/").json()["data"]["list"]
    assert {r["plateNo"] for r in s} == {"苏B67890"}


def test_employee_sees_only_own_rows(api):
    # a_user 是普通员工（仅本人），车辆是 a_admin 录入的 → 看不到
    rows = api("a_user").get("/api/v1/vehicle/").json()["data"]["list"]
    assert rows == []


def test_dept_manager_sees_dept_subtree(api):
    # a_manager 管运输部(102)，车辆挂在运输一队(103) → 能看到
    rows = api("a_manager").get("/api/v1/vehicle/").json()["data"]["list"]
    assert {r["plateNo"] for r in rows} == {"苏A12345"}


def test_tenant_fields_cannot_be_forged_by_header(api):
    resp = api("a_admin", company=3).get("/api/v1/vehicle/")
    assert resp.status_code == 403
