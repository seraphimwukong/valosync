# 仓储管理（wms）

首期状态：**骨架**。能建表、能配菜单权限、`GET /api/v1/wms/` 返回当前公司 + 数据范围内的列表。

| 项 | 内容 |
|---|---|
| 示例表 | `wms_warehouse`（`sql/postgresql/03_schema_modules.sql`） |
| 模型 | `apps.wms.models.Warehouse`，继承 `TenantBaseModel` |
| 列表接口 | `GET /api/v1/wms/?pageNum=1&pageSize=10&keywords=&status=` |
| 菜单 | 目录 21 / 菜单 2101 / 按钮 210101~，见 `fixtures/menu_wms.json` |
| 权限 | `wms:warehouse:list`, `wms:warehouse:create`, `wms:warehouse:update`, `wms:warehouse:delete`, `wms:stock:view` |

## 业务表规划（TODO）

- [ ] wms_warehouse 仓库（已建）
- [ ] wms_location 库位
- [ ] wms_material 物料
- [ ] wms_stock 库存（按公司+仓库+物料）
- [ ] wms_inbound / wms_inbound_item 入库单
- [ ] wms_outbound / wms_outbound_item 出库单（打印模板 biz_key=wms.outbound）
- [ ] wms_stocktake 盘点

## 开发约定

1. 新业务表一律继承 `core.models.TenantBaseModel`，SQL 里带齐租户公共列并 `CALL sp_apply_tenant_conventions('<表名>')`。
2. 视图继承 `core.viewsets.TenantModelViewSet`；需要按“负责人”而不是“创建人”做本人范围时，设置
   `data_scope_fields = {"dept_field": "dept_id", "owner_field": "<字段>"}`。
3. 跨公司查询只能在 report 模块里通过 `cross_company=1` + `report:cross` 做，业务模块内禁止 `all_objects`。
4. 手机号、身份证、车牌、卡号等敏感字段：序列化输出用 `core.audit.masking`，写日志前用 `mask_data`。
5. 将来拆微服务：本模块只依赖 `core.*` 与 `apps.system` 的公开服务函数，不直接 import 其他业务模块的模型。
