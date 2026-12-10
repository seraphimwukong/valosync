#!/bin/bash
# postgres 官方镜像首次初始化（数据卷为空）时执行：
#   1. 00 脚本：建应用角色 + valosync_dev / valosync_stag / valosync_prod 三个库
#   2. 对 VALOSYNC_INIT_ENVS 里的环境执行 01~04 建表与种子数据（dev 额外执行 90 演示数据）
# 业务表用应用角色执行，属主与本机初始化脚本 scripts/db/init_postgres.sh 一致。
set -eo pipefail   # 不加 -u：文件没有执行权限时会被官方入口 source 执行

APP_USER="${APP_DB_USER:-valosync}"
APP_PASSWORD="${APP_DB_PASSWORD:?需要 APP_DB_PASSWORD}"
INIT_ENVS="${VALOSYNC_INIT_ENVS:-dev}"
SQL_DIR=/valosync-sql

echo "[valosync-init] 创建角色 ${APP_USER} 与三个库"
psql -v ON_ERROR_STOP=1 -q -U "$POSTGRES_USER" -d postgres \
    -v app_user="$APP_USER" -v app_password="$APP_PASSWORD" \
    -f "$SQL_DIR/00_create_role_and_databases.sql"

export PGPASSWORD="$APP_PASSWORD"
for env in $INIT_ENVS; do
    db="valosync_${env}"
    files="01_schema_system.sql 02_seed_system.sql 03_schema_modules.sql 04_schema_form.sql"
    [ "$env" = "dev" ] && files="$files 90_seed_dev_demo.sql"
    for f in $files; do
        echo "[valosync-init] ${db} <- ${f}"
        psql -v ON_ERROR_STOP=1 -q -U "$APP_USER" -d "$db" -f "$SQL_DIR/$f"
    done
done
echo "[valosync-init] 完成：${INIT_ENVS}"
