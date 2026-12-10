"""生产环境（DJANGO_ENV=prod，读取 .env.prod 或容器注入的环境变量）。"""

from config.env import env_bool, env_int, env_str, require_env

from .base import *  # noqa: F401,F403

DEBUG = False
if env_bool("DEBUG", False):
    raise RuntimeError("生产环境禁止 DEBUG=true")

ALLOWED_HOSTS = [h.strip() for h in require_env("DJANGO_ALLOWED_HOSTS").split(",") if h.strip()]
if "*" in ALLOWED_HOSTS:
    raise RuntimeError("生产环境 DJANGO_ALLOWED_HOSTS 不能为 *")

# 弱密钥直接拒绝启动
for _key in ("DJANGO_SECRET_KEY", "JWT_SECRET_KEY"):
    _val = require_env(_key)
    if (
        len(_val) < 50
        or _val.startswith("django-insecure")
        or "change" in _val.lower()
        or _val in {"123456"}
    ):
        raise RuntimeError(
            f'{_key} 太弱，请用 python -c "import secrets;print(secrets.token_urlsafe(64))" 生成'
        )

SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
SECURE_SSL_REDIRECT = env_bool("SECURE_SSL_REDIRECT", True)
SECURE_HSTS_SECONDS = env_int("SECURE_HSTS_SECONDS", 31536000)
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD = True
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = "strict-origin-when-cross-origin"
X_FRAME_OPTIONS = "DENY"
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
CSRF_TRUSTED_ORIGINS = [
    o.strip() for o in (env_str("CSRF_TRUSTED_ORIGINS", "") or "").split(",") if o.strip()
]

DATABASES = {"default": database_config(require_credentials=True)}  # noqa: F405
CAPTCHA_ENABLED = True
MOBILE_CODE_FIXED_ENABLED = False
API_DOCS_ENABLED = env_bool("API_DOCS_ENABLED", False)  # 生产默认不暴露 Swagger
# 文档关闭时，check --deploy 不再生成 schema（schema 质量在 dev 用 scripts/export_openapi 检查）
SPECTACULAR_SETTINGS = {**SPECTACULAR_SETTINGS, "ENABLE_DJANGO_DEPLOY_CHECK": API_DOCS_ENABLED}  # noqa: F405
REAUTH_ENABLED = True
SESSION_COOKIE_HTTPONLY = True
CSRF_COOKIE_HTTPONLY = True
if MOBILE_CODE_FIXED_ENABLED:
    raise RuntimeError("生产环境禁止固定短信验证码")

if OSS_TYPE == "s3":  # noqa: F405
    require_env("S3_ACCESS_KEY")
    require_env("S3_SECRET_KEY")

# 日志目录：LOG_DIR 可配（容器里建议挂卷），不存在则自动创建；容器只打 stdout 时设 LOG_TO_FILE=false
from pathlib import Path as _Path  # noqa: E402

LOG_DIR = _Path(env_str("LOG_DIR", str(BASE_DIR / "logs")))  # noqa: F405
LOG_TO_FILE = env_bool("LOG_TO_FILE", True)
if LOG_TO_FILE:
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    LOGGING["handlers"]["file"] = {  # noqa: F405
        "class": "logging.handlers.RotatingFileHandler",
        "filename": LOG_DIR / "django.log",
        "maxBytes": 50 * 1024 * 1024,
        "backupCount": 10,
        "filters": ["request_context"],
        "formatter": "request",
        "encoding": "utf-8",
    }
    LOGGING["root"]["handlers"].append("file")  # noqa: F405
