#!/usr/bin/env node
/**
 * 版本门禁：node >= 24、pnpm >= 12（postinstall 与 check:env 共用）
 * 仅使用 Node 内置模块，安装依赖前也能运行。
 */
import { execSync } from 'node:child_process'

const MIN = { node: 24, pnpm: 12 }

function pnpmVersion() {
  const ua = process.env.npm_config_user_agent ?? ''
  const m = ua.match(/pnpm\/(\d+)\.(\d+)\.(\d+)/)
  if (m) return m.slice(1).join('.')
  try {
    return execSync('pnpm -v', { stdio: ['ignore', 'pipe', 'ignore'] })
      .toString()
      .trim()
  } catch {
    return ''
  }
}

export function checkEngines() {
  const errors = []
  const nodeMajor = Number(process.versions.node.split('.')[0])
  if (nodeMajor < MIN.node)
    errors.push(`Node ${process.versions.node} < ${MIN.node}，请执行 nvm use（见 .nvmrc）`)
  const pv = pnpmVersion()
  const ua = process.env.npm_config_user_agent ?? ''
  if (ua && !ua.startsWith('pnpm/'))
    errors.push(`请使用 pnpm 安装依赖（当前：${ua.split(' ')[0]}）`)
  if (pv && Number(pv.split('.')[0]) < MIN.pnpm)
    errors.push(
      `pnpm ${pv} < ${MIN.pnpm}，请执行 corepack enable && corepack prepare pnpm@latest --activate`
    )
  return { errors, node: process.versions.node, pnpm: pv }
}

if (import.meta.url === `file://${process.argv[1]}`) {
  const { errors, node, pnpm } = checkEngines()
  if (errors.length) {
    console.error(`\n✖ 版本检查失败：\n  - ${errors.join('\n  - ')}\n`)
    process.exit(1)
  }
  console.log(`✔ engines ok (node ${node}, pnpm ${pnpm})`)
}
