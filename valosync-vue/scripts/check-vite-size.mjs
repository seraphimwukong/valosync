#!/usr/bin/env node
/** vite 配置文件行数卡点：任何超过 500 行的 vite 配置文件必须继续拆分 */
import { readFileSync, readdirSync, existsSync } from 'node:fs'
import { resolve, dirname, relative } from 'node:path'
import { fileURLToPath } from 'node:url'

const root = resolve(dirname(fileURLToPath(import.meta.url)), '..')
const LIMIT = 500
const files = [
  ...readdirSync(resolve(root, 'build/vite')).map((f) => resolve(root, 'build/vite', f)),
  ...readdirSync(resolve(root, 'platform')).map((p) =>
    resolve(root, 'platform', p, 'vite.config.ts')
  ),
].filter((f) => existsSync(f) && /\.(ts|mjs|js)$/.test(f))

const over = files
  .map((f) => ({ f: relative(root, f), n: readFileSync(f, 'utf8').split('\n').length }))
  .filter((x) => x.n > LIMIT)
if (over.length) {
  console.error(
    `✖ 以下 vite 文件超过 ${LIMIT} 行，请拆分：\n${over.map((x) => `  - ${x.f} (${x.n})`).join('\n')}`
  )
  process.exit(1)
}
console.log(`✔ check:vite-size 通过（${files.length} 个文件均 ≤ ${LIMIT} 行）`)
