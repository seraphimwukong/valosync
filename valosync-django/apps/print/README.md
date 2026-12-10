# 打印模板（print）

首期状态：**骨架**。能建表、能配菜单权限、`GET /api/v1/print/` 返回当前公司 + 数据范围内的列表。

| 项 | 内容 |
|---|---|
| 示例表 | `print_template`（`sql/postgresql/03_schema_modules.sql`） |
| 模型 | `apps.print.models.PrintTemplate`，继承 `TenantBaseModel` |
| 列表接口 | `GET /api/v1/print/?pageNum=1&pageSize=10&keywords=&status=` |
| 菜单 | 目录 26 / 菜单 2601 / 按钮 260101~，见 `fixtures/menu_print.json` |
| 权限 | `print:template:list`, `print:template:create`, `print:template:update`, `print:template:delete`, `print:template:render` |

## 业务表规划（TODO）

- [ ] print_template 模板（已建）
- [ ] print_log 打印记录（谁在何时打印了哪张单据，审计）
- [ ] 渲染引擎二选一：前端 hiprint / 后端 WeasyPrint 出 PDF

## 开发约定

1. 新业务表一律继承 `core.models.TenantBaseModel`，SQL 里带齐租户公共列并 `CALL sp_apply_tenant_conventions('<表名>')`。
2. 视图继承 `core.viewsets.TenantModelViewSet`；需要按“负责人”而不是“创建人”做本人范围时，设置
   `data_scope_fields = {"dept_field": "dept_id", "owner_field": "<字段>"}`。
3. 跨公司查询只能在 report 模块里通过 `cross_company=1` + `report:cross` 做，业务模块内禁止 `all_objects`。
4. 手机号、身份证、车牌、卡号等敏感字段：序列化输出用 `core.audit.masking`，写日志前用 `mask_data`。
5. 将来拆微服务：本模块只依赖 `core.*` 与 `apps.system` 的公开服务函数，不直接 import 其他业务模块的模型。
