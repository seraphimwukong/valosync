#!/usr/bin/env node
/**
 * 环境变量完整性 + 密钥泄露检查（CI 卡点）
 *
 * 1. 校验 .env / .env.dev / .env.stag / .env.prod 均包含 §4.2 全量 key，且 VITE_APP_ENV 与文件名一致
 *    - 指定 --mode=<dev|stag|prod> 或 VITE_APP_ENV 时只校验 .env + 对应文件
 * 2. 校验 git 中（已跟踪 + 未忽略的新文件）不存在 .env*.local / *secret* / *.pem / *.key
 * 3. 校验 VITE_API_SIGN_SECRET 不出现在任何 .env* 文件中（只能来自 CI 注入的 process.env）
 * 4. stag/prod 且 CI=true 时，要求 process.env.VITE_API_SIGN_SECRET 已注入
 * 5. engines：node >= 24、pnpm >= 12
 * 失败非零退出。
 */
import { readFileSync, existsSync, readdirSync } from 'node:fs'
import { execSync } from 'node:child_process'
import { resolve, dirname } from 'node:path'
import { fileURLToPath } from 'node:url'
import { checkEngines } from './check-engines.mjs'

const root = resolve(dirname(fileURLToPath(import.meta.url)), '..')

export const REQUIRED_KEYS = [
  'VITE_APP_ENV',
  'VITE_APP_TITLE',
  'VITE_APP_PORT',
  'VITE_API_BASE_URL',
  'VITE_API_TIMEOUT',
  'VITE_API_SIGN_ENABLED',
  'VITE_API_SIGN_SECRET_ID',
  'VITE_APP_ENCRYPT_STORAGE',
  'VITE_BUILD_SOURCEMAP',
  'VITE_BUILD_DROP_CONSOLE',
  'VITE_I18N_FALLBACK',
]
const MODES = ['dev', 'stag', 'prod']
const FORBIDDEN_FILE = [/(^|\/)\.env(\..+)?\.local$/, /secret/i, /\.pem$/, /\.key$/, /\.p12$/]
const ALLOWED_FILE = [/^scripts\/check-env\.mjs$/]

const errors = []
const warns = []

function parseEnv(file) {
  const out = {}
  for (const line of readFileSync(file, 'utf8').split(/\r?\n/)) {
    const m = line.match(/^\s*([A-Z0-9_]+)\s*=\s*(.*)\s*$/)
    if (m) out[m[1]] = m[2]
  }
  return out
}

// ---- 1. 全量 key ----
const argMode = process.argv.find((a) => a.startsWith('--mode='))?.split('=')[1]
const mode = argMode ?? process.env.VITE_APP_ENV
if (mode && !MODES.includes(mode))
  errors.push(`未知 VITE_APP_ENV=${mode}，可选：${MODES.join('/')}`)
const targets =
  mode && MODES.includes(mode)
    ? ['.env', `.env.${mode}`]
    : ['.env', ...MODES.map((m) => `.env.${m}`)]

for (const name of targets) {
  const file = resolve(root, name)
  if (!existsSync(file)) {
    errors.push(`缺少环境文件 ${name}`)
    continue
  }
  const env = parseEnv(file)
  const missing = REQUIRED_KEYS.filter((k) => !(k in env) || env[k] === '')
  if (missing.length) errors.push(`${name} 缺少 key：${missing.join(', ')}`)
  const expect = name === '.env' ? 'dev' : name.slice(5)
  if (env.VITE_APP_ENV && env.VITE_APP_ENV !== expect)
    errors.push(`${name} 中 VITE_APP_ENV=${env.VITE_APP_ENV}，应为 ${expect}`)
  if (env.VITE_APP_PORT && !/^\d+$/.test(env.VITE_APP_PORT))
    errors.push(`${name} VITE_APP_PORT 不是数字`)
  if (env.VITE_API_TIMEOUT && !/^\d+$/.test(env.VITE_API_TIMEOUT))
    errors.push(`${name} VITE_API_TIMEOUT 不是数字`)
  if (expect === 'prod') {
    if (env.VITE_BUILD_SOURCEMAP !== 'false')
      errors.push('.env.prod 必须 VITE_BUILD_SOURCEMAP=false')
    if (env.VITE_BUILD_DROP_CONSOLE !== 'true')
      errors.push('.env.prod 必须 VITE_BUILD_DROP_CONSOLE=true')
  }
}

// ---- 3. 明文 secret ----
for (const name of readdirSync(root).filter((f) => f.startsWith('.env'))) {
  const env = parseEnv(resolve(root, name))
  if ('VITE_API_SIGN_SECRET' in env)
    errors.push(`${name} 中出现 VITE_API_SIGN_SECRET 明文，只允许由 CI Secrets 注入 process.env`)
}

// ---- 2. 误提交文件 ----
function gitFiles() {
  try {
    const run = (c) => execSync(c, { cwd: root, stdio: ['ignore', 'pipe', 'ignore'] }).toString()
    return [
      ...run('git ls-files').split('\n'),
      ...run('git ls-files --others --exclude-standard').split('\n'),
    ].filter(Boolean)
  } catch {
    warns.push('非 git 仓库，跳过误提交文件检查')
    return []
  }
}
for (const f of gitFiles()) {
  if (ALLOWED_FILE.some((r) => r.test(f))) continue
  if (FORBIDDEN_FILE.some((r) => r.test(f))) errors.push(`禁止提交的敏感文件：${f}`)
}

// ---- 4. CI 注入 ----
if (
  process.env.CI === 'true' &&
  (mode === 'stag' || mode === 'prod') &&
  !process.env.VITE_API_SIGN_SECRET
) {
  errors.push(`CI 构建 ${mode} 需通过 Secrets 注入 VITE_API_SIGN_SECRET`)
}

// ---- 5. engines ----
errors.push(...checkEngines().errors)

for (const w of warns) console.warn(`⚠ ${w}`)
if (errors.length) {
  console.error(`\n✖ check:env 失败（${errors.length}）：\n  - ${errors.join('\n  - ')}\n`)
  process.exit(1)
}
console.log(`✔ check:env 通过：${targets.join(', ')}（${REQUIRED_KEYS.length} keys）`)
