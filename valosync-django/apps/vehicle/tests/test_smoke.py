"""车辆管理冒烟测试：路由存在、租户隔离生效、权限生效。"""

import pytest

pytestmark = pytest.mark.django_db

URL = "/api/v1/vehicle/"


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


# ---------------- P2：示例 CRUD ----------------
def test_crud_roundtrip_and_tenant_fields_locked(api):
    c = api("a_admin")
    created = c.post(
        URL,
        {"plateNo": "粤b12345", "brandModel": "比亚迪 汉", "companyId": "3", "status": 1},
        content_type="application/json",
    ).json()
    assert created["code"] == "00000", created
    car = created["data"]
    assert car["plateNo"] == "粤B12345"  # 统一大写
    assert car["companyId"] == "2"  # 公司取上下文，请求体里的 3 无效
    cid = car["id"]

    detail = c.get(f"{URL}{cid}/form").json()
    assert detail["data"]["brandModel"] == "比亚迪 汉"

    updated = c.put(
        f"{URL}{cid}", {"remark": "年检到期 2027-03"}, content_type="application/json"
    ).json()
    assert updated["code"] == "00000" and updated["data"]["remark"] == "年检到期 2027-03"

    dup = c.post(URL, {"plateNo": "粤B12345"}, content_type="application/json").json()
    assert dup["code"] != "00000"  # 同公司车牌唯一

    assert c.delete(f"{URL}{cid}").json()["code"] == "00000"
    assert c.get(f"{URL}{cid}/form").status_code == 404


def test_plate_format_validated(api):
    body = api("a_admin").post(URL, {"plateNo": "ABC"}, content_type="application/json").json()
    assert body["code"] != "00000"


def test_employee_cannot_write(api):
    resp = api("a_user").post(URL, {"plateNo": "粤B54321"}, content_type="application/json")
    assert resp.status_code == 403


def test_other_company_cannot_see_or_edit(api):
    car = (
        api("a_admin")
        .post(URL, {"plateNo": "粤B66666"}, content_type="application/json")
        .json()["data"]
    )
    assert api("b_admin").get(f"{URL}{car['id']}/form").status_code == 404
    assert (
        api("b_admin")
        .put(f"{URL}{car['id']}", {"remark": "x"}, content_type="application/json")
        .status_code
        == 404
    )
