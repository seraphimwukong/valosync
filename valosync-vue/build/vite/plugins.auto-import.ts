/**
 * 插件集中声明（其他文件禁止重复声明插件）：
 *  - @vitejs/plugin-vue（web；mobile 由 uni 插件内置）
 *  - unplugin-auto-import：vue / vue-router / pinia / vue-i18n + @packages/{hooks,utils,stores} 导出
 *  - unplugin-vue-components：ElementPlusResolver（el-*）+ @packages/ui（Vs*）
 *  - gzip + brotli 压缩、visualizer（仅 ANALYZE=true）
 */
import { readFileSync, readdirSync } from 'node:fs'
import type { PluginOption } from 'vite'
import vue from '@vitejs/plugin-vue'
import AutoImport from 'unplugin-auto-import/vite'
import Components from 'unplugin-vue-components/vite'
import { ElementPlusResolver } from 'unplugin-vue-components/resolvers'
import { compression } from 'vite-plugin-compression2'
import { visualizer } from 'rollup-plugin-visualizer'
import { r, type Platform } from './resolve.ts'
import type { ViteEnv } from './env.ts'

/** 共享包里允许免导入的包：自动扫描其值导出（函数/常量），保持从包出口 `@packages/<pkg>` 导入 */
const AUTO_IMPORT_PACKAGES = ['hooks', 'utils', 'stores'] as const

const EXPORT_RE = /export\s+(?:async\s+)?(?:function\*?|const|let|class)\s+([A-Za-z_$][\w$]*)/g

export function scanPackageExports(pkg: string): string[] {
  const dir = r('packages', pkg)
  const names = new Set<string>()
  for (const f of readdirSync(dir)) {
    if (!/\.ts$/.test(f) || f.endsWith('.d.ts') || f === 'index.ts') continue
    for (const m of readFileSync(`${dir}/${f}`, 'utf8').matchAll(EXPORT_RE)) names.add(m[1]!)
  }
  return [...names].sort()
}

function autoImport(platform: Platform) {
  return AutoImport({
    imports: [
      'vue',
      ...(platform === 'web' ? (['vue-router'] as const) : []),
      'pinia',
      'vue-i18n',
      ...AUTO_IMPORT_PACKAGES.map((p) => ({ [`@packages/${p}`]: scanPackageExports(p) })),
    ],
    // 只由 web 生成并提交 types/auto-imports.d.ts（mobile 的导入集合是其子集，共用同一份声明）
    dts: platform === 'web' ? r('types/auto-imports.d.ts') : false,
    vueTemplate: true,
    eslintrc: { enabled: false },
  })
}

function components() {
  return Components({
    dirs: [],
    resolvers: [
      ElementPlusResolver({ importStyle: 'css' }),
      (name: string) => (/^Vs[A-Z]/.test(name) ? { name, from: '@packages/ui' } : undefined),
    ],
    dts: r('types/components.d.ts'),
  })
}

/**
 * uni 插件强制 resolve.preserveSymlinks=true，在 pnpm 严格布局下会导致根依赖的子依赖
 * （如 pinia → @vue/devtools-api）无法解析；此插件在 uni 之后把它改回 false
 */
function pnpmSymlinksForUni(): PluginOption {
  return {
    name: 'valosync:uni-pnpm-symlinks',
    enforce: 'post',
    config: () => ({ resolve: { preserveSymlinks: false } }),
  }
}

/**
 * 移动端不编译 Web 页面：模块 index.ts 会导出 webRoutes（其中懒加载 views/web/*.vue），
 * 移动端把这些导入替换为空组件，避免 el-* 进入小程序/H5 包
 */
const WEB_VIEW_RE = /[\\/]modules[\\/][^\\/]+[\\/]views[\\/]web[\\/]/
const WEB_VIEW_STUB = r('build/vite/stubs/web-only-view.ts')

function stubWebViewsOnMobile(): PluginOption {
  return {
    name: 'valosync:stub-web-views',
    enforce: 'pre',
    async resolveId(source, importer, options) {
      if (!source.includes('views/web/')) return null
      const resolved = await this.resolve(source, importer, { ...options, skipSelf: true })
      return resolved && WEB_VIEW_RE.test(resolved.id) ? WEB_VIEW_STUB : null
    },
  }
}

export function createPlugins(
  platform: Platform,
  env: ViteEnv,
  extra: PluginOption[] = []
): PluginOption[] {
  const plugins: PluginOption[] = [...extra, autoImport(platform)]
  if (platform === 'web') {
    plugins.unshift(vue())
    plugins.push(components())
    plugins.push(
      compression({
        algorithms: ['gzip', 'brotliCompress'],
        threshold: 10 * 1024,
        exclude: [/\.(png|jpe?g|gif|webp|avif|ico|woff2?)$/],
      })
    )
  }
  if (platform === 'mobile') plugins.push(pnpmSymlinksForUni(), stubWebViewsOnMobile())
  if (env.ANALYZE) {
    plugins.push(
      visualizer({
        filename: 'dist/stats.html',
        gzipSize: true,
        brotliSize: true,
        open: false,
      }) as PluginOption
    )
  }
  return plugins
}
