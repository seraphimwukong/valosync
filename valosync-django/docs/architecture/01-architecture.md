# ValoSync 集团化平台 · 架构设计（Step1）

> 基于 youlai-django（Django 6.0 + DRF + SimpleJWT）二次开发，把单公司架构改造为 **集团 → 公司 → 部门 → 用户** 多租户平台。
> 首期完整交付「系统设置」，其余 9 个业务模块只留标准空位。本次不涉及前端（`valosync-monorepo` 以后再做）。

---

## 1. 关键决策

| # | 决策 | 结论 | 理由 |
|---|------|------|------|
| D1 | 隔离方式 | PostgreSQL **单库 + 行级隔离**（`group_id` / `company_id`） | 报表需要跨公司汇总；分库会让汇总和运维成本翻倍 |
| D2 | 租户上下文来源 | **JWT 声明 + 请求头 `X-Company-ID` / `X-Group-ID`**（不用子域名） | 前端 PC/移动端共用一个 API 域名；切换公司不用重新登录；子域名需要泛域名证书和 DNS，部署复杂 |
| D3 | 字段命名 | **沿用 youlai 原命名** `create_by / create_time / update_by / update_time / is_deleted` | 需求文档写的是 `created_by / created_at`，但同一份文档又要求“不做破坏性重命名”。改名会牵动全部序列化器、代码生成模板和前端字段，所以保留原名，`TenantBaseModel` 只新增租户列 |
| D4 | 表结构来源 | **SQL 脚本为准**（和 youlai 一样），Django 只 `migrate` 内置表 | youlai 原项目没有 migrations 目录，模型对应既有表；保持一致可减少迁移冲突 |
| D5 | 时间类型 | 全部 `timestamptz` | settings 里 `USE_TZ=True`，原脚本 `timestamp` 无时区会有 8 小时偏移隐患 |
| D6 | 布尔类型 | `sys_user.is_superuser / is_staff / is_active` 改为 `boolean` | 原脚本是 MySQL 遗留的 `smallint`，PG 上 `filter(is_superuser=True)` 会类型报错 |
| D7 | 数据范围枚举 | **保留原 1~5，追加 6、7** | 原角色数据 `data_scope` 不用迁移，前端字典直接扩展 |
| D8 | 菜单 | **平台全局**，不分租户；`platform_only=1` 的菜单只有平台超管可见 | 菜单是代码结构的映射，集团无权新增路由；集团只能通过角色授权裁剪 |
| D9 | 权限标识 | 系统模块沿用 `sys:<资源>:<动作>`，业务模块 `<模块>:<资源>:<动作>` | 与 youlai 前端 `v-hasPerm` 现有标识兼容 |
| D10 | 账号 | `valosync / Geron6688` 为平台超管（is_superuser）；保留 `admin / 123456`，首次登录强制改密 | 按你的确认 |
| D11 | 数据库 | 本机 PG，三库 `valosync_dev / valosync_stag / valosync_prod`，用户 `valosync`；Redis 本机无密码 | 按你的确认 |

---

## 2. 总体分层

```
               ┌──────────────── 前端（以后做）────────────────┐
               │  web-pc / web-mobile → http(s)://host/api/v1   │
               └───────────────────────┬────────────────────────┘
                                       │  Authorization: Bearer <JWT>
                                       │  X-Company-ID / X-Group-ID / Idempotency-Key
┌──────────────────────────────────────▼──────────────────────────────────────┐
│ Django 中间件链                                                             │
│  SecurityHeaders → CORS → RequestContext(trace_id/ip) → RateLimit           │
│  → TenantMiddleware（解析 JWT + 头，校验可切换公司，写入 request.tenant）    │
│  → Idempotency（POST 去重） → OperationLog（写操作审计）                     │
├─────────────────────────────────────────────────────────────────────────────┤
│ DRF 层                                                                      │
│  Authentication: JWT（token_version 校验 + Redis 黑名单）                   │
│  Permission:  HasPerm（按钮 perm） ∧ DataScopePermission（对象级）          │
│  ViewSet:     TenantModelViewSet → get_queryset() = filter_by_scope(qs, u)   │
│  Response:    {code:"00000", msg:"成功", data:{...}}（沿用 youlai）          │
├─────────────────────────────────────────────────────────────────────────────┤
│ apps/                                                                       │
│  system（租户/组织/用户/角色/菜单/字典/通知/日志/文件/数据权限） auth codegen│
│  hrms wms vehicle fuel maintenance report print workflow erp（预留空位）    │
├─────────────────────────────────────────────────────────────────────────────┤
│ PostgreSQL（单库行级隔离）   Redis（缓存/会话/黑名单/限流/幂等/Celery）      │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## 3. 多租户设计

### 3.1 层级

`TenantGroup(集团) 1─N Company(公司，树形) 1─N Dept(部门，树形) 1─N User`，另有 `Post M─N User`、`Role M─N User/Menu`、`User M─N Company`（兼职）。

- 公司是树：集团总部下可挂分公司，分公司下可再挂子公司（`parent_id / tree_path / level`）。
- 部门挂在公司下，公司内树形；部门编号**公司内唯一**（原项目全局唯一，会导致不同公司不能用同一编号）。
- 用户有一个**主公司**（`sys_user.company_id`），兼职公司记在 `sys_user_company`；兼职公司可单独授角色（`sys_user_role.company_id`）。

### 3.2 四级管理员

| admin_type | 名称 | 典型角色 | 能做什么 |
|---|---|---|---|
| 9 | 平台超管 | ROOT / ADMIN | 管集团、管菜单、代码生成；可切到任意集团/公司，非本公司访问记安全日志 |
| 2 | 集团管理员 | GROUP_ADMIN（scope 6） | 管本集团全部公司、组织、角色；可切到集团内任意公司 |
| 1 | 分公司管理员 | COMPANY_ADMIN（scope 7） | 管本公司及下级公司；可切到自己公司和下级公司 |
| 0 | 普通用户 | DEPT_MANAGER / EMPLOYEE / 自定义 | 按角色数据范围 |

`admin_type` 决定**管理能力边界**（能否建公司、能否管跨公司的角色），`data_scope` 决定**看到哪些行**。两者独立，避免“有了管理员标识就看到全部数据”。

### 3.3 请求上下文解析（TenantMiddleware，Step2 实现）

```
1. 验签 JWT → uid, gid, cid, tv(token_version)
2. tv ≠ sys_user.token_version → 401（改密/禁用/注销后旧令牌立即失效）
3. 目标公司 = X-Company-ID 头 ?? JWT.cid ?? sys_user.company_id
4. 目标集团 = X-Group-ID 头（仅平台超管允许）?? 目标公司所属集团
5. 校验 目标公司 ∈ switchable_companies(user)
      否 → 403 + sys_security_log(TENANT_SWITCH_DENIED)
6. 平台超管访问非本人主公司 → sys_security_log(CROSS_COMPANY_ACCESS, 风险低) 审计
7. request.tenant = TenantContext(group_id, company_id, dept_id_in_company, roles_in_company, scopes)
8. 线程/协程本地变量 set_current_tenant()，ORM 默认管理器与审计字段自动填充使用
```

`switchable_companies(user)`：

| 条件 | 可切换公司 |
|---|---|
| is_superuser 或 admin_type=9 | 全平台任意公司 |
| 任一角色 scope ∈ {1, 6}（非平台用户的 1 按 6 处理） | 本集团全部公司 |
| 任一角色 scope = 7 | 主公司 + 下级公司（`tree_path` 前缀） |
| 始终包含 | `sys_user_company` 中 status=1 的主属 + 兼职公司 |

### 3.4 行级过滤口径

**两层过滤，先租户后数据范围：**

1. **租户层（强制）**：`company_id = 当前公司`。普通接口一律只看当前公司；要看别的公司就切换公司（受 3.3 白名单约束）。
2. **数据范围层**：当前公司内，按用户在该公司生效的角色取并集：

| data_scope | 当前公司内过滤 |
|---|---|
| 1 全部 / 6 本集团 / 7 本公司及下级 | 不再过滤（公司内全部）。6、7 的“范围”体现在**可切换公司**和**跨公司报表**上 |
| 2 本部门及下级 | `dept_id IN (用户在该公司的部门 + 其 tree_path 子孙)` |
| 3 本部门 | `dept_id = 用户在该公司的部门` |
| 4 仅本人 | `create_by = 用户ID` |
| 5 自定义部门 | `dept_id IN sys_role_dept` |

- `sys_user.data_scope` 非空时覆盖角色并集（给个别人开小灶，不必新建角色）。
- 多角色并集：任一角色为 1/6/7 → 公司内全部；否则 OR 拼接（与 youlai 原 `DataPermissionHandler` 一致）。
- **跨公司**只有两条路：① 报表 `?cross_company=1` + `report:cross` 权限，汇总范围 = 可切换公司；② 平台超管切换公司。两条都写 `sys_security_log`。
- 写操作：`group_id / company_id / dept_id / create_by` 由 `TenantBaseModel.save()` 从上下文自动填充，**请求体传入的租户字段一律忽略**，防止伪造。
- 对象级（detail/update/delete）：先按上述 queryset 取对象，取不到返回 404（不暴露存在性）；能取到但无写权限返回 403 + `DATA_SCOPE_DENIED` 安全日志。

`scripts/db/verify_dev.sql` 用纯 SQL 实现了同一口径，Step2 的单测会以它的结果为基准。

### 3.5 TenantBaseModel（Step2 实现）

```python
class TenantBaseModel(models.Model):
    group_id = models.BigIntegerField(db_index=True)
    company_id = models.BigIntegerField(db_index=True)
    dept_id = models.BigIntegerField(null=True, blank=True)
    create_by = models.BigIntegerField(null=True, blank=True)
    create_time = models.DateTimeField(auto_now_add=True)
    update_by = models.BigIntegerField(null=True, blank=True)
    update_time = models.DateTimeField(auto_now=True, null=True)
    is_deleted = models.SmallIntegerField(default=0)

    objects = TenantManager()  # 默认按当前租户 + 未删除过滤
    all_objects = models.Manager()  # 显式绕过（报表/后台任务），调用处必须审计

    class Meta:
        abstract = True
```

用 `BigIntegerField` 而不是 `ForeignKey`：业务表数量大，每次 join 公司/集团没必要；外键约束已在 SQL 层建立。

---

## 4. 目录树（目标形态，★ 为新增/改造）

```
valosync-django/
├── apps/
│   ├── auth/                      # 登录认证（沿用）★ 登录锁定、密码过期、token_version、切换公司接口
│   ├── system/
│   │   ├── tenant/                ★ 集团管理 sys_tenant_group
│   │   ├── company/               ★ 公司管理 sys_company + 切换公司
│   │   ├── dept/                  # 部门（★ 加 group/company）
│   │   ├── post/                  ★ 岗位
│   │   ├── users/                 # 用户（★ 多公司、兼职、解锁）
│   │   ├── roles/                 # 角色（★ 集团/公司私有角色）
│   │   ├── menus/                 # 菜单（★ module / platform_only）
│   │   ├── data_scope/            ★ 数据权限规则查看/配置
│   │   ├── dicts/ configs/ notices/ form/
│   │   ├── logs/                  # 操作日志（★ diff、租户列）+ 登录日志 + 安全日志
│   │   └── models.py
│   ├── file/                      # 文件（★ sys_file 元数据、扩展名/MIME/大小/扫描钩子）
│   ├── codegen/                   # 代码生成（★ 模板改为继承 TenantBaseModel）
│   ├── message/ analytics/ utils/ # 沿用
│   ├── hrms/ wms/ vehicle/ fuel/ maintenance/ report/ print/ workflow/ erp/   ★ 预留模块（Step3）
│   │   └── <每个模块> __init__.py apps.py models.py admin.py serializers.py views.py urls.py
│   │                  permissions.py filters.py tests/test_smoke.py fixtures/menu_<name>.json README.md
├── core/
│   ├── models/tenant.py           ★ TenantBaseModel / TenantManager / SoftDeleteQuerySet
│   ├── tenant/context.py          ★ TenantContext + contextvars
│   ├── middleware/
│   │   ├── tenant.py              ★ TenantMiddleware
│   │   ├── idempotency.py         ★ Idempotency-Key
│   │   ├── security_headers.py    ★ HSTS / CSP / X-Frame-Options
│   │   ├── rate_limit.py          # 沿用并扩展（anon/user/login）
│   │   └── request_context.py     # 沿用
│   ├── permissions/
│   │   ├── data_scope.py          # 改造：filter_by_scope(qs, user, tenant)，兼容旧 apply_data_permission
│   │   ├── perms.py               # 沿用 HasPerm
│   │   └── tenant_perms.py        ★ PlatformAdminOnly / CrossCompanyReport 等
│   ├── audit/                     ★ 操作日志 diff、安全日志、脱敏器
│   ├── viewsets.py                # 改造：TenantModelViewSet
│   └── response.py pagination.py exceptions/   # 沿用 {code,msg,data}
├── config/
│   ├── settings/{base,dev,stag,prod}.py  ★ 新增 stag
│   ├── env.py                     # 改造：按 DJANGO_ENV 加载 .env.dev/.env.stag/.env.prod
│   ├── celery.py                  ★ Celery + Beat（预留）
│   └── urls.py                    ★ 挂载 9 个模块 /api/v1/<name>/ 与 /api/healthz
├── sql/postgresql/
│   ├── 00_create_role_and_databases.sql   ★ 本次交付
│   ├── 01_schema_system.sql               ★ 本次交付
│   ├── 02_seed_system.sql                 ★ 本次交付
│   ├── 03_schema_modules.sql              ★ 本次交付
│   └── 90_seed_dev_demo.sql               ★ 本次交付（只在 dev）
├── scripts/
│   ├── db/init_postgres.sh  db/verify_dev.sql   ★ 本次交付
│   ├── export_openapi.sh                        ★ Step5（导出 openapi.json）
│   └── migrate_mysql_to_pg.md                   ★ Step2
├── docs/architecture/01~03                      ★ 本次交付
├── tests/                         ★ 租户隔离、数据范围、安全加固用例
├── .env.dev .env.stag .env.prod .env.example     ★ Step2 / Step6
├── requirements.txt               # ★ 去掉 PyMySQL，加 psycopg[binary,pool] / celery / django-cors-headers
├── Dockerfile.backend docker-compose.yml        ★ Step6
├── SECURITY.md                    ★ Step4
└── manage.py pyproject.toml README.md
```

前端目录 `/data/Projects/VolaSync/valosync-monorepo` 本次不建；Step5 的 openapi 导出脚本仍保留，前端开工时直接用。

---

## 5. 表清单

| 分类 | 表 | 说明 |
|---|---|---|
| 组织 | `sys_tenant_group` ★ `sys_company` ★ `sys_dept` `sys_post` ★ | 集团/公司/部门/岗位 |
| 用户 | `sys_user` `sys_user_company` ★ `sys_user_post` ★ `sys_user_role` `sys_password_history` ★ `sys_user_identity` `sys_user_groups` `sys_user_user_permissions` | |
| 权限 | `sys_role` `sys_role_menu` `sys_role_dept` `sys_menu` | |
| 基础 | `sys_dict` `sys_dict_item` `sys_config` `sys_notice` `sys_user_notice` `sys_file` ★ | |
| 审计 | `sys_log`（操作日志）`sys_login_log` ★ `sys_security_log` ★ `sys_idempotent_record` ★ | |
| 代码生成 | `gen_table` `gen_table_column` | |
| 预留模块 | `hrms_employee` `wms_warehouse` `vehicle_car` `fuel_card` `maintenance_order` `report_definition` `print_template` `wf_definition` `wf_instance` `wf_task` `erp_sync_log` | 均含租户公共列 |

合计 39 张业务表（不含 Django 内置表）。动态表单扩展（youlai `extensions/dynamic-form.sql`）在 Step2 随 form 模块一起加租户列后迁入。

---

## 6. 预留扩展点（只定接口，不实现业务）

### 6.1 print
- 表 `print_template(code, name, module, biz_key, template_json, paper_size)`
- `POST /api/v1/print/render-test` `{template_id | template_json, data}` → `{code:"00000", data:{html, paper_size}}`（占位返回原样 JSON）

### 6.2 workflow
- 表 `wf_definition / wf_instance / wf_task`
- `POST /api/v1/workflow/callback` 审批回调占位（签名校验 + 幂等键），业务模块通过 `biz_key + biz_id` 关联
- 引擎二选一，二期定：**django-viewflow**（成熟、BPMN 风格、带管理界面，但与 DRF/前后端分离结合要自己包一层）或 **自研轻量状态机**（基于上面三张表，节点/条件存 `definition_json`，可控、与多租户天然契合）。建议审批流以线性+会签为主时选自研。

### 6.3 report
```
GET /api/v1/report/<biz>?group_by=company|dept|month&date_from=2026-01-01&date_to=2026-12-31[&cross_company=1]

200 {
  "code": "00000", "msg": "成功",
  "data": {
    "biz": "fuel_consumption",
    "group_by": "company",
    "scope": {"cross_company": true, "company_ids": [2, 3, 4]},
    "columns": [{"key": "company_name", "title": "公司"}, {"key": "amount", "title": "金额", "type": "number"}],
    "rows": [{"company_id": 2, "company_name": "分公司A", "amount": 1234.5}],
    "summary": {"amount": 1234.5}
  }
}
```
- 不带 `cross_company` → 只统计当前公司；带 `cross_company=1` → 需 `report:cross` 且 `report_definition.allow_cross=1`，范围 = 可切换公司，写安全日志 `CROSS_COMPANY_ACCESS`。

---

## 7. 与 youlai-django 的兼容清单

| 项 | 处理 |
|---|---|
| 统一返回 `{code:"00000", msg, data}` | 不变 |
| 路由前缀 `/api/v1/users` 等、Swagger `/api/docs/swagger/` | 不变；新增 `/api/v1/companies` `/api/v1/tenant-groups` `/api/v1/posts` `/api/v1/<9模块>/` |
| `SESSION_TYPE=jwt/redis-token` | 保留两种；JWT 声明新增 `gid/cid/tv` |
| `.env` 键名 `DB_* / REDIS_* / JWT_SECRET_KEY / SESSION_TYPE` | 不变；拆成 `.env.dev/.env.stag/.env.prod`，`DB_ENGINE` 固定 `postgresql` |
| 原数据范围 1~5 | 不变，追加 6/7 |
| 原菜单 ID 101~109 及 `sys:` 权限标识 | 保留；“系统日志”更名“操作日志”；删除 youlai 演示菜单（数据大屏、通用组件、多级菜单、路由示例） |
| 原演示账号 youlai/test/dept_manager… | 不再预置，用 `90_seed_dev_demo.sql` 的集团化演示账号替代 |
