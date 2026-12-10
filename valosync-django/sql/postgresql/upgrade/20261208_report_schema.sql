-- =====================================================================
-- 2026-12-08  P3b 报表设计器：report_definition 增加 schema 列
--
-- 新建的库不需要执行（03_schema_modules.sql 已包含）；已经初始化过的库执行一次即可，可重复执行。
--   psql -h 127.0.0.1 -U valosync -d valosync_dev  -f sql/postgresql/upgrade/20261208_report_schema.sql
--   psql -h 127.0.0.1 -U valosync -d valosync_stag -f sql/postgresql/upgrade/20261208_report_schema.sql
--   psql -h 127.0.0.1 -U valosync -d valosync_prod -f sql/postgresql/upgrade/20261208_report_schema.sql
-- =====================================================================
ALTER TABLE report_definition ADD COLUMN IF NOT EXISTS schema jsonb;
COMMENT ON TABLE  report_definition IS '报表定义（报表中心 / 报表设计器），汇总查询 GET /api/v1/report/<biz>';
COMMENT ON COLUMN report_definition.schema IS '报表设计器保存的 ReportSchema v1（前端 @packages/lowcode-engine），由报表中心渲染';
