# 从 youlai-django（MySQL）迁移到 ValoSync（PostgreSQL）

ValoSync 只支持 PostgreSQL。全新部署直接跑 `scripts/db/init_postgres.sh`，不需要本文档。
本文档只用于**已有 youlai-django MySQL 数据**要搬过来的场景。

## 1. 差异一览

| 项 | youlai (MySQL) | ValoSync (PostgreSQL) |
|---|---|---|
| 时间列 | `datetime` | `timestamptz`（按 Asia/Shanghai 导入） |
| 布尔列 | `sys_user.is_superuser/is_staff/is_active` 为 tinyint | `boolean` |
| 租户列 | 无 | `group_id / company_id`（部门、用户、角色、通知、日志等） |
| 部门编码唯一 | 全局 | 公司内唯一 |
| 角色名称/编码唯一 | 全局 | 集团内唯一 |
| 数据范围 | 1~5 | 1~7（原值不变） |
| 菜单 | 含演示菜单 | 只保留系统管理 + 9 模块 + 代码生成，新增 `module / platform_only` |

## 2. 步骤

1. 在 PG 里先建空库并执行 `01_schema_system.sql`、`03_schema_modules.sql`、`04_schema_form.sql`（**不要**执行 02/90 种子）。
2. 新建一条集团和总部公司，作为老数据的归属：
   ```sql
   INSERT INTO sys_tenant_group (id, code, name) VALUES (1, 'VALOSYNC', 'ValoSync 集团');
   INSERT INTO sys_company (id, group_id, code, name, company_type) VALUES (1, 1, 'HQ', '集团总部', 1);
   ```
3. 用 [pgloader](https://pgloader.io/) 把 MySQL 表导入到 PG 的临时 schema `legacy`：
   ```bash
   pgloader mysql://youlai:***@127.0.0.1/youlai_admin_django \
            postgresql://valosync:***@127.0.0.1/valosync_dev?schema=legacy
   ```
4. 从 `legacy` 插入正式表，补租户列（示例：部门、用户）：
   ```sql
   INSERT INTO sys_dept (id, group_id, company_id, name, code, parent_id, tree_path, sort, status,
                         create_by, create_time, update_by, update_time, is_deleted)
   SELECT id, 1, 1, name, code, parent_id, tree_path, sort, status,
          create_by, create_time AT TIME ZONE 'Asia/Shanghai', update_by, update_time AT TIME ZONE 'Asia/Shanghai', is_deleted
     FROM legacy.sys_dept;

   INSERT INTO sys_user (id, password, last_login, is_superuser, username, first_name, last_name, email, is_staff,
                         is_active, date_joined, nickname, gender, dept_id, avatar, mobile, status,
                         group_id, company_id, create_by, create_time, update_by, update_time, is_deleted)
   SELECT id, password, last_login, is_superuser = 1, username, first_name, last_name, email, is_staff = 1,
          is_active = 1, date_joined, nickname, gender, dept_id, avatar, mobile, status,
          1, 1, create_by, COALESCE(create_time, now()), update_by, update_time, is_deleted
     FROM legacy.sys_user;

   INSERT INTO sys_user_company (user_id, group_id, company_id, dept_id, is_primary)
   SELECT id, 1, 1, dept_id, 1 FROM sys_user;
   ```
   角色、角色菜单、字典、配置、通知同理（角色 `group_id` 置空即成为平台内置角色，或置 1 成为集团角色）。
5. 菜单建议不迁移，直接执行 `02_seed_system.sql` 中的菜单段，再按老角色重新授权。
6. 重置序列（02 末尾的 DO 块可直接复用），然后 `DROP SCHEMA legacy CASCADE;`。
7. `DJANGO_ENV=dev python manage.py migrate && python manage.py verify_tenant`（后者需要演示数据，正式库用 `check --deploy`）。
