/**
 * Commitlint（angular / conventional）+ cz-git（Commitizen 适配器，`pnpm commit` 交互式提交）
 */
import { readdirSync } from 'node:fs'

const scopes = ['root', 'build', 'ci', 'deps', 'web', 'mobile']
for (const dir of ['packages', 'modules']) {
  scopes.push(
    ...readdirSync(new URL(`./${dir}`, import.meta.url), { withFileTypes: true })
      .filter((d) => d.isDirectory())
      .map((d) => d.name)
  )
}

/** @type {import('cz-git').UserConfig} */
export default {
  extends: ['@commitlint/config-conventional'],
  rules: {
    'type-enum': [
      2,
      'always',
      [
        'feat',
        'fix',
        'docs',
        'style',
        'refactor',
        'perf',
        'test',
        'build',
        'ci',
        'chore',
        'revert',
      ],
    ],
    'scope-enum': [1, 'always', scopes],
    'subject-case': [0],
    'header-max-length': [2, 'always', 100],
  },
  prompt: {
    alias: { fd: 'docs: fix typos' },
    messages: {
      type: '选择提交类型:',
      scope: '选择影响范围（可选）:',
      customScope: '请输入自定义范围:',
      subject: '填写简短描述:\n',
      body: '填写详细描述（可选，用 "|" 换行）:\n',
      breaking: '列举破坏性变更（可选，用 "|" 换行）:\n',
      footerPrefixesSelect: '选择关联 issue 前缀（可选）:',
      customFooterPrefix: '输入自定义 issue 前缀:',
      footer: '列举关联 issue（可选，如 #31, #I3244）:\n',
      confirmCommit: '是否提交或修改 commit ?',
    },
    types: [
      { value: 'feat', name: 'feat:     ✨ 新功能' },
      { value: 'fix', name: 'fix:      🐛 修复缺陷' },
      { value: 'docs', name: 'docs:     📝 文档变更' },
      { value: 'style', name: 'style:    💄 代码格式（不影响功能）' },
      { value: 'refactor', name: 'refactor: ♻️  重构' },
      { value: 'perf', name: 'perf:     ⚡️ 性能优化' },
      { value: 'test', name: 'test:     ✅ 测试相关' },
      { value: 'build', name: 'build:    📦️ 构建/依赖变更' },
      { value: 'ci', name: 'ci:       🎡 CI 配置' },
      { value: 'chore', name: 'chore:    🔨 其他杂项' },
      { value: 'revert', name: 'revert:   ⏪️ 回退' },
    ],
    scopes,
    allowCustomScopes: true,
    allowEmptyScopes: true,
    useEmoji: false,
  },
}
