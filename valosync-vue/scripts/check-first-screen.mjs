#!/usr/bin/env node
/**
 * 首屏卡点：从 dist/.vite/manifest.json 的入口出发，沿「静态 imports」遍历，
 * 首屏 chunk 中不得出现 lowcode-vendor / vendor-echarts / module-report-design
 * 用法：node scripts/check-first-screen.mjs [platform/web/dist]
 */
import { readFileSync, existsSync } from 'node:fs'
import { resolve, dirname } from 'node:path'
import { fileURLToPath } from 'node:url'

const root = resolve(dirname(fileURLToPath(import.meta.url)), '..')
const dist = resolve(root, process.argv[2] ?? 'platform/web/dist')
const FORBIDDEN = ['lowcode-vendor', 'vendor-echarts', 'module-report-design']

const file = resolve(dist, '.vite/manifest.json')
if (!existsSync(file)) {
  console.error(`✖ 找不到 ${file}，请先构建`)
  process.exit(1)
}
const manifest = JSON.parse(readFileSync(file, 'utf8'))
const entries = Object.entries(manifest).filter(([, c]) => c.isEntry)
const seen = new Set()
const walk = (key) => {
  if (seen.has(key)) return
  seen.add(key)
  for (const i of manifest[key]?.imports ?? []) walk(i)
}
entries.forEach(([k]) => walk(k))

const firstScreen = [...seen].map((k) => manifest[k].file)
const bad = firstScreen.filter((f) => FORBIDDEN.some((n) => f.includes(n)))
console.log(`首屏 chunk（${firstScreen.length}）：\n  ${firstScreen.join('\n  ')}`)
if (bad.length) {
  console.error(`✖ 首屏包含禁止的 chunk：${bad.join(', ')}`)
  process.exit(1)
}
console.log(`✔ check:first-screen 通过（不含 ${FORBIDDEN.join(' / ')}）`)
