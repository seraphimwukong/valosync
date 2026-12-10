"""集团化验收自检：python manage.py verify_tenant

在 valosync_dev（已执行 90_seed_dev_demo.sql）上，用真实登录 + 真实接口走一遍
docs/architecture/03-data-scope-matrix.md §3 的预期结果。不写业务数据（只会产生登录/安全日志）。
"""

from __future__ import annotations

import json

from django.core.management.base import BaseCommand
from django.test import Client

DEMO_PWD = "Valo@123456"
SUPER = ("valosync", "Geron6688")
C_HQ, C_A, C_B, C_A1 = 1, 2, 3, 4


class Checker:
    def __init__(self, out):
        self.out = out
        self.client = Client(HTTP_HOST="localhost")
        self.tokens: dict[str, str] = {}
        self.passed = 0
        self.failed = 0

    # ---- http ----
    def login(self, username, password=DEMO_PWD):
        resp = self.client.post(
            "/api/v1/auth/login",
            data=json.dumps({"username": username, "password": password}),
            content_type="application/json",
        )
        body = resp.json()
        token = (body.get("data") or {}).get("accessToken")
        self.tokens[username] = token
        return resp.status_code, body

    def call(self, method, username, url, company=None, data=None):
        headers = {"HTTP_AUTHORIZATION": f"Bearer {self.tokens[username]}"}
        if company is not None:
            headers["HTTP_X_COMPANY_ID"] = str(company)
        fn = getattr(self.client, method)
        if data is not None:
            resp = fn(url, data=json.dumps(data), content_type="application/json", **headers)
        else:
            resp = fn(url, **headers)
        try:
            return resp.status_code, resp.json()
        except Exception:
            return resp.status_code, {}

    # ---- assert ----
    def check(self, name, ok, detail=""):
        if ok:
            self.passed += 1
            self.out.write(f"  PASS  {name}")
        else:
            self.failed += 1
            self.out.write(f"  FAIL  {name}  {detail}")


def _ids(rows, key="id"):
    return {int(r[key]) for r in rows if r.get(key) is not None}


def _flatten(tree, children="children"):
    for node in tree or []:
        yield node
        yield from _flatten(node.get(children) or [], children)


class Command(BaseCommand):
    help = "集团化多租户验收自检（需 dev 演示数据）"

    def handle(self, *args, **options):
        c = Checker(self.stdout)
        w = self.stdout.write

        w("== 1. 登录")
        for u in ["grp_admin", "a_admin", "a_manager", "a_user", "b_admin", "b_user", "multi_user"]:
            status, body = c.login(u)
            c.check(f"{u} 登录", status == 200 and body.get("code") == "00000", body)
        status, body = c.login(*SUPER)
        c.check("valosync 登录", status == 200 and body.get("code") == "00000", body)

        w("== 2. 默认上下文 = 主公司")
        for u, cid in [("valosync", C_HQ), ("a_admin", C_A), ("b_admin", C_B), ("multi_user", C_A)]:
            _, body = c.call("get", u, "/api/v1/users/me")
            tenant = (body.get("data") or {}).get("tenant") or {}
            c.check(f"{u} 当前公司={cid}", str(tenant.get("companyId")) == str(cid), tenant)

        w("== 3. 可切换公司白名单")
        expect = {
            "grp_admin": {C_HQ, C_A, C_B, C_A1},
            "a_admin": {C_A, C_A1},
            "b_admin": {C_B},
            "a_user": {C_A},
            "multi_user": {C_A, C_B},
        }
        for u, ids in expect.items():
            _, body = c.call("get", u, "/api/v1/companies/switchable")
            got = _ids(body.get("data") or [], "value")
            c.check(f"{u} 可切换 {sorted(ids)}", got == ids, sorted(got))

        w("== 4. 越权切换被拒（403 + 安全日志）")
        for u, cid in [("a_admin", C_B), ("b_admin", C_A), ("multi_user", C_A1), ("a_user", C_B)]:
            status, body = c.call("get", u, "/api/v1/users/me", company=cid)
            c.check(
                f"{u} → 公司{cid} 被拒",
                status == 403 and body.get("code") == "A0301",
                (status, body),
            )
        status, _ = c.call(
            "post", "multi_user", "/api/v1/companies/switch", data={"companyId": str(C_B)}
        )
        c.check("multi_user 切换到兼职公司 B", status == 200, status)

        w("== 5. 部门隔离（A 看不到 B）")
        _, body = c.call("get", "a_admin", "/api/v1/depts")
        dept_ids = _ids(list(_flatten(body.get("data") or [])))
        c.check(
            "a_admin 部门只含 A", dept_ids and dept_ids <= {101, 102, 103, 104}, sorted(dept_ids)
        )
        _, body = c.call("get", "b_admin", "/api/v1/depts")
        dept_ids = _ids(list(_flatten(body.get("data") or [])))
        c.check("b_admin 部门只含 B", dept_ids and dept_ids <= {201, 202}, sorted(dept_ids))

        w("== 6. 用户隔离 + 数据范围")
        _, body = c.call("get", "b_admin", "/api/v1/users?pageSize=100")
        users = _ids((body.get("data") or {}).get("list") or [])
        c.check(
            "b_admin 看不到 A 的用户", not (users & {21, 22, 23}) and 32 in users, sorted(users)
        )
        c.check("b_admin 能看到兼职到 B 的 multi_user", 41 in users, sorted(users))
        _, body = c.call("get", "a_manager", "/api/v1/users?pageSize=100")
        users = _ids((body.get("data") or {}).get("list") or [])
        c.check(
            "a_manager 只看运输部子树（含 a_user，不含 a_admin/multi_user）",
            {22, 23} <= users and not (users & {21, 41}),
            sorted(users),
        )
        status, _ = c.call("get", "a_user", "/api/v1/users?pageSize=100")
        c.check("a_user 没有用户管理权限 → 403", status == 403, status)

        w("== 7. 超管跨公司（有审计）")
        from apps.system.logs.models import SecurityLog

        before = SecurityLog.objects.filter(user_id=1, event_type="CROSS_COMPANY_ACCESS").count()
        from django.core.cache import cache

        cache.delete(f"tenant:cross_audit:1:{C_B}")
        _, body = c.call("get", "valosync", "/api/v1/users?pageSize=100", company=C_B)
        users = _ids((body.get("data") or {}).get("list") or [])
        c.check("valosync 切到 B 能看到 B 的用户", {31, 32} <= users, sorted(users))
        after = SecurityLog.objects.filter(user_id=1, event_type="CROSS_COMPANY_ACCESS").count()
        c.check("跨公司访问写入安全日志", after == before + 1, (before, after))
        _, body = c.call("get", "grp_admin", "/api/v1/users?pageSize=100", company=C_B)
        users = _ids((body.get("data") or {}).get("list") or [])
        c.check("grp_admin 切到 B 能看到 B 的用户", {31, 32} <= users, sorted(users))

        w("== 8. 菜单：9 个预留模块目录可见，平台专属菜单对非平台用户隐藏")
        _, body = c.call("get", "a_admin", "/api/v1/menus/routes")
        paths = {m.get("path") for m in body.get("data") or []}
        expected = {
            "/hrms",
            "/wms",
            "/vehicle",
            "/fuel",
            "/maintenance",
            "/report",
            "/print",
            "/workflow",
            "/erp",
        }
        c.check("a_admin 能看到 9 个模块目录", expected <= paths, sorted(p for p in paths if p))
        c.check("a_admin 看不到代码生成", "/codegen" not in paths, sorted(p for p in paths if p))
        _, body = c.call("get", "valosync", "/api/v1/menus/routes")
        paths = {m.get("path") for m in body.get("data") or []}
        c.check("valosync 能看到代码生成", "/codegen" in paths, sorted(p for p in paths if p))

        w("== 9. 集团管理仅平台超管")
        status, _ = c.call("get", "grp_admin", "/api/v1/tenant-groups")
        c.check("grp_admin 访问集团管理 → 403", status == 403, status)
        status, body = c.call("get", "valosync", "/api/v1/tenant-groups")
        c.check("valosync 访问集团管理 → 200", status == 200, (status, body.get("msg")))

        w("")
        w(f"结果：{c.passed} 通过，{c.failed} 失败")
        if c.failed:
            raise SystemExit(1)
