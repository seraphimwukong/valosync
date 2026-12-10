#!/bin/sh
# 容器启动：等数据库 → migrate（Django 内置表）→ collectstatic → 启动服务
set -e

python - <<'PY'
import os, sys, time
import psycopg

dsn = dict(
    host=os.getenv("DB_HOST", "postgres"), port=os.getenv("DB_PORT", "5432"),
    dbname=os.getenv("DB_NAME"), user=os.getenv("DB_USER"), password=os.getenv("DB_PASSWORD"),
    connect_timeout=3,
)
for i in range(40):
    try:
        psycopg.connect(**dsn).close()
        print(f"[entrypoint] 数据库就绪 {dsn['host']}:{dsn['port']}/{dsn['dbname']}")
        break
    except Exception as exc:  # noqa: BLE001
        print(f"[entrypoint] 等待数据库（{i + 1}/40）：{exc.__class__.__name__}")
        time.sleep(2)
else:
    sys.exit("[entrypoint] 数据库不可用，退出")
PY

if [ "${RUN_MIGRATE:-1}" = "1" ]; then
    # 业务表由 sql/postgresql 脚本创建；migrate 只建 Django 内置表（auth/contenttypes/admin/sessions）
    python manage.py migrate --noinput
fi

python manage.py collectstatic --noinput --verbosity 0

if [ "$#" -eq 0 ]; then
    set -- uvicorn config.asgi:application \
        --host 0.0.0.0 --port 8000 \
        --workers "${WEB_CONCURRENCY:-2}" \
        --proxy-headers --forwarded-allow-ips "${FORWARDED_ALLOW_IPS:-127.0.0.1}" \
        --no-server-header
fi
exec "$@"
