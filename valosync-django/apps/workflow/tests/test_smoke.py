"""工作流冒烟测试：路由存在、租户隔离生效、权限生效。"""

import pytest

pytestmark = pytest.mark.django_db

URL = "/api/v1/workflow/"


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


def test_callback_is_idempotent(api):
    import uuid

    c = api("a_admin")
    key = f"test-wf-{uuid.uuid4().hex}"
    payload = {"instanceId": "1", "taskId": "1", "action": "approve"}
    first = c.post(
        "/api/v1/workflow/callback",
        data=payload,
        content_type="application/json",
        HTTP_IDEMPOTENCY_KEY=key,
    )
    assert first.status_code == 200, first.content
    second = c.post(
        "/api/v1/workflow/callback",
        data=payload,
        content_type="application/json",
        HTTP_IDEMPOTENCY_KEY=key,
    )
    # 全局 IdempotencyMiddleware 直接回放首次响应
    assert second.status_code == 200 and second["Idempotent-Replayed"] == "true"
    assert second.content == first.content


def test_callback_requires_idempotency_key(api):
    resp = api("a_admin").post(
        "/api/v1/workflow/callback",
        data={"instanceId": "1", "taskId": "1", "action": "approve"},
        content_type="application/json",
    )
    assert resp.status_code == 400
