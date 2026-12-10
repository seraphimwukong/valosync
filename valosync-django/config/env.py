"""环境变量加载工具。

这个模块专门用来读取项目根目录下的 .env 文件，把里面的配置项加载到环境变量里。
它提供了一系列工具函数（比如 `env.bool`, `env.str`），方便在 `settings.py`
里安全地获取各种类型的配置，同时还能设置默认值。

"""

from __future__ import annotations

import os

_TRUE_VALUES = {"1", "true", "t", "yes", "y", "on"}
_FALSE_VALUES = {"0", "false", "f", "no", "n", "off"}


def _get_env(key: str) -> str | None:
    value = os.getenv(key)
    if value is None:
        return None
    return value.strip()


def require_env(key: str) -> str:
    value = _get_env(key)
    if not value:
        raise RuntimeError(f"{key} is required")
    return value


def env_str(key: str, default: str | None = None) -> str | None:
    value = _get_env(key)
    if value:
        return value
    return default


def env_int(key: str, default: int | None = None) -> int | None:
    value = _get_env(key)
    if value:
        return int(value)
    return default


def env_float(key: str, default: float | None = None) -> float | None:
    value = _get_env(key)
    if value:
        return float(value)
    return default


def env_bool(key: str, default: bool = False) -> bool:
    value = _get_env(key)
    if value is None or value == "":
        return default
    lowered = value.lower()
    if lowered in _TRUE_VALUES:
        return True
    if lowered in _FALSE_VALUES:
        return False
    raise ValueError(f"Invalid boolean for {key}: {value}")


# ---------------------------------------------------------------------------
# 环境文件加载：DJANGO_ENV=dev|stag|prod → 读取项目根目录 .env.<env>
# 已存在的系统环境变量优先（容器/CI 注入的值不会被文件覆盖）
# ---------------------------------------------------------------------------
VALID_ENVS = ("dev", "stag", "prod")


def bootstrap_env() -> str:
    """在 manage.py / wsgi / asgi / celery 入口最先调用。返回当前环境名。"""
    from pathlib import Path

    try:
        from dotenv import load_dotenv
    except ImportError:  # pragma: no cover
        load_dotenv = None

    base_dir = Path(__file__).resolve().parent.parent
    env = (os.getenv("DJANGO_ENV") or "").strip().lower()
    if not env:
        # 兼容只设置了 DJANGO_SETTINGS_MODULE 的旧用法
        module = os.getenv("DJANGO_SETTINGS_MODULE", "")
        env = module.rsplit(".", 1)[-1] if module.startswith("config.settings.") else "dev"
    if env not in VALID_ENVS:
        raise RuntimeError(f"DJANGO_ENV 只能是 {VALID_ENVS}，当前为 {env!r}")

    env_file = base_dir / f".env.{env}"
    if load_dotenv is not None and env_file.exists():
        load_dotenv(env_file, override=False)
    os.environ["DJANGO_ENV"] = env
    module = os.getenv("DJANGO_SETTINGS_MODULE", "").strip()
    if module and not module.startswith("config.settings"):
        # IDE 或系统环境里残留了别的项目的 DJANGO_SETTINGS_MODULE（如 PyCharm 继承的父环境），本项目只认 config.settings.<env>
        import sys

        sys.stderr.write(
            f"[valosync] 忽略外部 DJANGO_SETTINGS_MODULE={module!r}，改用 config.settings.{env}\n"
        )
        os.environ["DJANGO_SETTINGS_MODULE"] = f"config.settings.{env}"
    else:
        os.environ.setdefault("DJANGO_SETTINGS_MODULE", f"config.settings.{env}")
    return env


def database_config(*, require_credentials: bool = False) -> dict:
    """PostgreSQL 连接配置（项目只支持 PostgreSQL，MySQL 已移除）。

    DB_POOL=true 时启用 psycopg3 连接池（Django 5.1+ 原生支持，此时 CONN_MAX_AGE 必须为 0）；
    否则使用持久连接 CONN_MAX_AGE。
    """
    engine = (env_str("DB_ENGINE", "postgresql") or "postgresql").lower()
    if engine not in ("postgresql", "postgres"):
        raise ValueError("DB_ENGINE 只支持 postgresql")

    def credential(key: str, default: str | None = None) -> str | None:
        return require_env(key) if require_credentials else env_str(key, default)

    config: dict = {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": credential("DB_NAME"),
        "USER": credential("DB_USER"),
        "PASSWORD": credential("DB_PASSWORD", ""),
        "HOST": credential("DB_HOST", "127.0.0.1"),
        "PORT": env_int("DB_PORT", 5432),
        "CONN_HEALTH_CHECKS": True,
        "OPTIONS": {
            "application_name": env_str("DB_APP_NAME", "valosync-django"),
            "connect_timeout": env_int("DB_CONNECT_TIMEOUT", 5),
        },
        "TEST": {"NAME": env_str("DB_TEST_NAME", None)},
    }
    if env_bool("DB_POOL", False):
        config["CONN_MAX_AGE"] = 0
        config["OPTIONS"]["pool"] = {
            "min_size": env_int("DB_POOL_MIN", 2),
            "max_size": env_int("DB_POOL_MAX", 10),
            "timeout": env_int("DB_POOL_TIMEOUT", 10),
        }
    else:
        config["CONN_MAX_AGE"] = env_int("DB_CONN_MAX_AGE", 60)
    return config


def redis_url(db: int | None = None) -> str:
    host = env_str("REDIS_HOST", "127.0.0.1")
    port = env_int("REDIS_PORT", 6379)
    password = env_str("REDIS_PASSWORD", "")
    auth = f":{password}@" if password else ""
    return f"redis://{auth}{host}:{port}/{env_int('REDIS_DB', 0) if db is None else db}"
