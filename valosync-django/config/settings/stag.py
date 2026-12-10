"""预发环境（DJANGO_ENV=stag，读取 ..env.stag）。

与生产保持同样的安全基线，只是放宽了 HTTPS 强制（预发常在内网 HTTP 访问，可用 SECURE_SSL_REDIRECT 打开）。
"""

from config.env import env_bool, env_int, require_env

from .base import *  # noqa: F401,F403

DEBUG = False
ALLOWED_HOSTS = [h.strip() for h in require_env("DJANGO_ALLOWED_HOSTS").split(",") if h.strip()]

SECURE_SSL_REDIRECT = env_bool("SECURE_SSL_REDIRECT", False)
SECURE_HSTS_SECONDS = env_int("SECURE_HSTS_SECONDS", 0)
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = "strict-origin-when-cross-origin"
X_FRAME_OPTIONS = "DENY"
SESSION_COOKIE_SECURE = SECURE_SSL_REDIRECT
CSRF_COOKIE_SECURE = SECURE_SSL_REDIRECT

DATABASES = {"default": database_config(require_credentials=True)}  # noqa: F405
CAPTCHA_ENABLED = env_bool("CAPTCHA_ENABLED", True)
