"""Idempotency-Key：写请求去重。

客户端对 POST/PUT/PATCH/DELETE 带上 `Idempotency-Key: <uuid>`（同一业务动作重试时保持不变）：
- 首次：加锁处理，成功（<500）后把响应缓存 24 小时；
- 处理中再次到达：409 {code:"A0506"}；
- 处理完成后再次到达：直接返回首次的响应，并带 `Idempotent-Replayed: true`。
同一个 Key 但请求体不同 → 422，防止误用。键按“用户/IP + 方法 + 路径 + Key”隔离。
不带头的请求不受影响。
"""

import hashlib
import json

from django.core.cache import cache
from django.http import HttpResponse, JsonResponse

from core.middleware.rate_limit import _user_id_from_bearer, client_ip

METHODS = {"POST", "PUT", "PATCH", "DELETE"}
LOCK_TTL = 60
RESULT_TTL = 24 * 3600
MAX_BODY_CACHE = 256 * 1024


def _json(status, code, msg):
    return JsonResponse(
        {"code": code, "msg": msg, "data": None},
        status=status,
        json_dumps_params={"ensure_ascii": False},
    )


class IdempotencyMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        key = (request.META.get("HTTP_IDEMPOTENCY_KEY") or "").strip()
        if request.method not in METHODS or not key or not (request.path or "").startswith("/api/"):
            return self.get_response(request)
        if len(key) > 128 or not all(c.isalnum() or c in "-_:." for c in key):
            return _json(400, "A0400", "Idempotency-Key 格式不正确（≤128 位字母数字 - _ : .）")

        owner = _user_id_from_bearer(request) or f"ip:{client_ip(request)}"
        base = f"idem:{owner}:{request.method}:{request.path}:{key}"
        if "multipart/form-data" in (request.META.get("CONTENT_TYPE") or ""):
            # 上传文件不整体读入内存，用长度做指纹
            body_hash = hashlib.sha256(
                f"multipart:{request.META.get('CONTENT_LENGTH', '')}".encode()
            ).hexdigest()
        else:
            body_hash = hashlib.sha256(request.body or b"").hexdigest()

        cached = cache.get(base + ":result")
        if cached is not None:
            if cached.get("hash") != body_hash:
                return _json(422, "A0507", "同一个 Idempotency-Key 不能用于不同的请求内容")
            resp = HttpResponse(
                cached["body"], status=cached["status"], content_type=cached["ctype"]
            )
            resp["Idempotent-Replayed"] = "true"
            return resp

        if not cache.add(base + ":lock", 1, LOCK_TTL):
            return _json(409, "A0506", "请求正在处理中，请勿重复提交")
        try:
            response = self.get_response(request)
            content = getattr(response, "content", None)
            if (
                response.status_code < 500
                and content is not None
                and len(content) <= MAX_BODY_CACHE
                and not getattr(response, "streaming", False)
            ):
                cache.set(
                    base + ":result",
                    {
                        "hash": body_hash,
                        "status": response.status_code,
                        "body": content,
                        "ctype": response.get("Content-Type", "application/json"),
                    },
                    RESULT_TTL,
                )
            return response
        finally:
            cache.delete(base + ":lock")


def _dumps(obj) -> str:  # pragma: no cover - 预留给持久化
    return json.dumps(obj, ensure_ascii=False, default=str)
