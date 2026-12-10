"""所有环境共享的配置（dev / stag / prod 在各自文件中覆盖）。

环境变量来自 .env.<DJANGO_ENV>（见 config/env.py:bootstrap_env），系统环境变量优先。
"""

from datetime import timedelta
from pathlib import Path

from config.env import (
    database_config,
    env_bool,
    env_float,
    env_int,
    env_str,
    redis_url,
    require_env,
)

BASE_DIR = Path(__file__).resolve().parent.parent.parent
DJANGO_ENV = env_str("DJANGO_ENV", "dev")

# 安全：密钥只从环境变量读取
SECRET_KEY = require_env("DJANGO_SECRET_KEY")
DEBUG = env_bool("DEBUG", False)
ALLOWED_HOSTS = [
    h.strip() for h in (env_str("DJANGO_ALLOWED_HOSTS", "") or "").split(",") if h.strip()
]

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "corsheaders",
    "channels",
    "apps.system.apps.SystemConfig",
    "apps.analytics.apps.AnalyticsConfig",
    "apps.auth.apps.AuthConfig",
    "apps.codegen",
    "apps.file",
    "apps.message",
    # ---- 9 个预留业务模块（Step3 骨架） ----
    "apps.hrms.apps.HrmsConfig",
    "apps.wms.apps.WmsConfig",
    "apps.vehicle.apps.VehicleConfig",
    "apps.fuel.apps.FuelConfig",
    "apps.maintenance.apps.MaintenanceConfig",
    "apps.report.apps.ReportConfig",
    "apps.print.apps.PrintConfig",
    "apps.workflow.apps.WorkflowConfig",
    "apps.erp.apps.ErpConfig",
    "rest_framework",
    "django_filters",
    "rest_framework_simplejwt",
    "drf_spectacular",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",  # HSTS / SSL 跳转
    "core.middleware.security_headers.SecurityHeadersMiddleware",  # CSP / nosniff / Referrer-Policy ...
    "corsheaders.middleware.CorsMiddleware",
    "core.middleware.RequestContextMiddleware",
    "core.middleware.RateLimitMiddleware",  # anon / user / login 三档限流
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",  # 只对 Cookie 会话（Django Admin）生效；API 走 Bearer
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    # 租户上下文：必须在认证之后、业务视图之前
    "core.middleware.tenant.TenantMiddleware",
    "core.middleware.idempotency.IdempotencyMiddleware",  # Idempotency-Key 去重
    "core.middleware.audit.OperationAuditMiddleware",  # 写操作兜底审计
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

# 静态文件（Django Admin / Swagger UI）：装了 whitenoise 就由应用自己提供，容器部署不再依赖 Nginx
try:
    import whitenoise  # noqa: F401
except ImportError:  # pragma: no cover - 本机未安装时照常运行（runserver 自带静态文件服务）
    pass
else:
    MIDDLEWARE.insert(1, "whitenoise.middleware.WhiteNoiseMiddleware")

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"

# ---------------------------------------------------------------------------
# 数据库：PostgreSQL（唯一支持的数据库）
# ---------------------------------------------------------------------------
DATABASES = {"default": database_config()}
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
AUTH_USER_MODEL = "system.User"

# ---------------------------------------------------------------------------
# 缓存 / 会话 / 限流 / 幂等 / Celery broker 全部走 Redis
# ---------------------------------------------------------------------------
REDIS_HOST = env_str("REDIS_HOST", "127.0.0.1")
REDIS_PORT = env_int("REDIS_PORT", 6379)
REDIS_DB = env_int("REDIS_DB", 0)
REDIS_PASSWORD = env_str("REDIS_PASSWORD", "")

CACHES = {
    "default": {
        "BACKEND": "django_redis.cache.RedisCache",
        "LOCATION": redis_url(),
        "KEY_PREFIX": f"valosync:{DJANGO_ENV}",
        "OPTIONS": {"CLIENT_CLASS": "django_redis.client.DefaultClient"},
    }
}
SESSION_ENGINE = "django.contrib.sessions.backends.cache"

CHANNEL_LAYERS = {
    "default": {
        "BACKEND": "channels_redis.core.RedisChannelLayer",
        "CONFIG": {"hosts": [redis_url()], "prefix": f"valosync:{DJANGO_ENV}:asgi"},
    },
}

# Celery（预留，Step6 docker-compose 启 worker / beat）
CELERY_BROKER_URL = env_str("CELERY_BROKER_URL", redis_url(env_int("CELERY_REDIS_DB", 1)))
CELERY_RESULT_BACKEND = env_str("CELERY_RESULT_BACKEND", CELERY_BROKER_URL)
CELERY_TIMEZONE = "Asia/Shanghai"

# ---------------------------------------------------------------------------
# 密码：argon2 优先，保留 pbkdf2 以兼容种子数据（登录后自动升级哈希）
# ---------------------------------------------------------------------------
PASSWORD_HASHERS = [
    "django.contrib.auth.hashers.Argon2PasswordHasher",
    "django.contrib.auth.hashers.PBKDF2PasswordHasher",
    "django.contrib.auth.hashers.PBKDF2SHA1PasswordHasher",
]
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {
        "NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
        "OPTIONS": {"min_length": 8},
    },
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
    {"NAME": "core.security.password.ComplexityValidator"},
]

# 国际化
LANGUAGE_CODE = "zh-hans"
TIME_ZONE = "Asia/Shanghai"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"

# ---------------------------------------------------------------------------
# DRF / JWT
# ---------------------------------------------------------------------------
SESSION_TYPE = env_str("SESSION_TYPE", "jwt")
if SESSION_TYPE == "redis-token":
    DEFAULT_AUTH_CLASSES = ("apps.auth.utils.redis_token_authentication.RedisTokenAuthentication",)
else:
    DEFAULT_AUTH_CLASSES = ("apps.auth.utils.jwt_authentication.VersionedJWTAuthentication",)

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": DEFAULT_AUTH_CLASSES,
    "DEFAULT_PERMISSION_CLASSES": ("rest_framework.permissions.IsAuthenticated",),
    "DEFAULT_SCHEMA_CLASS": "core.openapi.ValoAutoSchema",
    "EXCEPTION_HANDLER": "core.exceptions.handler.global_exception_handler",
    "DEFAULT_PAGINATION_CLASS": "core.pagination.StandardResultsPagination",
    "PAGE_SIZE": 10,
    "DEFAULT_FILTER_BACKENDS": ["django_filters.rest_framework.DjangoFilterBackend"],
    "DATE_FORMAT": "%Y-%m-%d",
    "TIME_FORMAT": "%H:%M:%S",
    "DATETIME_FORMAT": "%Y-%m-%d %H:%M:%S",
    "DATE_INPUT_FORMATS": ["%Y-%m-%d", "iso-8601"],
    "TIME_INPUT_FORMATS": ["%H:%M:%S", "iso-8601"],
    "DATETIME_INPUT_FORMATS": ["%Y-%m-%d %H:%M:%S", "iso-8601"],
}

JWT_SECRET_KEY = require_env("JWT_SECRET_KEY")
SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(seconds=env_int("JWT_ACCESS_TOKEN_LIFETIME", 7200)),
    "REFRESH_TOKEN_LIFETIME": timedelta(seconds=env_int("JWT_REFRESH_TOKEN_LIFETIME", 604800)),
    "SIGNING_KEY": JWT_SECRET_KEY,
    "ALGORITHM": "HS256",
}

# ---------------------------------------------------------------------------
# CORS：白名单（逗号分隔），双端前端都只走 Django API
# ---------------------------------------------------------------------------
from corsheaders.defaults import default_headers  # noqa: E402

CORS_ALLOWED_ORIGINS = [
    o.strip() for o in (env_str("CORS_ALLOWED_ORIGINS", "") or "").split(",") if o.strip()
]
CORS_ALLOW_CREDENTIALS = False
CORS_ALLOW_HEADERS = (
    *default_headers,
    "x-company-id",
    "x-group-id",
    "idempotency-key",
    "x-request-id",
    "x-reauth-token",
    # valosync-vue api-client 的请求签名头（后端暂未校验，先放行避免直连时预检失败）
    "x-timestamp",
    "x-nonce",
    "x-sign",
)
CORS_EXPOSE_HEADERS = ("x-request-id", "x-company-id")

# AI 对话（OpenAI 兼容协议，默认关闭）
AI_ENABLED = env_bool("AI_ENABLED", False)
AI_BASE_URL = env_str("AI_BASE_URL", "https://dashscope.aliyuncs.com/compatible-mode/v1")
AI_API_KEY = env_str("AI_API_KEY", "")
AI_MODEL = env_str("AI_MODEL", "qwen-plus")

# ---------------------------------------------------------------------------
# 日志
# ---------------------------------------------------------------------------
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "filters": {"request_context": {"()": "core.middleware.RequestContextFilter"}},
    "formatters": {
        "request": {
            "format": "%(asctime)s %(levelname)s %(request_id)s %(user_id)s %(method)s %(path)s %(status)s %(cost_ms)sms %(name)s %(message)s",
        }
    },
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
            "filters": ["request_context"],
            "formatter": "request",
        },
    },
    "root": {"handlers": ["console"], "level": env_str("LOG_LEVEL", "INFO")},
}

from config.schema import SPECTACULAR_SETTINGS as _SPECTACULAR_SETTINGS  # noqa: E402

SPECTACULAR_SETTINGS = _SPECTACULAR_SETTINGS
APPEND_SLASH = False

# ---------------------------------------------------------------------------
# 文件存储
# ---------------------------------------------------------------------------
OSS_TYPE = env_str("OSS_TYPE", "s3")
S3_ENDPOINT = env_str("S3_ENDPOINT", "http://127.0.0.1:9000")
S3_ACCESS_KEY = env_str("S3_ACCESS_KEY", "")
S3_SECRET_KEY = env_str("S3_SECRET_KEY", "")
S3_BUCKET_NAME = env_str("S3_BUCKET_NAME", "valosync")
S3_SSL = env_bool("S3_SSL", False)
FILE_MAX_SIZE_MB = env_int("FILE_MAX_SIZE_MB", 20)
FILE_ALLOWED_EXTENSIONS = env_str(
    "FILE_ALLOWED_EXTENSIONS", "jpg,jpeg,png,gif,webp,pdf,doc,docx,xls,xlsx,csv,txt,zip"
)

# ---------------------------------------------------------------------------
# 邮件
# ---------------------------------------------------------------------------
EMAIL_BACKEND = env_str("EMAIL_BACKEND", "django.core.mail.backends.console.EmailBackend")
EMAIL_HOST = env_str("EMAIL_HOST", "")
EMAIL_PORT = env_int("EMAIL_PORT", 587)
EMAIL_USE_TLS = env_bool("EMAIL_USE_TLS", True)
EMAIL_USE_SSL = env_bool("EMAIL_USE_SSL", False)
EMAIL_HOST_USER = env_str("EMAIL_HOST_USER", "")
EMAIL_HOST_PASSWORD = env_str("EMAIL_HOST_PASSWORD", "")
DEFAULT_FROM_EMAIL = env_str("DEFAULT_FROM_EMAIL", EMAIL_HOST_USER or "noreply@localhost")

# ---------------------------------------------------------------------------
# 短信
# ---------------------------------------------------------------------------
ALIYUN_SMS_ACCESS_KEY_ID = env_str("ALIYUN_SMS_ACCESS_KEY_ID", "")
ALIYUN_SMS_ACCESS_KEY_SECRET = env_str("ALIYUN_SMS_ACCESS_KEY_SECRET", "")
ALIYUN_SMS_DOMAIN = env_str("ALIYUN_SMS_DOMAIN", "dysmsapi.aliyuncs.com")
ALIYUN_SMS_REGION_ID = env_str("ALIYUN_SMS_REGION_ID", "cn-shanghai")
ALIYUN_SMS_SIGN_NAME = env_str("ALIYUN_SMS_SIGN_NAME", "")
SMS_TEMPLATES = {
    "register": env_str("SMS_REGISTER_TEMPLATE", ""),
    "login": env_str("SMS_LOGIN_TEMPLATE", ""),
    "change_mobile": env_str("SMS_CHANGE_MOBILE_TEMPLATE", ""),
}
ALIYUN_SMS_TEMPLATE_CODE = env_str("ALIYUN_SMS_TEMPLATE_CODE", SMS_TEMPLATES["login"])
MOBILE_CODE_LENGTH = env_int("MOBILE_CODE_LENGTH", 6)
MOBILE_CODE_TIMEOUT = env_int("MOBILE_CODE_TIMEOUT", 300)
# 固定短信验证码只允许开发环境打开（dev.py 覆盖）
MOBILE_CODE_FIXED_ENABLED = False
MOBILE_CODE_FIXED_VALUE = env_str("MOBILE_CODE_FIXED_VALUE", "")

# ---------------------------------------------------------------------------
# 图形验证码
# ---------------------------------------------------------------------------
CAPTCHA_ENABLED = env_bool("CAPTCHA_ENABLED", True)
CAPTCHA_TYPE = env_str("CAPTCHA_TYPE", "circle")
CAPTCHA_WIDTH = env_int("CAPTCHA_WIDTH", 140)
CAPTCHA_HEIGHT = env_int("CAPTCHA_HEIGHT", 44)
CAPTCHA_INTERFERE_COUNT = env_int("CAPTCHA_INTERFERE_COUNT", 1)
CAPTCHA_TEXT_ALPHA = env_float("CAPTCHA_TEXT_ALPHA", 1.0)
CAPTCHA_CODE_TYPE = env_str("CAPTCHA_CODE_TYPE", "math")
CAPTCHA_CODE_LENGTH = env_int("CAPTCHA_CODE_LENGTH", 4)
CAPTCHA_FONT_NAME = env_str("CAPTCHA_FONT_NAME", "SansSerif")
CAPTCHA_FONT_WEIGHT = env_int("CAPTCHA_FONT_WEIGHT", 1)
CAPTCHA_FONT_SIZE = env_int("CAPTCHA_FONT_SIZE", 28)
CAPTCHA_EXPIRE_SECONDS = env_int("CAPTCHA_EXPIRE_SECONDS", 120)

# 微信小程序
WX_MINIAPP_APP_ID = env_str("WX_MINIAPP_APP_ID", "")
WX_MINIAPP_APP_SECRET = env_str("WX_MINIAPP_APP_SECRET", "")

# ---------------------------------------------------------------------------
# 安全加固（Step4，见 SECURITY.md）
# ---------------------------------------------------------------------------
RATE_LIMIT_IP_ENABLED = env_bool("RATE_LIMIT_IP_ENABLED", True)
RATE_LIMIT_WINDOW = env_int("RATE_LIMIT_WINDOW", 60)
RATE_LIMIT_ANON = env_int("RATE_LIMIT_ANON", 60)  # 匿名：60 次/分钟/IP
RATE_LIMIT_USER = env_int("RATE_LIMIT_USER", 300)  # 登录用户：300 次/分钟/用户
RATE_LIMIT_LOGIN = env_int("RATE_LIMIT_LOGIN", 5)  # 登录类接口：5 次/分钟/IP
RATE_LIMIT_FAIL_CLOSED = env_bool("RATE_LIMIT_FAIL_CLOSED", False)
TRUST_X_FORWARDED_FOR = env_bool("TRUST_X_FORWARDED_FOR", False)  # 只有在可信反向代理之后才打开

REAUTH_ENABLED = env_bool("REAUTH_ENABLED", True)  # 敏感操作二次校验
CLAMAV_HOST = env_str("CLAMAV_HOST", "")  # 病毒扫描（clamd），留空=不扫描
CLAMAV_PORT = env_int("CLAMAV_PORT", 3310)
UPLOAD_REJECT_ON_SCAN_ERROR = env_bool("UPLOAD_REJECT_ON_SCAN_ERROR", False)
IP_LOCATION_LOOKUP = env_bool("IP_LOCATION_LOOKUP", False)
API_DOCS_ENABLED = env_bool("API_DOCS_ENABLED", True)

DATA_UPLOAD_MAX_MEMORY_SIZE = 5 * 1024 * 1024
FILE_UPLOAD_MAX_MEMORY_SIZE = 5 * 1024 * 1024
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"
CSRF_COOKIE_SAMESITE = "Lax"
SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = "DENY"

# 必填配置校验（启动即失败）
require_env("DB_NAME")
require_env("DB_USER")
require_env("REDIS_HOST")
