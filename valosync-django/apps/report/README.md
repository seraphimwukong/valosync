# 报表系统（report）

状态：**报表定义 CRUD + 报表设计器 schema + 数据源注册表**（P3b）。

| 接口 | 说明 |
|---|---|
| `GET /api/v1/report/?pageNum=&pageSize=&keywords=&status=` | 报表定义列表（不含 schema） |
| `GET /api/v1/report/{id}/form` | 详情（含 schema） |
| `POST /api/v1/report/`、`PUT /api/v1/report/{id}`、`DELETE /api/v1/report/{id[,id]}` | 新增 / 修改（保存设计）/ 软删除 |
| `GET /api/v1/report/providers` | 可用数据源清单（biz / 名称 / 模块 / 指标），报表设计器绑定数据用 |
| `GET /api/v1/report/<biz>?group_by=company\|dept\|month&date_from=&date_to=[&cross_company=1]` | 汇总查询（规范见 `views_ext.py`） |

- `schema` 是前端 `@packages/lowcode-engine` 的 ReportSchema v1：`{version: 1, title?, widgets: [{id, type: text\|table\|chart, span, height, props, dataSource?}]}`，后端只校验结构和上限（`schema.py`）。
- 报表编码 `biz` 集团内唯一、字母开头（数字留给 `/{id}`，`providers` 为保留字）。
- 数据源：业务模块在 `AppConfig.ready()` 里用 `core.report_registry.register_report_provider` 注册，报表模块不 import 业务模块。已注册：`vehicle_summary`（车辆统计，`apps/vehicle/report_providers.py`）。
- 已有库需执行一次 `sql/postgresql/upgrade/20261208_report_schema.sql`（加 `schema` 列）。

| 项 | 内容 |
|---|---|
| 示例表 | `report_definition`（`sql/postgresql/03_schema_modules.sql`） |
| 模型 | `apps.report.models.ReportDefinition`，继承 `TenantBaseModel` |
| 列表接口 | `GET /api/v1/report/?pageNum=1&pageSize=10&keywords=&status=` |
| 菜单 | 目录 25 / 菜单 2501 / 按钮 250101~，见 `fixtures/menu_report.json` |
| 权限 | `report:center:list`, `report:center:create`, `report:center:update`, `report:center:delete`, `report:center:export`, `report:cross` |

## 业务表规划（TODO）

- [x] report_definition 报表定义（含 schema）
- [ ] report_snapshot 月度快照（Celery Beat 生成）
- [x] 数据源注册表 core.report_registry（已接 vehicle_summary）
- [ ] 其余模块（fuel / maintenance / hrms ...）注册各自数据源

## 开发约定

1. 新业务表一律继承 `core.models.TenantBaseModel`，SQL 里带齐租户公共列并 `CALL sp_apply_tenant_conventions('<表名>')`。
2. 视图继承 `core.viewsets.TenantModelViewSet`；需要按“负责人”而不是“创建人”做本人范围时，设置
   `data_scope_fields = {"dept_field": "dept_id", "owner_field": "<字段>"}`。
3. 跨公司查询只能在 report 模块里通过 `cross_company=1` + `report:cross` 做，业务模块内禁止 `all_objects`。
4. 手机号、身份证、车牌、卡号等敏感字段：序列化输出用 `core.audit.masking`，写日志前用 `mask_data`。
5. 将来拆微服务：本模块只依赖 `core.*` 与 `apps.system` 的公开服务函数，不直接 import 其他业务模块的模型。
