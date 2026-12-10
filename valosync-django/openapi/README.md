# OpenAPI 接口描述

`openapi.json` 由后端代码生成，**不要手改**。改了视图 / 序列化器后重新导出并一起提交：

```bash
DJANGO_ENV=dev python manage.py export_openapi          # 或 scripts/export_openapi.sh
DJANGO_ENV=dev python manage.py export_openapi --check  # CI：有文档告警或文件过期即失败
```

## 约定（前端生成类型时会用到）

| 项 | 说明 |
|---|---|
| 响应外壳 | 所有接口返回 `{code, msg, data}`，`code="00000"` 为成功；文档里的组件名一般为 `XxxResult` / `XxxPage` |
| 未细化的接口 | 少数普通 APIView 尚未写 `@extend_schema`，文档里请求体为任意对象、响应为 `ApiResult`（`data` 任意 JSON） |
| ID | 所有 BigInt ID 以**字符串**传输（`type: string, pattern: ^\d+$`），避免 JS 精度丢失 |
| 认证 | `jwtAuth`：`Authorization: Bearer <accessToken>` |
| 租户 | 请求头 `X-Company-ID` 切换当前公司；平台超管可用 `X-Group-ID` |
| 二次校验 | 敏感接口需请求头 `X-Reauth-Token`（`POST /api/v1/auth/reauth` 获取），缺失时返回 `A0313` |
| 幂等 | 提交类接口可带 `Idempotency-Key` |
| operationId | `v1_<路径>_[by_<路径参数>]_<动作>`，可直接用作生成函数名 |

## 前端使用（前端开工时）

```bash
# 在 valosync-monorepo 中，例如生成 TS 类型
npx openapi-typescript ../valosync-django/openapi/openapi.json -o packages/api/src/schema.d.ts
```
