/**
 * 模块解析：路径别名（@、@web、@mobile、@components、@api、@modules、@packages）
 *
 * 别名唯一真源是根目录 tsconfig.base.json 的 compilerOptions.paths，
 * 这里读取并转换为 Vite resolve.alias，保证 TS / Vite(Web) / Vite(uni Mobile) 三处一致。
 * 区别仅在于 `@/*`：web 端指向 platform/web/src，mobile 端指向 platform/mobile/src（uni 约定）。
 */
import { readFileSync } from 'node:fs'
import { resolve, dirname } from 'node:path'
import { fileURLToPath } from 'node:url'
import type { Alias, ResolveOptions } from 'vite'

export type Platform = 'web' | 'mobile'

export const REPO_ROOT = resolve(dirname(fileURLToPath(import.meta.url)), '../..')

export const r = (...p: string[]) => resolve(REPO_ROOT, ...p)

interface TsConfig {
  compilerOptions: { paths: Record<string, string[]> }
}

/** 读取 tsconfig.base.json 的 paths（JSON 中带 "//" 注释键，无需 JSONC 解析） */
export function readTsPaths(): Record<string, string> {
  const ts = JSON.parse(readFileSync(r('tsconfig.base.json'), 'utf8')) as TsConfig
  return Object.fromEntries(Object.entries(ts.compilerOptions.paths).map(([k, [v]]) => [k, v!]))
}

const escape = (s: string) => s.replace(/[.*+?^${}()|[\]\\/]/g, '\\$&')

export function createAlias(platform: Platform): Alias[] {
  const paths = readTsPaths()
  if (platform === 'mobile') paths['@/*'] = './platform/mobile/src/*'
  return (
    Object.entries(paths)
      // 长前缀优先，防止 `@/` 抢先匹配
      .sort(([a], [b]) => b.length - a.length)
      .map(([key, target]) => {
        const prefix = key.replace(/\*$/, '')
        const dest = r(target.replace(/\*$/, ''))
        return {
          find: new RegExp(`^${escape(prefix)}(.*)$`),
          replacement: `${dest}/$1`,
        }
      })
  )
}

export function createResolve(platform: Platform): ResolveOptions & { alias: Alias[] } {
  return {
    alias: createAlias(platform),
    extensions: ['.mjs', '.js', '.ts', '.jsx', '.tsx', '.json', '.vue'],
    dedupe: ['vue', 'vue-router', 'pinia', 'vue-i18n'],
  }
}
