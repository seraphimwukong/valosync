#!/usr/bin/env bash
# 导出 OpenAPI：scripts/export_openapi.sh [--check] [--yaml] [-o 路径]
set -euo pipefail
cd "$(dirname "$0")/.."
export DJANGO_ENV="${DJANGO_ENV:-dev}"
exec python manage.py export_openapi "$@"
