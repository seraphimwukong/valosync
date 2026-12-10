"""接口文档回归：生成无告警、operationId 唯一、关键接口与安全约定在文档里。"""

import json
from collections import Counter

import pytest
from django.core.management import call_command

pytestmark = pytest.mark.django_db


@pytest.fixture(scope="module")
def schema(tmp_path_factory, django_db_blocker):
    out = tmp_path_factory.mktemp("openapi") / "openapi.json"
    with django_db_blocker.unblock():
        # 有任何 drf-spectacular 告警时这里会抛 CommandError，并在输出里列出明细
        call_command(
            "spectacular", file=str(out), format="openapi-json", validate=True, fail_on_warn=True
        )
    return json.loads(out.read_text(encoding="utf-8"))


def test_operation_ids_unique(schema):
    ids = [
        op["operationId"]
        for item in schema["paths"].values()
        for op in item.values()
        if isinstance(op, dict) and "operationId" in op
    ]
    dup = [k for k, n in Counter(ids).items() if n > 1]
    assert not dup, dup


def test_key_endpoints_documented(schema):
    paths = schema["paths"]
    for p in (
        "/api/v1/auth/login",
        "/api/v1/auth/reauth",
        "/api/v1/users/me",
        "/api/v1/companies/switch",
    ):
        assert any(k.replace("/", "") == p.replace("/", "") for k in paths), p
    for module in (
        "hrms",
        "wms",
        "vehicle",
        "fuel",
        "maintenance",
        "report",
        "print",
        "workflow",
        "erp",
    ):
        assert any(k.startswith(f"/api/v1/{module}") for k in paths), module


def test_bearer_scheme_and_bigint_ids(schema):
    schemes = schema["components"]["securitySchemes"]
    assert schemes["jwtAuth"]["scheme"] == "bearer"
    car = schema["components"]["schemas"]["Car"]["properties"]
    assert car["id"]["type"] == "string"  # BigInt 以字符串传输
