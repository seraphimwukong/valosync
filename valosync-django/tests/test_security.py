"""Step4 安全加固回归测试（对应 SECURITY.md 自测表）。"""

import json
import uuid

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client

pytestmark = pytest.mark.django_db

DEMO_PWD = "Valo@123456"


def _anon(ip=None):
    return Client(
        HTTP_HOST="localhost",
        REMOTE_ADDR=ip or f"10.{uuid.uuid4().int % 250}.{uuid.uuid4().int % 250}.9",
    )


def _login(client, username, password):
    return client.post(
        "/api/v1/auth/login",
        data=json.dumps({"username": username, "password": password}),
        content_type="application/json",
    ).json()


@pytest.fixture(autouse=True)
def _relax_login_limit(settings):
    settings.RATE_LIMIT_LOGIN = 1000


# ---------------- 密码策略 ----------------
def test_password_complexity():
    from core.security.password import complexity_errors

    assert complexity_errors("abc123")  # 太短、无特殊字符
    assert complexity_errors("abcdefgh!")  # 无数字
    assert complexity_errors("12345678!")  # 无字母
    assert not complexity_errors("Valo@2026x")


def test_password_history_not_reused():
    from django.core.exceptions import ValidationError

    from apps.system.users.models import User
    from core.security.password import set_user_password

    user = User.objects.get(username="a_user")
    set_user_password(user, "First@2026a", invalidate=False)
    set_user_password(user, "Second@2026b", invalidate=False)
    with pytest.raises(ValidationError):
        set_user_password(user, "First@2026a", invalidate=False)


def test_must_change_blocks_business_api(api):
    c = api("admin")  # 种子数据：admin 首次登录必须改密
    resp = c.get("/api/v1/users?pageSize=1")
    assert resp.status_code == 403 and resp.json()["code"] == "A0214"
    assert c.get("/api/v1/users/me").status_code == 200  # 改密相关接口放行


# ---------------- 登录锁定 ----------------
def test_lockout_after_5_failures():
    c = _anon()
    for _ in range(5):
        body = _login(c, "b_user", "wrong-Pass1!")
        assert body["code"] in ("A0210", "A0211")
    body = _login(c, "b_user", DEMO_PWD)  # 密码正确也被拒
    assert body["code"] == "A0211", body


def test_unknown_user_message_does_not_leak():
    body = _login(_anon(), "no_such_user_xyz", "x")
    assert body["code"] == "A0210"


# ---------------- 令牌 ----------------
def test_refresh_rotation_and_reuse_detection():
    c = _anon()
    data = _login(c, "b_admin", DEMO_PWD)["data"]
    old_refresh = data["refreshToken"]
    r1 = c.post(f"/api/v1/auth/refresh-token?refreshToken={old_refresh}").json()
    assert r1["code"] == "00000" and r1["data"]["refreshToken"] != old_refresh
    # 旧 refresh 再次使用 = 重放：拒绝并吊销该用户全部会话
    r2 = c.post(f"/api/v1/auth/refresh-token?refreshToken={old_refresh}").json()
    assert r2["code"] == "A0231"
    me = c.get("/api/v1/users/me", HTTP_AUTHORIZATION=f"Bearer {r1['data']['accessToken']}")
    assert me.status_code == 401


def test_refresh_accepts_json_body():
    """前端 api-client 用 JSON 请求体传 refreshToken（不放 URL，避免进访问日志）"""
    c = _anon()
    old_refresh = _login(c, "a_user", DEMO_PWD)["data"]["refreshToken"]
    r = c.post(
        "/api/v1/auth/refresh-token",
        data={"refreshToken": old_refresh},
        content_type="application/json",
    ).json()
    assert r["code"] == "00000" and r["data"]["refreshToken"] != old_refresh


def test_logout_revokes_access_token():
    c = _anon()
    access = _login(c, "b_user", DEMO_PWD)["data"]["accessToken"]
    auth = {"HTTP_AUTHORIZATION": f"Bearer {access}"}
    assert c.get("/api/v1/users/me", **auth).status_code == 200
    c.delete("/api/v1/auth/logout", **auth)
    assert c.get("/api/v1/users/me", **auth).status_code == 401


# ---------------- 限流 ----------------
def test_login_rate_limit(settings):
    settings.RATE_LIMIT_LOGIN = 2
    c = _anon()
    codes = [
        c.post("/api/v1/auth/login", data="{}", content_type="application/json").status_code
        for _ in range(3)
    ]
    assert codes[-1] == 429


# ---------------- 幂等 ----------------
def test_idempotency_replay_and_mismatch(api):
    c = api("a_admin")
    key = f"t-{uuid.uuid4().hex}"
    body = {"templateJson": {"html": "{{a}}"}, "data": {"a": "1"}}
    first = c.post(
        "/api/v1/print/render-test",
        data=body,
        content_type="application/json",
        HTTP_IDEMPOTENCY_KEY=key,
    )
    second = c.post(
        "/api/v1/print/render-test",
        data=body,
        content_type="application/json",
        HTTP_IDEMPOTENCY_KEY=key,
    )
    assert first.status_code == 200 and second.status_code == 200
    assert second["Idempotent-Replayed"] == "true" and second.content == first.content
    other = c.post(
        "/api/v1/print/render-test",
        data={"data": {"a": "2"}},
        content_type="application/json",
        HTTP_IDEMPOTENCY_KEY=key,
    )
    assert other.status_code == 422


# ---------------- 二次校验 + diff 审计 ----------------
def test_sensitive_update_requires_reauth_and_logs_diff(api):
    from apps.system.logs.models import Log

    c = api("a_admin")
    payload = {"name": "财务部(改)", "code": "A-FIN", "parentId": "101", "status": 1, "sort": 2}
    resp = c.put("/api/v1/depts/104", data=payload, content_type="application/json")
    assert resp.json()["code"] == "A0313"  # 没有 X-Reauth-Token

    bad = c.post("/api/v1/auth/reauth", data={"password": "wrong"}, content_type="application/json")
    assert bad.status_code == 400
    token = c.post(
        "/api/v1/auth/reauth", data={"password": DEMO_PWD}, content_type="application/json"
    ).json()["data"]["reauthToken"]
    resp = c.put(
        "/api/v1/depts/104",
        data=payload,
        content_type="application/json",
        HTTP_X_REAUTH_TOKEN=token,
    )
    assert resp.json()["code"] == "00000", resp.content
    log = Log.objects.filter(title="修改部门", biz_id="104").order_by("-id").first()
    assert log is not None and log.status == 1
    assert log.data_before[0]["name"] == "财务部" and log.data_after[0]["name"] == "财务部(改)"
    assert log.company_id == 2 and log.operator_id == 21


# ---------------- 上传 ----------------
@pytest.mark.parametrize(
    "name,content",
    [
        ("photo.png", b"MZ\x90\x00 this is an exe"),  # 扩展名伪装
        ("evil.html", b"<script>alert(1)</script>"),  # 黑名单
        ("note.txt", b"<script>alert(1)</script>"),  # 文本里藏脚本
    ],
)
def test_upload_rejected(api, name, content):
    resp = api("a_admin").post("/api/v1/files", data={"file": SimpleUploadedFile(name, content)})
    assert resp.status_code == 400 and resp.json()["code"] == "A0701", resp.content


def test_upload_validator_accepts_real_png():
    from core.security.upload import validate_upload

    assert validate_upload("ok.png", b"\x89PNG\r\n\x1a\n" + b"\x00" * 32) == "png"


# ---------------- 输出安全 ----------------
def test_html_sanitizer():
    from core.security.html import sanitize_html

    out = sanitize_html(
        '<p onclick="x()">hi<script>alert(1)</script><a href="javascript:alert(1)">x</a>'
        "<img src=x onerror=alert(1)></p>"
    )
    assert (
        "script" not in out
        and "onclick" not in out
        and "onerror" not in out
        and "javascript" not in out
    )


def test_masking():
    from core.audit.masking import mask_data

    out = mask_data(
        {
            "password": "p",
            "mobile": "13812345678",
            "idCardNo": "110101199001011234",
            "plateNo": "苏A12345",
            "nested": {"cardNo": "6222020000001234"},
        }
    )
    assert out["password"] == "******"
    assert out["mobile"] == "138****5678"
    assert out["idCardNo"].startswith("1101") and "1990" not in out["idCardNo"]
    assert out["plateNo"] == "苏A***45"
    assert out["nested"]["cardNo"] == "****1234"


def test_security_headers():
    resp = _anon().get("/api/healthz")
    assert resp["X-Content-Type-Options"] == "nosniff"
    assert "default-src 'none'" in resp["Content-Security-Policy"]
    assert resp["X-Frame-Options"] == "DENY"
    assert "version" not in resp.content.decode().lower()


def test_tenant_fields_in_body_are_ignored(api):
    """创建岗位时请求体里塞 company_id 无效：一律取当前公司。"""
    resp = api("a_admin").post(
        "/api/v1/posts",
        data={"code": "T_X", "name": "测试岗", "companyId": "3", "company_id": 3},
        content_type="application/json",
    )
    assert resp.json()["code"] == "00000", resp.content
    from apps.system.post.models import Post

    assert Post.objects.get(code="T_X", is_deleted=0).company_id == 2
