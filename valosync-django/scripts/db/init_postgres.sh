#!/usr/bin/env bash
#
# ValoSync PostgreSQL 初始化脚本（本机安装的 PostgreSQL）
#
# 用法（在项目根目录执行，普通用户即可，脚本内部用 sudo -u postgres 建角色/建库）：
#   bash scripts/db/init_postgres.sh            # 建角色 + 三个库，并初始化 dev 库（含演示数据）
#   bash scripts/db/init_postgres.sh dev        # 只初始化 dev（含 90 演示数据）
#   bash scripts/db/init_postgres.sh stag       # 只初始化 stag（不含演示数据）
#   bash scripts/db/init_postgres.sh prod       # 只初始化 prod（不含演示数据，需输入 YES 确认）
#   bash scripts/db/init_postgres.sh all        # dev + stag + prod
#   RESET=1 bash scripts/db/init_postgres.sh dev   # 先删库重建（prod 禁止 RESET）
#
# 可用环境变量覆盖：
#   PGHOST(默认 127.0.0.1) PGPORT(默认 5432) APP_DB_USER(默认 valosync) APP_DB_PASSWORD(默认 Geron6688)
#   PG_SUPER_CMD(默认 "sudo -u postgres psql")：如果 postgres 超级用户需要密码，可改成
#                "psql -h 127.0.0.1 -U postgres"
#
set -euo pipefail

TARGET="${1:-dev}"
PGHOST="${PGHOST:-127.0.0.1}"
PGPORT="${PGPORT:-5432}"
APP_DB_USER="${APP_DB_USER:-valosync}"
APP_DB_PASSWORD="${APP_DB_PASSWORD:-Geron6688}"
PG_SUPER_CMD="${PG_SUPER_CMD:-sudo -u postgres psql}"
RESET="${RESET:-0}"

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
SQL_DIR="$ROOT_DIR/sql/postgresql"

log()  { printf '\033[32m[valosync-db]\033[0m %s\n' "$*"; }
fail() { printf '\033[31m[valosync-db]\033[0m %s\n' "$*" >&2; exit 1; }

command -v psql >/dev/null || fail "未找到 psql，请先安装 PostgreSQL 客户端"

case "$TARGET" in
  dev|stag|prod) ENVS=("$TARGET") ;;
  all)           ENVS=(dev stag prod) ;;
  *)             fail "未知环境: $TARGET（可选 dev|stag|prod|all）" ;;
esac

# 1. 超级用户：重置（可选）+ 建角色 + 建库
for env in "${ENVS[@]}"; do
  if [[ "$RESET" == "1" ]]; then
    [[ "$env" == "prod" ]] && fail "prod 禁止 RESET"
    log "RESET=1，删除库 valosync_${env}"
    # 先断开连接再删库（stdin 传 SQL，postgres 用户不需要读项目目录）
    $PG_SUPER_CMD -v ON_ERROR_STOP=1 -d postgres <<SQL
SELECT pg_terminate_backend(pid) FROM pg_stat_activity WHERE datname = 'valosync_${env}' AND pid <> pg_backend_pid();
DROP DATABASE IF EXISTS valosync_${env};
SQL
  fi
done

log "创建角色 ${APP_DB_USER} 与 valosync_dev / valosync_stag / valosync_prod"
# 通过 stdin 传入，避免 postgres 系统用户没有项目目录读权限
$PG_SUPER_CMD -v ON_ERROR_STOP=1 -d postgres \
  -v app_user="$APP_DB_USER" -v app_password="$APP_DB_PASSWORD" \
  < "$SQL_DIR/00_create_role_and_databases.sql"

# 2. 应用用户：建表 + 种子
export PGPASSWORD="$APP_DB_PASSWORD"
run_sql() { # $1=db $2=file
  log "  -> $(basename "$2")"
  psql -h "$PGHOST" -p "$PGPORT" -U "$APP_DB_USER" -d "$1" -v ON_ERROR_STOP=1 -q -f "$2"
}

for env in "${ENVS[@]}"; do
  db="valosync_${env}"
  if [[ "$env" == "prod" ]]; then
    read -r -p "即将初始化生产库 ${db}（仅首次部署使用），输入 YES 继续: " ans
    [[ "$ans" == "YES" ]] || fail "已取消"
  fi

  existing=$(psql -h "$PGHOST" -p "$PGPORT" -U "$APP_DB_USER" -d "$db" -tAc \
    "SELECT count(*) FROM information_schema.tables WHERE table_schema='public' AND table_name='sys_user'")
  if [[ "$existing" != "0" ]]; then
    log "库 ${db} 已初始化（存在 sys_user），跳过。需要重建请用 RESET=1"
    continue
  fi

  log "初始化 ${db}"
  run_sql "$db" "$SQL_DIR/01_schema_system.sql"
  run_sql "$db" "$SQL_DIR/02_seed_system.sql"
  run_sql "$db" "$SQL_DIR/03_schema_modules.sql"
  run_sql "$db" "$SQL_DIR/04_schema_form.sql"
  if [[ "$env" == "dev" ]]; then
    run_sql "$db" "$SQL_DIR/90_seed_dev_demo.sql"
  fi

  tables=$(psql -h "$PGHOST" -p "$PGPORT" -U "$APP_DB_USER" -d "$db" -tAc \
    "SELECT count(*) FROM information_schema.tables WHERE table_schema='public'")
  users=$(psql -h "$PGHOST" -p "$PGPORT" -U "$APP_DB_USER" -d "$db" -tAc "SELECT string_agg(username, ',' ORDER BY id) FROM sys_user")
  log "完成 ${db}：${tables} 张表；账号：${users}"
done

log "全部完成。下一步：DJANGO_ENV=dev python manage.py migrate（只建 Django 内置表）"
