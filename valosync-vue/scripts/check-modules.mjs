#!/usr/bin/env node
/**
 * 架构门禁（CI 卡点）
 *  - modules/<m> 结构：根目录直接包含 api/ lang/ router/ views/{web,mobile}，禁止 src/ 层级
 *  - modules/<m>/index.ts 必须导出 { api, webRoutes, mobileRoutes, lang }
 *  - packages/* 与 modules/* 禁止 src/ 层级
 *  - 禁止 ../../..；禁止 modules 互引；禁止 packages 反向依赖 platform/modules；
 *    禁止 @packages/x/深路径；platform 只能经 @modules/<m> 入口引用（生成的移动端包装页除外）
 *  - 移动端（views/mobile、platform/mobile）禁止 el-* / element-plus
 */
import { readFileSync, readdirSync, existsSync, statSync } from 'node:fs'
import { resolve, dirname, relative, sep } from 'node:path'
import { fileURLToPath } from 'node:url'

const root = resolve(dirname(fileURLToPath(import.meta.url)), '..')
const errors = []
const rel = (f) => relative(root, f).split(sep).join('/')

const REQUIRED = [
  'index.ts',
  'api/index.ts',
  'router/web.ts',
  'router/mobile.ts',
  'lang/zh-CN.ts',
  'lang/en-US.ts',
  'views/web',
  'views/mobile',
]
const EXPORTS = {
  api: /export\s+\*\s+as\s+api\s+from|export\s+(const|\{[^}]*\b)api\b/,
  webRoutes: /export\s+(const\s+webRoutes|\{[^}]*\bwebRoutes\b[^}]*\})/,
  mobileRoutes: /export\s+(const\s+mobileRoutes|\{[^}]*\bmobileRoutes\b[^}]*\})/,
  lang: /export\s+(\*\s+as\s+lang\s+from|const\s+lang\b|\{[^}]*\blang\b[^}]*\})/,
}

const dirs = (p) =>
  readdirSync(resolve(root, p), { withFileTypes: true })
    .filter((d) => d.isDirectory())
    .map((d) => d.name)
const modules = dirs('modules')
const packages = dirs('packages')

for (const m of modules) {
  const base = resolve(root, 'modules', m)
  if (existsSync(resolve(base, 'src'))) errors.push(`modules/${m}: 禁止 src/ 层级`)
  for (const r of REQUIRED)
    if (!existsSync(resolve(base, r))) errors.push(`modules/${m}: 缺少 ${r}`)
  const idx = resolve(base, 'index.ts')
  if (existsSync(idx)) {
    const code = readFileSync(idx, 'utf8')
    for (const [name, re] of Object.entries(EXPORTS))
      if (!re.test(code)) errors.push(`modules/${m}/index.ts 缺少出口 ${name}`)
  }
}
for (const p of packages)
  if (existsSync(resolve(root, 'packages', p, 'src'))) errors.push(`packages/${p}: 禁止 src/ 层级`)

// ---- 源码扫描 ----
const IGNORE = new Set(['node_modules', 'dist', '.turbo', 'unpackage'])
function walk(d, out = []) {
  for (const e of readdirSync(d, { withFileTypes: true })) {
    if (IGNORE.has(e.name)) continue
    const f = resolve(d, e.name)
    if (e.isDirectory()) walk(f, out)
    else if (/\.(ts|vue|mjs|js|tsx)$/.test(e.name) && !e.name.endsWith('.d.ts')) out.push(f)
  }
  return out
}
const IMPORT_RE =
  /(?:import|export)\s[^'"]*?from\s*['"]([^'"]+)['"]|import\(\s*['"]([^'"]+)['"]\s*\)|import\s+['"]([^'"]+)['"]/g

for (const area of ['modules', 'packages', 'platform']) {
  for (const f of walk(resolve(root, area))) {
    const r = rel(f)
    const code = readFileSync(f, 'utf8')
    const [, owner] = r.split('/')
    const isMobileView = r.includes('/views/mobile/') || r.startsWith('platform/mobile/')
    const isGeneratedPage =
      /^platform\/mobile\/src\/pages\/[^/]+\/.+\.vue$/.test(r) && code.includes('AUTO-GENERATED')

    for (const m of code.matchAll(IMPORT_RE)) {
      const spec = m[1] ?? m[2] ?? m[3]
      if (spec.includes('../../..')) errors.push(`${r}: 禁止 ../../.. 相对路径（${spec}）`)
      if (/^@packages\/[^/]+\/.+/.test(spec))
        errors.push(`${r}: 禁止深路径引用 packages（${spec}），请从 @packages/<pkg> 统一出口导入`)
      if (area === 'packages' && /^(@modules|@web|@mobile|@\/|@components|@api)/.test(spec))
        errors.push(`${r}: packages 禁止反向依赖 platform/modules（${spec}）`)
      if (area === 'modules') {
        const target = spec.match(/^@modules\/([^/]+)/)?.[1]
        if (target && target !== owner)
          errors.push(`${r}: 禁止 modules 互引（${spec}），请经 packages 共享`)
        if (/^(@web|@mobile|@\/|@components|@api)/.test(spec))
          errors.push(`${r}: modules 禁止依赖 platform（${spec}）`)
      }
      if (area === 'platform' && /^@modules\/[^/]+\/.+/.test(spec) && !isGeneratedPage)
        errors.push(`${r}: platform 只能经 @modules/<m> 的 index.ts 引用（${spec}）`)
      if (isMobileView && /^element-plus/.test(spec))
        errors.push(`${r}: 移动端禁止使用 element-plus`)
    }
    if (isMobileView && /<el-[a-z]/.test(code)) errors.push(`${r}: 移动端禁止使用 el-* 组件`)
    if (area === 'packages' && f.endsWith('.vue') && owner !== 'ui')
      errors.push(`${r}: 仅 packages/ui 允许 .vue`)
    if (
      area === 'packages' &&
      /\buni\.[a-zA-Z]+\(/.test(code.replace(/\/\/.*$|\/\*[\s\S]*?\*\//gm, ''))
    )
      errors.push(`${r}: packages 禁止直接调用 uni API，请通过参数/适配器注入`)
  }
}

if (!statSync(resolve(root, 'types/auto-imports.d.ts'), { throwIfNoEntry: false }))
  errors.push('types/auto-imports.d.ts 未生成/未提交')

if (errors.length) {
  console.error(`\n✖ check:modules 失败（${errors.length}）：\n  - ${errors.join('\n  - ')}\n`)
  process.exit(1)
}
console.log(`✔ check:modules 通过（${modules.length} modules / ${packages.length} packages）`)
