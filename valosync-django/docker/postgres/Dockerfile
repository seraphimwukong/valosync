# ValoSync 开发用 PostgreSQL：把初始化脚本和建表 SQL 打进镜像，
# 不再从宿主机挂载（避免宿主机目录权限 / SELinux 导致容器内 postgres 用户读不到）。
FROM postgres:16-alpine
COPY --chmod=0755 docker/postgres/initdb/ /docker-entrypoint-initdb.d/
COPY --chmod=0755 sql/postgresql/ /valosync-sql/
