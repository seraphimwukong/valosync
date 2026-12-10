"""容器健康检查：请求 /api/healthz（db、redis 都 ok 才返回 200）。

带上 ALLOWED_HOSTS 里的第一个域名和 X-Forwarded-Proto: https，
避免 prod 的主机名校验和 HTTPS 跳转把健康检查判成失败。
"""

import http.client
import os
import sys

hosts = [
    h.strip().lstrip(".")
    for h in os.getenv("DJANGO_ALLOWED_HOSTS", "localhost").split(",")
    if h.strip()
]
host = hosts[0] if hosts else "localhost"
try:
    conn = http.client.HTTPConnection("127.0.0.1", 8000, timeout=4)
    conn.request("GET", "/api/healthz", headers={"Host": host, "X-Forwarded-Proto": "https"})
    status = conn.getresponse().status
except Exception as exc:  # noqa: BLE001
    print(f"healthz 请求失败：{exc}")
    sys.exit(1)
sys.exit(0 if status == 200 else 1)
