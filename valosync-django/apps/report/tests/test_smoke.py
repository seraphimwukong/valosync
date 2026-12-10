"""报表系统冒烟测试：路由存在、租户隔离生效、权限生效。"""

import pytest

pytestmark = pytest.mark.django_db

URL = "/api/v1/report/"


def test_requires_login(client):
    resp = client.get(URL)
    assert resp.status_code == 401


def test_list_ok_for_company_admin(api):
    resp = api("a_admin").get(URL)
    assert resp.status_code == 200, resp.content
    body = resp.json()
    assert body["code"] == "00000"
    assert isinstance(body["data"]["list"], list)
    assert all(row["companyId"] == "2" for row in body["data"]["list"])


def test_list_ok_for_employee(api):
    # 普通员工有模块查询权限，但只能看到自己创建的数据
    resp = api("a_user").get(URL)
    assert resp.status_code == 200, resp.content


def test_no_trailing_slash_also_works(api):
    resp = api("b_admin").get(URL.rstrip("/"))
    assert resp.status_code == 200


def test_query_spec_current_company(api):
    resp = api("a_admin").get(
        "/api/v1/report/fuel_consumption?group_by=company&date_from=2026-01-01&date_to=2026-12-31"
    )
    assert resp.status_code == 200, resp.content
    data = resp.json()["data"]
    assert data["scope"] == {"crossCompany": False, "companyIds": ["2"]}
    assert set(data) >= {"biz", "groupBy", "columns", "rows", "summary"}


def test_cross_company_requires_report_cross(api):
    # 分公司管理员默认没有 report:cross
    resp = api("a_admin").get("/api/v1/report/fuel_consumption?cross_company=1")
    assert resp.status_code == 403


def test_cross_company_for_platform_admin(api):
    c = api("valosync")
    # 跨公司汇总是敏感操作：先二次校验
    assert c.get("/api/v1/report/fuel_consumption?cross_company=1").status_code == 403
    token = c.post(
        "/api/v1/auth/reauth", data={"password": "Geron6688"}, content_type="application/json"
    ).json()["data"]["reauthToken"]
    resp = c.get("/api/v1/report/fuel_consumption?cross_company=1", HTTP_X_REAUTH_TOKEN=token)
    assert resp.status_code == 200, resp.content
    ids = resp.json()["data"]["scope"]["companyIds"]
    assert {"1", "2", "3", "4"} <= set(ids)


def test_bad_params(api):
    assert api("a_admin").get("/api/v1/report/x?group_by=year").status_code == 400
    assert api("a_admin").get("/api/v1/report/x?date_from=2026-13-01").status_code == 400
