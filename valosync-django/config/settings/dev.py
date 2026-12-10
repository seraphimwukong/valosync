"""开发环境（DJANGO_ENV=dev，读取 .env.dev）。"""

from config.env import env_bool, env_str

from .base import *  # noqa: F401,F403

DEBUG = True
ALLOWED_HOSTS = ALLOWED_HOSTS or ["localhost", "127.0.0.1", "[::1]"]  # noqa: F405

# 开发环境可关闭图形验证码、允许固定短信验证码
CAPTCHA_ENABLED = env_bool("CAPTCHA_ENABLED", False)
MOBILE_CODE_FIXED_ENABLED = env_bool("MOBILE_CODE_FIXED_ENABLED", True)
MOBILE_CODE_FIXED_VALUE = env_str("MOBILE_CODE_FIXED_VALUE", "123456")

# 开发环境登录限流放宽（manage.py verify_tenant 一次会登录 9 个账号）
from config.env import env_int  # noqa: E402

RATE_LIMIT_LOGIN = env_int("RATE_LIMIT_LOGIN", 60)

# 本地前端默认端口（valosync-vue：web 3100 / mobile H5 3110；dev 下前端默认走 Vite 代理，不跨域）
CORS_ALLOWED_ORIGINS = CORS_ALLOWED_ORIGINS or [  # noqa: F405
    "http://localhost:3100",
    "http://127.0.0.1:3100",
    "http://localhost:3110",
    "http://127.0.0.1:3110",
    "http://localhost:3000",
    "http://127.0.0.1:3000",
    "http://localhost:5173",
    "http://127.0.0.1:5173",
]
