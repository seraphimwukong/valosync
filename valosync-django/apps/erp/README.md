# ERP对接（erp）

首期状态：**骨架**。能建表、能配菜单权限、`GET /api/v1/erp/` 返回当前公司 + 数据范围内的列表。

| 项 | 内容 |
|---|---|
| 示例表 | `erp_sync_log`（`sql/postgresql/03_schema_modules.sql`） |
| 模型 | `apps.erp.models.ErpSyncLog`，继承 `TenantBaseModel` |
| 列表接口 | `GET /api/v1/erp/?pageNum=1&pageSize=10&keywords=&status=` |
| 菜单 | 目录 28 / 菜单 2801 / 按钮 280101~，见 `fixtures/menu_erp.json` |
| 权限 | `erp:sync:list`, `erp:sync:create`, `erp:sync:update`, `erp:sync:delete`, `erp:sync:run`, `erp:config:update` |

## 业务表规划（TODO）

- [ ] erp_sync_log 同步日志（已建）
- [ ] erp_system 外部系统配置（地址、密钥加密存储）
- [ ] erp_mapping 编码映射（公司/物料/科目）
- [ ] 同步任务走 Celery，失败重试 + 死信

## 开发约定

1. 新业务表一律继承 `core.models.TenantBaseModel`，SQL 里带齐租户公共列并 `CALL sp_apply_tenant_conventions('<表名>')`。
2. 视图继承 `core.viewsets.TenantModelViewSet`；需要按“负责人”而不是“创建人”做本人范围时，设置
   `data_scope_fields = {"dept_field": "dept_id", "owner_field": "<字段>"}`。
3. 跨公司查询只能在 report 模块里通过 `cross_company=1` + `report:cross` 做，业务模块内禁止 `all_objects`。
4. 手机号、身份证、车牌、卡号等敏感字段：序列化输出用 `core.audit.masking`，写日志前用 `mask_data`。
5. 将来拆微服务：本模块只依赖 `core.*` 与 `apps.system` 的公开服务函数，不直接 import 其他业务模块的模型。
