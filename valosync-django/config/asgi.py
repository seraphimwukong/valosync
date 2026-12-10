"""Django ASGI 应用入口（uvicorn / gunicorn -k uvicorn.workers.UvicornWorker config.asgi:application）。

同时承载 HTTP 与实时 WebSocket 连接。
"""

import sys

from config.env import bootstrap_env

if not ((3, 12) <= sys.version_info[:2] < (3, 15)):
    raise RuntimeError(
        f"当前 Python 版本为 {sys.version.split()[0]}，本项目仅支持 Python 3.12-3.14（Django 6.0 要求 ≥3.12）。"
    )

bootstrap_env()

from channels.routing import ProtocolTypeRouter, URLRouter  # noqa: E402
from django.core.asgi import get_asgi_application  # noqa: E402

# 先初始化 Django，之后才能安全导入 Consumer
django_asgi_app = get_asgi_application()

from apps.message.routing import websocket_urlpatterns  # noqa: E402

application = ProtocolTypeRouter(
    {
        "http": django_asgi_app,
        "websocket": URLRouter(websocket_urlpatterns),
    }
)
