# ValoSync 安全加固说明与自测清单

> 范围：valosync-django 后端（Step4）。前端安全项（令牌自动刷新、`v-hasPerm`、敏感字段掩码组件、CSP meta）在前端开工时按 §9 对接。
> 自动化回归：`pytest tests/test_security.py`（每一行“自动化”列标 ✅ 的都有对应用例）。

## 1. 认证与令牌

| # | 要求 | 实现 | 自测方法 | 自动化 |
|---|---|---|---|---|
| 1.1 | access 短（2h 可配）、refresh 长（7d） | `JWT_ACCESS_TOKEN_LIFETIME` / `JWT_REFRESH_TOKEN_LIFETIME`（秒） | 登录响应 `expiresIn=7200` | |
| 1.2 | refresh 轮换 | `CustomTokenRefreshSerializer`：每次刷新签发新 refresh，旧 jti 进 Redis 黑名单 | 刷新两次，第二次用旧 refresh → `A0231` | ✅ |
| 1.3 | refresh 重放检测 | 黑名单中的 refresh 再出现 → 吊销该用户全部会话 + 安全日志 `TOKEN_REUSE`（高风险） | 同上，之后新 access 也 401 | ✅ |
| 1.4 | 注销即失效 | 退出时 access、refresh 的 jti 都进黑名单 | 退出后用原 access 调 `/users/me` → 401 | ✅ |
| 1.5 | 改密 / 禁用 / 角色数据范围变化即失效 | `invalidate_user_sessions()`：Redis 与 `sys_user.token_version` 同时 +1；认证时取两者较大值比较 | 改密后旧令牌 401 | ✅（重放用例间接覆盖） |
| 1.6 | 密钥只从环境变量读、不许弱值 | `require_env`；prod 启动时拒绝长度 < 50、`django-insecure`、`change`、`123456` | `DJANGO_ENV=prod` 用弱密钥启动 → RuntimeError | |
| 1.7 | 账号状态实时生效 | 认证时检查禁用 / 删除 / 锁定 | 禁用用户后其令牌 401 | |

## 2. 账号与密码

| # | 要求 | 实现 | 自测方法 | 自动化 |
|---|---|---|---|---|
| 2.1 | argon2 哈希 | `PASSWORD_HASHERS` 首位 Argon2；旧 pbkdf2 种子哈希在首次登录时自动升级 | `SELECT password FROM sys_user WHERE username='valosync'` 登录后以 `argon2$` 开头 | |
| 2.2 | 复杂度 ≥8 位 字母+数字+特殊 | `core/security/password.py`（`sys.security.pwdMinLength` 可调）；新建/导入/重置/本人改密统一走 `set_user_password()` | 改密为 `abc123` → 报错 | ✅ |
| 2.3 | 连续 5 次失败锁 30 分钟 | 登录序列化器 + F 表达式原子计数；锁定写 `ACCOUNT_LOCKED`；二次校验输错同样计数 | 错 5 次后正确密码也被拒（`A0211`） | ✅ |
| 2.4 | 90 天过期提醒 | 登录响应与 `/users/me` 返回 `pwdExpireInDays / pwdRemind`（提前 7 天） | 把 `pwd_update_time` 改到 85 天前，登录看 `pwdRemind=true` | |
| 2.5 | 最近 3 次不可重复 | `sys_password_history` 保留最近 N 条哈希（`sys.security.pwdHistory`） | 连续改两次后改回第一次 → 报错 | ✅ |
| 2.6 | admin 初始密码强提醒 | ① 种子 `pwd_must_change=1`，未改密前除改密/个人信息/退出/路由外接口一律 403 `A0214`；② `manage.py check`/`runserver` 启动告警 `valosync.W001`；生产仍为 123456 → `valosync.E001` 阻止 `check --deploy` | `python manage.py check` 看到 W001 | ✅ |
| 2.7 | 管理员代建/重置的账号首次登录必须改密 | `set_user_password(..., must_change=True)` | 新建用户登录后调业务接口 → `A0214` | |
| 2.8 | 不暴露账号是否存在 | 不存在 / 已删除账号统一返回“用户名或密码错误” | 随便一个用户名登录 → `A0210` | ✅ |

## 3. 授权

| # | 要求 | 实现 | 自测方法 | 自动化 |
|---|---|---|---|---|
| 3.1 | RBAC + 数据范围双校验 | `HasPerm`（按钮权限，取当前公司生效角色）+ `filter_by_scope` / `DataScopePermission` | 见 `verify_tenant`、`tests/test_modules_mounted.py` | ✅ |
| 3.2 | 无权限 403 + 审计 | `HasPerm` 拒绝写 `PERMISSION_DENIED`；越权数据 `DATA_SCOPE_DENIED`；非法切公司 `TENANT_SWITCH_DENIED` | 查 `sys_security_log` | ✅ |
| 3.3 | 跨公司访问留痕 | 平台超管切公司、报表 `cross_company=1` → `CROSS_COMPANY_ACCESS` | `verify_tenant` 第 7 节 | ✅ |
| 3.4 | 敏感接口二次校验 | `POST /api/v1/auth/reauth` 换 5 分钟 `X-Reauth-Token`；保护：跨公司报表、用户导出、集团/公司/部门修改与删除、角色删除 | 不带令牌改部门 → `A0313` | ✅ |
| 3.5 | 敏感操作记录 diff | `@operation_log(..., diff_model=Model)` 写 `data_before / data_after`（脱敏） | 改部门后查 `sys_log.data_before` | ✅ |
| 3.6 | 防提权 | 不能授予高于自己的数据范围、不能授予自己没有的菜单、非平台用户不能改平台内置角色 | 分公司管理员给角色设 `dataScope=6` → 403 | |
| 3.7 | 租户字段不可伪造 | 新建时 `group_id/company_id/create_by` 强制取上下文 | 建岗位时 body 塞 `company_id=3` 无效 | ✅ |

## 4. 审计与脱敏

| # | 要求 | 实现 | 自动化 |
|---|---|---|---|
| 4.1 | 三张日志表 | `sys_log`（操作）/ `sys_login_log`（登录、登出、刷新、切公司）/ `sys_security_log`（安全事件） | ✅ |
| 4.2 | 所有写操作记 who/when/ip/company | 有 `@operation_log` 的接口记详细日志；其余 POST/PUT/PATCH/DELETE 由 `OperationAuditMiddleware` 兜底 | |
| 4.3 | 脱敏 | `core/audit/masking.py`：手机号、身份证、车牌、油卡/银行卡、邮箱；密码/令牌/验证码类键一律 `******`；业务接口输出 hrms 手机号身份证、fuel 卡号已脱敏 | ✅ |
| 4.4 | IP 归属地不外泄 | 默认不调用第三方 IP 库（`IP_LOCATION_LOOKUP=false`） | |

## 5. 注入 / XSS / CSRF / CORS

| # | 要求 | 实现 | 自动化 |
|---|---|---|---|
| 5.1 | 参数严格校验、过滤白名单 | DRF 序列化器 + django-filter `FilterSet`（只开放声明的参数） | |
| 5.2 | 禁止 raw 拼接 | 业务代码全部 ORM；仅代码生成读 `information_schema`、小程序一处 `INSERT` 均为参数化（后者已移除） | |
| 5.3 | XSS | API 只返回 JSON + `Content-Security-Policy: default-src 'none'`；通知富文本入库前白名单清洗（`core/security/html.py`）；打印模板占位符 HTML 转义 | ✅ |
| 5.4 | CSRF | API 用 Bearer 令牌不走 Cookie，DRF 视图免 CSRF；Django Admin（Cookie 会话）启用 CSRF，Cookie `SameSite=Lax`，prod `Secure` | |
| 5.5 | CORS 白名单 | `CORS_ALLOWED_ORIGINS` 逐个列出，`CORS_ALLOW_CREDENTIALS=False` | |
| 5.6 | ALLOWED_HOSTS 必填 | stag/prod `require_env("DJANGO_ALLOWED_HOSTS")`，prod 禁止 `*` | |

## 6. 上传

| # | 要求 | 实现 | 自动化 |
|---|---|---|---|
| 6.1 | 扩展名白名单 + 黑名单 | `sys.upload.allowedExt`；exe/html/svg/js/php 等永远拒绝 | ✅ |
| 6.2 | MIME（文件头）校验 | 魔数与扩展名必须一致；txt/csv 不得含 NUL 或 `<script` | ✅ |
| 6.3 | 大小 | `FILE_MAX_SIZE_MB` / `sys.upload.maxSizeMb` | |
| 6.4 | 病毒扫描钩子 | 配置 `CLAMAV_HOST` 即用 clamd INSTREAM 扫描；感染拒绝 + `UPLOAD_REJECTED`；扫描器故障时 `UPLOAD_REJECT_ON_SCAN_ERROR` 决定是否放行；结果写 `sys_file.scan_status` | |
| 6.5 | 文件名清洗 | 去路径、去特殊字符 | |

## 7. 限流 / 幂等

| # | 要求 | 实现 | 自动化 |
|---|---|---|---|
| 7.1 | anon 60/min、user 300/min、login 5/min/IP | `RateLimitMiddleware`（Redis ZSet + Lua 原子）；超限 429 + `RATE_LIMITED`；dev 登录档放宽为 60 方便自检 | ✅ |
| 7.2 | 真实 IP | 只有 `TRUST_X_FORWARDED_FOR=true`（部署在可信代理后）才读 `X-Forwarded-For`，防伪造绕过 | |
| 7.3 | Idempotency-Key | `IdempotencyMiddleware`：首个请求结果缓存 24h 回放（`Idempotent-Replayed: true`），处理中 409，同 Key 不同请求体 422 | ✅ |

## 8. 运维

| # | 要求 | 实现 | 自测方法 |
|---|---|---|---|
| 8.1 | DEBUG=false 强制 | prod.py 写死 `DEBUG=False`，`.env` 里 `DEBUG=true` 直接启动失败 | |
| 8.2 | 安全响应头 | `SecurityHeadersMiddleware`：CSP / nosniff / Referrer-Policy / Permissions-Policy / COOP / X-Frame-Options=DENY；HSTS（prod 1 年 + preload）；API 带令牌的响应 `Cache-Control: no-store` | `curl -I localhost:8000/api/healthz` |
| 8.3 | `/api/healthz` 不泄露版本 | 只返回 db/redis 状态 | |
| 8.4 | 错误堆栈不外泄 | DRF 全局异常处理 + `handler500/403/400` 只返回通用提示；上传/删除失败不再回显异常文本 | |
| 8.5 | 生产关闭接口文档 | prod 默认 `API_DOCS_ENABLED=false` | |
| 8.6 | `check --deploy` 无高危 | 见下方命令 | |

```bash
# 生产配置部署检查（S3 密钥用占位值即可通过配置加载）
DJANGO_ENV=prod S3_ACCESS_KEY=x S3_SECRET_KEY=x python manage.py check --deploy
# 预期：System check identified no issues；若 prod 库 admin 仍是 123456，会出现 valosync.E001（这是故意的，改密后消失）
```

## 9. 前端对接约定（前端开工时实现）

| 项 | 约定 |
|---|---|
| 令牌自动刷新 | 401 且 `code=A0230` → 用 refresh 换新；**并发请求只刷一次**（共享 Promise），换到后重放排队请求；`A0231` → 跳登录 |
| 刷新令牌必须替换 | 刷新响应里的 `refreshToken` 每次都是新的，旧的立即作废（再用会触发全端下线） |
| 首次登录改密 | 登录响应 `pwdMustChange=true` 或任意接口返回 `A0214` → 强制跳改密页 |
| 过期提醒 | `pwdRemind=true` → 顶部提示剩余 `pwdExpireInDays` 天 |
| 二次校验 | 接口返回 `A0313` → 弹密码框 → `POST /api/v1/auth/reauth` → 带 `X-Reauth-Token` 重试 |
| 切换公司 | 每个请求带 `X-Company-ID`；或 `POST /api/v1/companies/switch` 换令牌 |
| 防重复提交 | 提交类按钮生成一次 UUID 作为 `Idempotency-Key`，重试复用同一个 |
| 按钮权限 | `v-hasPerm` 读 `/users/me` 的 `perms`（超管为 `*:*:*`） |
| 敏感字段 | 后端已脱敏；前端掩码组件只做展示层“点击查看”时调用带权限的明文接口（二期） |

## 10. 安全相关环境变量

| 变量 | 默认 | 说明 |
|---|---|---|
| `RATE_LIMIT_ANON` / `RATE_LIMIT_USER` / `RATE_LIMIT_LOGIN` | 60 / 300 / 5（dev 登录 60） | 每分钟次数 |
| `RATE_LIMIT_FAIL_CLOSED` | false | Redis 故障时是否拒绝请求 |
| `TRUST_X_FORWARDED_FOR` | false | 部署在 Nginx 等可信代理后设为 true |
| `REAUTH_ENABLED` | true（prod 强制 true） | 敏感操作二次校验 |
| `CLAMAV_HOST` / `CLAMAV_PORT` | 空 / 3310 | 病毒扫描 |
| `UPLOAD_REJECT_ON_SCAN_ERROR` | false | 扫描器不可用时是否拒绝上传 |
| `API_DOCS_ENABLED` | true（prod false） | Swagger / Redoc |
| `IP_LOCATION_LOOKUP` | false | 是否调用第三方 IP 归属地 |

## 11. 已知限制 / 后续

- 刷新令牌黑名单在 Redis；Redis 数据丢失时，已注销的 refresh 在自然过期前可能被再次使用一次（令牌版本号仍在数据库兜底，改密/禁用不受影响）。
- `sys_idempotent_record` 表已建但未启用（幂等结果只存 Redis 24h）。
- 敏感字段“存储加密”（身份证、油卡号）放在对应业务模块二期实现。
- 二次校验目前只支持密码；短信 / TOTP 作为二期选项。
