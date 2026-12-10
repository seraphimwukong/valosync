# 人力资源（hrms）

首期状态：**骨架**。能建表、能配菜单权限、`GET /api/v1/hrms/` 返回当前公司 + 数据范围内的列表。

| 项 | 内容 |
|---|---|
| 示例表 | `hrms_employee`（`sql/postgresql/03_schema_modules.sql`） |
| 模型 | `apps.hrms.models.Employee`，继承 `TenantBaseModel` |
| 列表接口 | `GET /api/v1/hrms/?pageNum=1&pageSize=10&keywords=&status=` |
| 菜单 | 目录 20 / 菜单 2001 / 按钮 200101~，见 `fixtures/menu_hrms.json` |
| 权限 | `hrms:employee:list`, `hrms:employee:create`, `hrms:employee:update`, `hrms:employee:delete` |

## 业务表规划（TODO）

- [ ] hrms_employee 员工档案（已建）
- [ ] hrms_contract 劳动合同
- [ ] hrms_attendance 考勤记录
- [ ] hrms_leave 请假单（走 workflow）
- [ ] hrms_salary 薪资（敏感，单独授权）
- [ ] hrms_license 驾驶证/资格证（车辆模块引用）

## 开发约定

1. 新业务表一律继承 `core.models.TenantBaseModel`，SQL 里带齐租户公共列并 `CALL sp_apply_tenant_conventions('<表名>')`。
2. 视图继承 `core.viewsets.TenantModelViewSet`；需要按“负责人”而不是“创建人”做本人范围时，设置
   `data_scope_fields = {"dept_field": "dept_id", "owner_field": "<字段>"}`。
3. 跨公司查询只能在 report 模块里通过 `cross_company=1` + `report:cross` 做，业务模块内禁止 `all_objects`。
4. 手机号、身份证、车牌、卡号等敏感字段：序列化输出用 `core.audit.masking`，写日志前用 `mask_data`。
5. 将来拆微服务：本模块只依赖 `core.*` 与 `apps.system` 的公开服务函数，不直接 import 其他业务模块的模型。
