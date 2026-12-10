/**
 * 构建优化：分包（manualChunks）、异步路由策略、drop_console / sourcemap（均由 env 驱动）
 * 规则：不写 dev server 配置
 *
 * 异步路由策略：
 *  - 所有模块页面在 modules/<m>/router/web.ts 中一律 `() => import('./views/...')`
 *  - 页面代码按模块归入 `module-<m>` chunk；报表设计/低代码画布/大表格强制异步，首屏不含
 *    lowcode-vendor / vendor-echarts / module-report-design
 */
import type { UserConfig } from 'vite'
import type { ViteEnv } from './env.ts'

export const manualChunks: Record<string, string[]> = {
  'vendor-vue': ['vue', 'vue-router', 'pinia', 'vue-i18n', '@vue', '@intlify'],
  'vendor-element': [
    'element-plus',
    '@element-plus',
    'lodash-es',
    'lodash-unified',
    '@vueuse',
    '@floating-ui',
    '@popperjs',
    'async-validator',
    'dayjs',
    'memoize-one',
    'normalize-wheel-es',
    '@ctrl',
  ],
  'vendor-echarts': ['echarts', 'vue-echarts', 'zrender', 'tslib'],
  'lowcode-vendor': ['@packages/lowcode-engine'],
}

const escape = (s: string) => s.replace(/[.*+?^${}()|[\]\\/]/g, '\\$&')

/** node_modules 包名列表 → 匹配 pnpm 布局（node_modules/.pnpm/x@v/node_modules/<pkg>/...）的正则 */
function depsTest(deps: string[]): RegExp {
  const names = deps.map((d) => escape(d)).join('|')
  return new RegExp(`[\\\\/]node_modules[\\\\/](?:${names})(?:[\\\\/]|$)`)
}

/** 页面代码按模块归组：只取 modules/<m>/views/**，路由/语言/接口定义随入口 */
const MODULE_VIEW_RE = /[\\/]modules[\\/]([^\\/]+)[\\/]views[\\/]/

/** 路径 -> chunk 名（供分析与 scripts 使用） */
export function chunkName(id: string): string | undefined {
  for (const [name, deps] of Object.entries(manualChunks)) {
    if (name === 'lowcode-vendor') continue
    if (depsTest(deps).test(id)) return name
  }
  if (/[\\/]packages[\\/]lowcode-engine[\\/]/.test(id)) return 'lowcode-vendor'
  const mod = id.match(MODULE_VIEW_RE)
  return mod ? `module-${mod[1]}` : undefined
}

/**
 * Rolldown codeSplitting：
 *  - vendor 组优先级高于模块组，先捕获三方依赖
 *  - includeDependenciesRecursively=false：模块页面 chunk 不会把入口共享的 api/lang 拉进来，
 *    保证入口不静态依赖 module-* / lowcode-vendor / vendor-echarts
 */
export function codeSplitting() {
  return {
    includeDependenciesRecursively: false,
    groups: [
      ...Object.entries(manualChunks)
        .filter(([name]) => name !== 'lowcode-vendor')
        .map(([name, deps]) => ({ name, test: depsTest(deps), priority: 30 })),
      { name: 'lowcode-vendor', test: /[\\/]packages[\\/]lowcode-engine[\\/]/, priority: 25 },
      { name: (id: string) => chunkName(id) ?? null, test: MODULE_VIEW_RE, priority: 10 },
    ],
  }
}

export function createOptimization(env: ViteEnv): UserConfig {
  return {
    build: {
      target: 'es2022',
      manifest: true,
      sourcemap: env.VITE_BUILD_SOURCEMAP,
      chunkSizeWarningLimit: 1200,
      reportCompressedSize: false,
      minify: 'terser',
      terserOptions: {
        compress: {
          drop_console: env.VITE_BUILD_DROP_CONSOLE,
          drop_debugger: env.VITE_BUILD_DROP_CONSOLE,
        },
        mangle: { toplevel: true },
        format: { comments: false },
      },
      rolldownOptions: {
        output: {
          codeSplitting: codeSplitting(),
          chunkFileNames: 'assets/js/[name]-[hash].js',
          entryFileNames: 'assets/js/[name]-[hash].js',
          assetFileNames: 'assets/[ext]/[name]-[hash].[ext]',
        },
      },
    },
  }
}
