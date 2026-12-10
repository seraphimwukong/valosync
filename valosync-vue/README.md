# valosync · ERP 融合平台（双端 Monorepo）

一个仓库同时支撑 **Web 管理端**（Vue3 + Vite8 + Element-Plus）与 **移动端**（UniApp Vue3：H5 / 微信小程序 / App），
面向「集团 → 分公司 → 部门 → 用户」多租户场景。

| 基线                                         | 版本                                                               |
| -------------------------------------------- | ------------------------------------------------------------------ |
| Node / pnpm / Turborepo                      | ≥ 24 / ≥ 12 / ≥ 2（`.nvmrc` + `engines` + `postinstall` 校验）     |
| Vue / Vite / TypeScript / vue-tsc            | 3.5 / **8.4（全仓统一，含 uni）** / 6.0 / 3.4                      |
| Element-Plus / Pinia / Vue-Router / Vue-I18n | 2.14 / 3 / 4 / 11                                                  |
| ESLint / Prettier                            | 10（flat config）/ 3                                               |
| 提交 & 发版                                  | husky + lint-staged + commitlint + Commitizen(cz-git) + release-it |

> 说明：需求文档写的「Element-Plus 4.x」目前不存在，最新为 2.x；TypeScript 用 6.0（typescript-eslint 尚不支持 7.x）。

## 目录约定

```text
.
├── build/vite/                # Vite 企业拆分（@valosync/build）
│   ├── index.ts               #   只做组装 mergeConfig(base, proxy, plugins, optimization)
│   ├── resolve.ts             #   模块解析：别名（@ @web @mobile @components @api @modules @packages），读取 tsconfig.base.json
│   ├── base.ts                #   envDir / resolve / server.fs / define
│   ├── env.ts                 #   唯一 loadEnv 入口
│   ├── proxy.ts               #   /api -> VITE_API_BASE_URL，超时 = VITE_API_TIMEOUT
│   ├── plugins.auto-import.ts #   vue / auto-import / components(ElementPlusResolver) / gzip+brotli / visualizer
│   ├── optimization.ts        #   Rolldown codeSplitting 分包 + terser drop_console + sourcemap
│   └── stubs/                 #   移动端替换 Web 页面用的空组件
├── packages/                  # 双端共享（无 src 层级，统一 index.ts 出口）
│   ├── api-client  utils  hooks  stores  i18n  ui  lowcode-engine
│   └── eslint-config  tsconfig
├── modules/<m>/               # 业务模块（无 src 层级）
│   ├── index.ts               #   必须导出 { api, webRoutes, mobileRoutes, lang }
│   ├── api/  lang/  router/{web.ts,mobile.ts}  views/{web,mobile}/
├── platform/
│   ├── web/src/               # main / App / router / i18n / layout / views / api / utils
│   └── mobile/src/            # main / App / pages.json(生成) / manifest.json / i18n / utils
├── scripts/                   # 门禁脚本
├── types/                     # auto-imports.d.ts / components.d.ts（已提交）/ env.d.ts / router.d.ts
└── patches/                   # pnpm patch：uni-app 兼容 Vite 8 / Monorepo 的补丁
```

- 除 `platform/*` 外不使用 `src/` 层级（`check:modules` 强校验）。
- vue / vite / eslint / typescript / element-plus / vue-tsc / prettier 与全部提交工具只装在**根目录**；
  子包仅声明 `workspace:*` 依赖，移动端额外声明 `@dcloudio/*`。
- 模块共 9 个：`base-system` `hrms` `wms` `vehicle` `fuel` `maintenance` `print-template` `report` `report-design`。

## 常用命令

```bash
pnpm install
pnpm dev:web          # Web      http://localhost:3100
pnpm dev:mobile       # H5       http://localhost:3110 （VITE_APP_PORT + 10）
pnpm dev:mp-weixin    # 微信小程序，产物 platform/mobile/dist/dev/mp-weixin
pnpm build            # 双端构建（web: prod 模式 + 首屏检查；mobile: H5）
pnpm lint | pnpm typecheck
pnpm gen:mobile       # modules/*/router/mobile.ts -> pages.json + 包装页（产物需提交）
pnpm check:env        # 环境变量 / 密钥 / engines 检查
pnpm verify           # CI 全量门禁（见下）
pnpm analyze          # ANALYZE=true 构建，产出 platform/web/dist/stats.html
pnpm commit           # cz-git 交互式提交
pnpm release          # release-it + conventional-changelog
```

| 环境     | 文件                         | 端口（web） | sourcemap | drop_console |
| -------- | ---------------------------- | ----------- | --------- | ------------ |
| 本地兜底 | `.env`                       | 3100        | ✗         | ✗            |
| 开发联调 | `.env.dev`（`--mode dev`）   | 3100        | ✗         | ✗            |
| 预发布   | `.env.stag`（`--mode stag`） | 3101        | ✓         | ✗            |
| 生产     | `.env.prod`（`--mode prod`） | 3102        | ✗         | ✓            |

## CI 门禁（`pnpm verify`）

1. `check:env`：四个 env 文件 11 个 key 齐全、prod 必须关 sourcemap/开 drop_console、
   禁止提交 `.env*.local / *secret* / *.pem / *.key`、任何 `.env*` 不得出现 `VITE_API_SIGN_SECRET`、
   CI 构建 stag/prod 时要求已注入 `VITE_API_SIGN_SECRET`、node/pnpm 版本。
2. `check:modules`：模块结构与四出口、禁止 `src/`、禁止 `../../..`、禁止 `@packages/x/深路径`、
   禁止模块互引、packages 禁止反向依赖、platform 只能经 `@modules/<m>` 入口、移动端禁用 `el-*` / element-plus。
3. `check:mobile-pages`：`pages.json` 与包装页必须与 `mobile.ts` 一致（防手改）。
4. `check:vite-size`：vite 配置文件 ≤ 500 行。
5. `turbo run lint`（ESLint：no-console 生产报错、multi-word-component-names、no-explicit-any、禁止 `../` 父级导入等）。
6. `turbo run typecheck`（vue-tsc，19 个工作区）。
7. `turbo run build` + `check:first-screen`：首屏不含 `lowcode-vendor / vendor-echarts / module-report-design`。

## 关键设计

- **免导入**：`ref / computed / useI18n / useRouter / useDict / usePermission / useAppStore / formatDate …`
  由 unplugin-auto-import 提供（自动扫描 `packages/{hooks,utils,stores}` 的导出），类型见 `types/auto-imports.d.ts`。
  示例：`modules/vehicle/views/web/VehicleList.vue`。
- **网络**：`@packages/api-client` 是唯一出口，平台在启动时注入 baseURL / 超时 / 签名 secret / token / 提示方式 / 适配器
  （Web: fetch；Mobile: `uni.request` / `uploadFile` / `downloadFile`）。401 → 刷新一次重试 → 失败跳登录。
- **签名**：`X-Timestamp + X-Nonce(16) + X-Sign = HMAC-SHA256(method+path+timestamp+nonce+body, secret)`，上传走 query 签名。
- **加密**：`@packages/utils` 的 AES-GCM / RSA-OAEP / HMAC 基于 WebCrypto，密钥只经参数传入；
  小程序无 WebCrypto 时用 `setCryptoProvider()` 注入降级实现。
- **移动端页面**：UniApp 页面必须位于 `src/` 下，`gen:mobile` 为每个模块移动页生成
  `platform/mobile/src/pages/<m>/<path>.vue` 包装页（透传 `onLoad` 参数为 `query` prop）。
- **报表**：`report-design` 三栏画布（物料 / 画布：拖入、选中、移动、缩放、删除、层级 / 属性面板含数据源绑定），
  保存 `{ version: 1, nodes }` 到 localStorage；`report` 用 `lowcode-engine.render` 渲染并以 ECharts 覆盖图表节点。
- **低代码**：`lowcode-engine` 提供 `render(schema, context)` 与 `RenderForm(schema)` 占位，替换芋道渲染器的方法写在 `render.ts` 注释中。

## Vite 8 + UniApp 兼容说明（重要）

uni-app 官方依赖锁定 Vite 5.2.8，本仓库按要求用 `pnpm overrides` 强制 Vite 8（Rolldown），为此做了：

- `build/vite/plugins.auto-import.ts`
  - `valosync:uni-pnpm-symlinks`：uni 强制 `preserveSymlinks: true`，在 pnpm 严格布局下无法解析根依赖的子依赖，改回 false；
  - `valosync:stub-web-views`：移动端构建把 `modules/*/views/web/**` 替换为空组件，避免 Web 页面/Element-Plus 进入移动端包。
- `patches/`（`pnpm install` 自动应用）
  - `@dcloudio/uni-mp-vite`：`this.resolve` 未绑定 this，Rolldown 下报错；
  - `@dcloudio/uni-cli-shared`：位于 `src/` 外的工作区源码在小程序产物中映射到 `workspace/` 目录。
- 构建时仍会看到 uni 的 `esbuild` / `optimizeDeps.esbuildOptions` 弃用提示，不影响产物。
- **升级 uni-app 版本时需重新生成上述补丁**；如遇无法修复的问题，退路是只让 `platform/mobile` 使用 Vite 5。
- 已验证：H5 dev/build、微信小程序 build；App 端与小程序真机运行需在 HBuilderX / 微信开发者工具中验证。

## 后续联调 TODO

- [ ] 与后端确认 `X-Sign` 拼接顺序与分隔符（`SIGN_SEPARATOR`）、空 body 处理、`GET` 是否包含 query。
- [ ] 获取 stag/prod `VITE_API_SIGN_SECRET` 与 RSA 公钥指纹的 CI Secrets key 名。
      注意：通过 `VITE_` 注入的 secret 会被打进前端产物，建议后端改为「登录后下发的会话级签名密钥」。
- [ ] 登录密码 RSA-OAEP 加密：接入 `getPublicKey` 后在 `LoginPage` 中调用 `rsaOaepEncrypt`。
- [ ] 芋道 `yudao-vue` 具体版本锁定与 form-create / 报表 schema 字段对齐。
- [ ] 打印模板纸张尺寸 / 打印机协议确认（Web 打印 vs Mobile 蓝牙打印）。
- [ ] 小程序端加密降级库选型（sm-crypto / jsencrypt），通过 `setCryptoProvider()` 注入。
- [ ] 后端字典接口 `/system/dict-data/list`、权限接口 `/system/auth/get-permission-info` 字段确认。
