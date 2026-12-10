# 工作流（workflow）

首期状态：**骨架**。能建表、能配菜单权限、`GET /api/v1/workflow/` 返回当前公司 + 数据范围内的列表。

| 项 | 内容 |
|---|---|
| 示例表 | `wf_definition`（`sql/postgresql/03_schema_modules.sql`） |
| 模型 | `apps.workflow.models.WorkflowDef`，继承 `TenantBaseModel` |
| 列表接口 | `GET /api/v1/workflow/?pageNum=1&pageSize=10&keywords=&status=` |
| 菜单 | 目录 27 / 菜单 2701 / 按钮 270101~，见 `fixtures/menu_workflow.json` |
| 权限 | `workflow:definition:list`, `workflow:definition:create`, `workflow:definition:update`, `workflow:definition:delete`, `workflow:task:approve` |

## 业务表规划（TODO）

- [ ] wf_definition 流程定义（已建）
- [ ] wf_instance 流程实例（已建）
- [ ] wf_task 审批任务（已建）
- [ ] wf_cc 抄送
- [ ] 引擎：django-viewflow 或自研状态机，见 docs/architecture/01-architecture.md §6.2

## 开发约定

1. 新业务表一律继承 `core.models.TenantBaseModel`，SQL 里带齐租户公共列并 `CALL sp_apply_tenant_conventions('<表名>')`。
2. 视图继承 `core.viewsets.TenantModelViewSet`；需要按“负责人”而不是“创建人”做本人范围时，设置
   `data_scope_fields = {"dept_field": "dept_id", "owner_field": "<字段>"}`。
3. 跨公司查询只能在 report 模块里通过 `cross_company=1` + `report:cross` 做，业务模块内禁止 `all_objects`。
4. 手机号、身份证、车牌、卡号等敏感字段：序列化输出用 `core.audit.masking`，写日志前用 `mask_data`。
5. 将来拆微服务：本模块只依赖 `core.*` 与 `apps.system` 的公开服务函数，不直接 import 其他业务模块的模型。
