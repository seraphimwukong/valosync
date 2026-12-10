"""打印模板冒烟测试：路由存在、租户隔离生效、权限生效。"""

import pytest

pytestmark = pytest.mark.django_db

URL = "/api/v1/print/"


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


def test_render_test_placeholder_escapes_html(api):
    resp = api("a_admin").post(
        "/api/v1/print/render-test",
        data={
            "templateJson": {"html": "<p>单号：{{orderNo}}</p>"},
            "paperSize": "A5",
            "data": {"orderNo": "<script>x</script>"},
        },
        content_type="application/json",
    )
    assert resp.status_code == 200, resp.content
    html = resp.json()["data"]["html"]
    assert "&lt;script&gt;" in html and "<script>" not in html


def test_render_test_requires_perm(api):
    # 普通员工没有 print:template:render
    resp = api("a_user").post(
        "/api/v1/print/render-test", data={"data": {}}, content_type="application/json"
    )
    assert resp.status_code == 403
