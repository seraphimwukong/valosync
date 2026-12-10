"""维修管理冒烟测试：路由存在、租户隔离生效、权限生效。"""

import pytest

pytestmark = pytest.mark.django_db

URL = "/api/v1/maintenance/"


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
