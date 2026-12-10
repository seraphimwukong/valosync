"""Django settings package.

任何入口（manage.py / wsgi / asgi / celery / pytest-django / IDE 调试）只要导入 config.settings.*，
都会先按 DJANGO_ENV（或 DJANGO_SETTINGS_MODULE 的后缀）加载 .env.<env>。
pytest-django 会在 conftest.py 之前初始化 Django，所以环境加载必须放在这里。
重复调用是安全的：已存在的环境变量不会被覆盖。
"""

from config.env import bootstrap_env

bootstrap_env()
