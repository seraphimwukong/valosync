# valosync-django

ValoSync 集团化平台后端，基于django开发：集团 → 公司 → 部门 → 用户多租户，PostgreSQL + Redis。

## 交付进度

| Step | 内容 | 状态 |
|---|---|---|
| 1 | 架构文档 + ER 图 + 目录树 + PG 建表 SQL + 数据权限矩阵 | ✅ |
| 2 | 租户核心（TenantBaseModel / TenantMiddleware / 数据范围 / DataScopePermission）、集团/公司/岗位/登录日志/安全日志/文件、现有模块租户化、.env.dev·stag·prod | ✅ verify_tenant 36/36 |
| 3 | 9 个空模块脚手架 + `/api/v1/<模块>/` 路由 + 菜单 fixture + pytest 冒烟 + print/workflow/report 扩展点 | ✅ pytest 66 passed |
| 4 | 安全加固 + [SECURITY.md](SECURITY.md) 自测清单 | ✅ pytest 84 passed，check --deploy 无问题 |
| 5 | openapi 导出 `manage.py export_openapi`（[openapi/](openapi/README.md)，前端 monorepo 暂不做） | ✅ 无告警，pytest 87 passed |
| 6 | `docker-compose.yml` + `Dockerfile.backend` + README 快速启动 | ✅ compose 三服务 healthy，容器内 verify_tenant 36/36 |

## 本机快速启动（dev）

要求：Python 3.12~3.14（Django 6.0 不支持 3.10/3.11）、本机 PostgreSQL、本机 Redis（无密码）。

```bash
cd /data/Projects/VolaSync/valosync-django

# 1. 数据库：建 valosync 用户 + valosync_dev/stag/prod 三个库，初始化 dev（含演示数据）
bash scripts/db/init_postgres.sh            # 已初始化过要重建：RESET=1 bash scripts/db/init_postgres.sh dev

# 2. Python 依赖
python3 -m venv venv1234 && source venv1234/bin/activate
pip install -r requirements-dev.txt

# 3. Django 内置表（auth_* / contenttypes / admin_log），业务表已由 SQL 建好
export DJANGO_ENV=dev                       # 读取 .env.dev；预发/生产改成 stag / prod
python manage.py migrate
python manage.py check

# 4. 集团化验收自检（登录 9 个演示账号，按数据权限矩阵逐项断言）
python manage.py verify_tenant

# 5. 冒烟测试（直接用 valosync_dev 库，每个用例事务回滚，不污染数据）
pytest

# 6. 启动
python manage.py runserver 0.0.0.0:8000
# Swagger: http://localhost:8000/api/docs/swagger/    健康检查: http://localhost:8000/api/healthz
```

需要 WebSocket（实时消息）时用 ASGI 启动：`uvicorn config.asgi:application --reload --port 8000`。

## Docker 启动（可选，一键环境）

不想装本机 PostgreSQL/Redis，或要在干净环境里验证时使用；与本机已安装的服务互不影响。

```bash
cd /data/Projects/VolaSync/valosync-django
docker compose up -d --build        # 首次：建 valosync 用户 + 三个库，初始化 valosync_dev（含演示数据）
docker compose ps                   # 三个服务都应为 healthy
curl http://localhost:8080/api/healthz
docker compose exec backend python manage.py verify_tenant   # 在容器里跑验收自检
```

| 服务 | 镜像 | 宿主机端口 | 说明 |
|---|---|---|---|
| postgres | `docker/postgres/Dockerfile`（基于 postgres:16-alpine） | 127.0.0.1:15432 | 建表 SQL 打包进镜像，首次启动自动执行 00~04（dev 加 90）；改了 SQL 需 `up --build` 且 `down -v` 重建 |
| redis | redis:7-alpine | 127.0.0.1:16379 | 无密码，AOF 持久化 |
| backend | `Dockerfile.backend` | 8080 | uvicorn（HTTP + WebSocket），非 root；启动时等库 → migrate → collectstatic |

可覆盖变量（导出到 shell，或写在项目根目录 `.env`，该文件已被 git 忽略）：

| 变量 | 默认 | 说明 |
|---|---|---|
| `DJANGO_ENV` | dev | 读取 `.env.<环境>`，连接 `valosync_<环境>` 库 |
| `DB_PASSWORD` | Geron6688 | 容器内 valosync 用户密码（建库时设置，之后改需 `down -v` 重建或手动 ALTER ROLE） |
| `VALOSYNC_INIT_ENVS` | dev | 首次初始化哪些库，例如 `"dev stag"`；只在数据卷为空时生效 |
| `BACKEND_HOST_PORT` / `PG_HOST_PORT` / `REDIS_HOST_PORT` | 8080 / 15432 / 16379 | 宿主机端口 |
| `WEB_CONCURRENCY` | 2 | uvicorn 进程数 |
| `DOCKER_S3_ENDPOINT` | `http://host.docker.internal:9000` | 文件存储地址（本机 MinIO/RustFS） |
| `FORWARDED_ALLOW_IPS` | 127.0.0.1 | 前面有 Nginx 等反向代理时填代理 IP，并设 `TRUST_X_FORWARDED_FOR=true` |

常用：`docker compose logs -f backend` 看日志；`docker compose down` 停止（数据保留）；`docker compose down -v` 连数据删除，下次 `up` 重新初始化。

用 compose 跑 stag/prod：`DJANGO_ENV=prod VALOSYNC_INIT_ENVS="prod" docker compose up -d --build`。prod 默认强制 HTTPS 跳转、校验 `DJANGO_ALLOWED_HOSTS`，
需要放在配好证书的反向代理后面（代理传 `X-Forwarded-Proto: https`）；直接用 HTTP 访问会被 301 到 https。

## 环境

| DJANGO_ENV | 环境文件 | settings | 数据库 | Redis DB |
|---|---|---|---|---|
| dev | `.env.dev` | `config/settings/dev.py` | valosync_dev | 0（Celery 1） |
| stag | `.env.stag` | `config/settings/stag.py` | valosync_stag | 2（Celery 3） |
| prod | `.env.prod` | `config/settings/prod.py` | valosync_prod | 4（Celery 5） |

系统环境变量优先于文件。`.env.*` 含密钥，已在 `.gitignore` 忽略，只提交 `.env.example`。
`.env.prod` 上线前要改：`DJANGO_ALLOWED_HOSTS`、`CORS_ALLOWED_ORIGINS`、`CSRF_TRUSTED_ORIGINS`、S3 地址与密钥；prod 启动时会拒绝弱密钥、`DEBUG=true`、`ALLOWED_HOSTS=*`。

## 账号

| 账号 | 密码 | 说明 |
|---|---|---|
| valosync | Geron6688 | 平台超级管理员（开发超管） |
| admin | 123456 | 系统管理员，首次登录强制改密 |
| grp_admin / a_admin / a_manager / a_user / b_admin / b_user / multi_user | Valo@123456 | 仅 dev 库，见 [数据权限矩阵 §3](docs/architecture/03-data-scope-matrix.md) |

## 多租户用法（前端/接口调用方）

- 登录后令牌里带 `gid/cid`（默认 = 主公司）。
- 切换公司：每个请求带请求头 `X-Company-ID: <公司ID>`，或调 `POST /api/v1/companies/switch {companyId}` 拿到带新 `cid` 的令牌。
- 顶栏下拉：`GET /api/v1/companies/switchable`；当前上下文：`GET /api/v1/users/me` 的 `data.tenant`。
- 平台超管跨集团：`X-Group-ID`。越权切换返回 `403 {code:"A0301"}` 并写 `sys_security_log`。

## 新增接口（Step2）

| 路径 | 说明 |
|---|---|
| `/api/v1/tenant-groups` | 集团 CRUD（平台超管），新建集团自动建“总部”公司和根部门 |
| `/api/v1/companies` | 公司树 CRUD、`/switchable`、`/switch` |
| `/api/v1/posts` | 岗位（集团通用 / 公司私有） |
| `/api/v1/users/{id}/companies` | GET 查看 / PUT 设置兼职公司 |
| `/api/v1/users/{id}/unlock` | 解除登录锁定 |
| `/api/v1/login-logs`、`/api/v1/security-logs` | 登录日志、安全日志（只读） |
| `GET /api/v1/files` | 文件列表（上传自动入 `sys_file`） |
| `/api/healthz` | 健康检查（不暴露版本） |

## 9 个业务模块（Step3 骨架）

| 模块 | 路由 | 示例表 | 列表权限 | 扩展点 |
|---|---|---|---|---|
| hrms 人力资源 | `/api/v1/hrms/` | hrms_employee | `hrms:employee:list` | 手机号/身份证脱敏输出 |
| wms 仓储管理 | `/api/v1/wms/` | wms_warehouse | `wms:warehouse:list` | |
| vehicle 车辆管理 | `/api/v1/vehicle/` | vehicle_car | `vehicle:car:list` | |
| fuel 油料管理 | `/api/v1/fuel/` | fuel_card | `fuel:card:list` | 卡号脱敏输出 |
| maintenance 维修管理 | `/api/v1/maintenance/` | maintenance_order | `maintenance:order:list` | |
| report 报表系统 | `/api/v1/report/` | report_definition | `report:center:list` | `GET /api/v1/report/<biz>?group_by=&date_from=&date_to=&cross_company=1` |
| print 打印模板 | `/api/v1/print/` | print_template | `print:template:list` | `POST /api/v1/print/render-test` |
| workflow 工作流 | `/api/v1/workflow/` | wf_definition / wf_instance / wf_task | `workflow:definition:list` | `POST /api/v1/workflow/callback`（Idempotency-Key 幂等） |
| erp ERP对接 | `/api/v1/erp/` | erp_sync_log | `erp:sync:list` | |

每个模块目录：`apps.py models.py admin.py serializers.py views.py urls.py permissions.py filters.py tests/test_smoke.py fixtures/menu_<模块>.json README.md`（业务表规划在各自 README）。
菜单已在 `02_seed_system.sql` 中初始化；fixture 与种子同 ID，可用 `python manage.py loaddata menu_vehicle` 单独恢复某个模块的菜单。
代码生成：选中带齐租户公共列的表时，生成的模型自动继承 `TenantBaseModel`、视图继承 `TenantModelViewSet`。

## 安全（Step4）

登录锁定、密码复杂度/历史/过期、刷新令牌轮换与重放检测、三档限流、Idempotency-Key、敏感操作二次校验 + diff 审计、
上传魔数校验与病毒扫描钩子、安全响应头、生产不暴露堆栈与接口文档。逐条说明与自测方法见 [SECURITY.md](SECURITY.md)。

## 接口描述（Step5）

```bash
python manage.py export_openapi          # 生成 openapi/openapi.json（改了接口后重新导出并提交）
python manage.py export_openapi --check  # CI 用：有文档告警或文件过期 → 失败
```
约定（ID 字符串、响应外壳、operationId 规则等）见 [openapi/README.md](openapi/README.md)。开发环境在线文档：`/api/docs/swagger/`、`/api/docs/redoc/`。

## 文档

- [架构设计 + 目录树](docs/architecture/01-architecture.md)
- [ER 图](docs/architecture/02-er-diagram.md)
- [数据权限矩阵](docs/architecture/03-data-scope-matrix.md)
- [从 youlai MySQL 迁移](scripts/migrate_mysql_to_pg.md)
