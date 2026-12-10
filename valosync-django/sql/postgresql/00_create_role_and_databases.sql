--
-- ValoSync · 00 建角色 + 建库（以 PostgreSQL 超级用户执行，通常是 postgres）
--
-- 用法（推荐直接跑 scripts/db/init_postgres.sh，它会调用本文件）：
--   sudo -u postgres psql -v ON_ERROR_STOP=1 \
--        -v app_user=valosync -v app_password=Geron6688 \
--        -f sql/postgresql/00_create_role_and_databases.sql
--
-- 说明：
--   * 三个环境各一个库：valosync_dev / valosync_stag / valosync_prod，库属主均为 valosync。
--   * 生产环境建议换成独立用户与强密码，这里只负责本机初始化。
--   * 可重复执行：角色存在时只更新密码，库存在时跳过。
--

\if :{?app_user}
\else
  \set app_user valosync
\endif
\if :{?app_password}
\else
  \set app_password Geron6688
\endif

-- 1. 应用角色（无超级权限，只能登录 + 建库内对象）
SELECT format('CREATE ROLE %I LOGIN PASSWORD %L NOSUPERUSER NOCREATEROLE NOCREATEDB', :'app_user', :'app_password')
WHERE NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = :'app_user')
\gexec
SELECT format('ALTER ROLE %I WITH LOGIN PASSWORD %L', :'app_user', :'app_password')
\gexec

-- 2. 三个环境库
SELECT format('CREATE DATABASE %I OWNER %I ENCODING ''UTF8'' TEMPLATE template0', d, :'app_user')
FROM unnest(ARRAY['valosync_dev', 'valosync_stag', 'valosync_prod']) AS d
WHERE NOT EXISTS (SELECT 1 FROM pg_database WHERE datname = d)
\gexec

-- 3. 收紧 public 连接权限，只允许属主连接
SELECT format('REVOKE CONNECT ON DATABASE %I FROM PUBLIC', d)
FROM unnest(ARRAY['valosync_dev', 'valosync_stag', 'valosync_prod']) AS d
\gexec
SELECT format('GRANT CONNECT, TEMPORARY ON DATABASE %I TO %I', d, :'app_user')
FROM unnest(ARRAY['valosync_dev', 'valosync_stag', 'valosync_prod']) AS d
\gexec

-- 4. 库内 public schema 归属给应用用户（PG15+ 默认 public 不再允许普通用户建表）
\connect valosync_dev
SELECT format('ALTER SCHEMA public OWNER TO %I', :'app_user') \gexec
\connect valosync_stag
SELECT format('ALTER SCHEMA public OWNER TO %I', :'app_user') \gexec
\connect valosync_prod
SELECT format('ALTER SCHEMA public OWNER TO %I', :'app_user') \gexec
