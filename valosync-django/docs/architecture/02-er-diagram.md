# ValoSync · ER 图

> 字段只列关键列；完整定义以 `sql/postgresql/01_schema_system.sql`、`03_schema_modules.sql` 为准。
> 所有业务表（预留模块）都带 `group_id, company_id, dept_id, create_by, create_time, update_by, update_time, is_deleted`。

## 1. 组织与租户

```mermaid
erDiagram
    sys_tenant_group ||--o{ sys_company : "拥有"
    sys_company      ||--o{ sys_company : "上级/下级 parent_id"
    sys_company      ||--o{ sys_dept    : "拥有"
    sys_dept         ||--o{ sys_dept    : "上级/下级 parent_id"
    sys_tenant_group ||--o{ sys_post    : "集团通用岗位"
    sys_company      |o--o{ sys_post    : "公司私有岗位"

    sys_tenant_group ||--o{ sys_user          : "主归属集团"
    sys_company      ||--o{ sys_user          : "主公司"
    sys_dept         |o--o{ sys_user          : "主部门"
    sys_user         ||--o{ sys_user_company  : "主属+兼职"
    sys_company      ||--o{ sys_user_company  : ""
    sys_user         ||--o{ sys_user_post     : ""
    sys_post         ||--o{ sys_user_post     : ""

    sys_tenant_group {
        bigint id PK
        varchar code UK
        varchar name
        timestamptz expire_time
        int max_companies
        smallint status
    }
    sys_company {
        bigint id PK
        bigint group_id FK
        bigint parent_id
        varchar tree_path
        smallint level
        varchar code "集团内唯一"
        varchar name
        smallint company_type "1总部 2分公司 3子公司"
    }
    sys_dept {
        bigint id PK
        bigint group_id FK
        bigint company_id FK
        bigint parent_id
        varchar tree_path
        varchar code "公司内唯一"
        bigint leader_user_id
    }
    sys_post {
        bigint id PK
        bigint group_id FK
        bigint company_id FK "NULL=集团通用"
        varchar code
        varchar name
    }
    sys_user {
        bigint id PK
        varchar username UK
        varchar password "argon2/pbkdf2"
        bool is_superuser
        bigint group_id FK
        bigint company_id FK
        bigint dept_id FK
        smallint admin_type "0/1/2/9"
        smallint data_scope "NULL=取角色"
        smallint pwd_must_change
        smallint login_fail_count
        timestamptz lock_until
        int token_version
    }
    sys_user_company {
        bigint user_id FK
        bigint company_id FK
        bigint dept_id FK
        smallint is_primary
    }
    sys_user_post {
        bigint user_id FK
        bigint post_id FK
    }
```

## 2. 权限（RBAC + 数据范围）

```mermaid
erDiagram
    sys_user  ||--o{ sys_user_role : ""
    sys_role  ||--o{ sys_user_role : ""
    sys_role  ||--o{ sys_role_menu : ""
    sys_menu  ||--o{ sys_role_menu : ""
    sys_menu  ||--o{ sys_menu      : "parent_id"
    sys_role  ||--o{ sys_role_dept : "data_scope=5"
    sys_dept  ||--o{ sys_role_dept : ""
    sys_tenant_group |o--o{ sys_role : "NULL=平台内置"
    sys_user  ||--o{ sys_password_history : ""

    sys_role {
        bigint id PK
        bigint group_id FK "NULL=平台内置"
        bigint company_id FK "NULL=集团级"
        varchar code
        smallint data_scope "1-7"
        smallint is_builtin
    }
    sys_user_role {
        bigint user_id FK
        bigint role_id FK
        bigint company_id FK "NULL=所有可访问公司"
    }
    sys_menu {
        bigint id PK
        bigint parent_id
        char type "C/M/E/B"
        varchar module "system/hrms/..."
        varchar perm UK "sys:user:create"
        smallint platform_only
    }
    sys_role_menu {
        bigint role_id PK
        bigint menu_id PK
    }
    sys_role_dept {
        bigint role_id FK
        bigint dept_id FK
    }
    sys_password_history {
        bigint user_id FK
        varchar password
        timestamptz create_time
    }
```

## 3. 基础数据与审计

```mermaid
erDiagram
    sys_tenant_group |o--o{ sys_dict    : "NULL=平台公共"
    sys_dict         ||--o{ sys_dict_item : "dict_code"
    sys_tenant_group |o--o{ sys_config  : "NULL=平台级"
    sys_company      |o--o{ sys_notice  : "NULL=集团公告"
    sys_notice       ||--o{ sys_user_notice : ""
    sys_user         ||--o{ sys_user_notice : ""
    sys_company      |o--o{ sys_file    : ""
    sys_user         |o--o{ sys_log          : "operator_id"
    sys_user         |o--o{ sys_login_log    : "user_id"
    sys_user         |o--o{ sys_security_log : "user_id"

    sys_log {
        bigint id PK
        bigint group_id
        bigint company_id
        smallint module
        smallint action_type
        jsonb data_before "脱敏"
        jsonb data_after "脱敏"
        jsonb request_params "脱敏"
        varchar ip
        varchar trace_id
    }
    sys_login_log {
        bigint id PK
        bigint user_id
        varchar username
        varchar login_type
        smallint event "登录/登出/刷新/切换"
        smallint status
        varchar ip
    }
    sys_security_log {
        bigint id PK
        varchar event_type
        smallint risk_level
        bigint user_id
        bigint company_id
        bigint target_company_id
        jsonb detail
    }
    sys_file {
        bigint id PK
        bigint company_id
        varchar object_key
        varchar mime_type
        bigint size
        char sha256
        smallint scan_status
    }
```

## 4. 预留业务模块

```mermaid
erDiagram
    sys_company ||--o{ hrms_employee     : "company_id"
    sys_company ||--o{ wms_warehouse     : "company_id"
    sys_company ||--o{ vehicle_car       : "company_id"
    sys_company ||--o{ fuel_card         : "company_id"
    sys_company ||--o{ maintenance_order : "company_id"
    sys_company ||--o{ report_definition : "company_id"
    sys_company ||--o{ print_template    : "company_id"
    sys_company ||--o{ wf_definition     : "company_id"
    sys_company ||--o{ erp_sync_log      : "company_id"
    vehicle_car |o--o{ fuel_card         : "car_id（二期）"
    vehicle_car |o--o{ maintenance_order : "car_id（二期）"
    sys_user    |o--o| hrms_employee     : "user_id"
    wf_definition ||--o{ wf_instance : ""
    wf_instance   ||--o{ wf_task     : ""

    vehicle_car {
        bigint id PK
        bigint company_id
        varchar plate_no "集团内唯一"
        smallint approve_status
    }
    print_template {
        bigint id PK
        varchar code
        varchar module
        varchar biz_key
        jsonb template_json
        varchar paper_size
    }
    wf_definition {
        bigint id PK
        varchar code
        int version
        jsonb definition_json
    }
    wf_instance {
        bigint id PK
        bigint definition_id FK
        varchar biz_key
        varchar biz_id
        smallint status
    }
    wf_task {
        bigint id PK
        bigint instance_id FK
        varchar node_key
        bigint assignee_id
        varchar action
    }
```
