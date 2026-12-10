"""Django WSGI 应用入口（gunicorn config.wsgi:application）。"""

import sys

from config.env import bootstrap_env

if not ((3, 12) <= sys.version_info[:2] < (3, 15)):
    raise RuntimeError(
        f"当前 Python 版本为 {sys.version.split()[0]}，本项目仅支持 Python 3.12-3.14（Django 6.0 要求 ≥3.12）。"
    )

bootstrap_env()

from django.core.wsgi import get_wsgi_application  # noqa: E402

application = get_wsgi_application()
