/**
 * @valosync/eslint-config —— 全仓共享 flat config（ESLint 10）
 * 插件统一安装在仓库根目录。
 *
 * 规则底线：
 *  - no-console：生产（VITE_APP_ENV=prod / NODE_ENV=production）报错，其余告警
 *  - vue/multi-word-component-names
 *  - @typescript-eslint/no-explicit-any：报错，确需使用时用 eslint-disable-next-line 注释豁免并写明原因
 *  - import-x/no-relative-parent-imports + no-restricted-imports：禁止 ../ 相对父级，跨目录一律用别名
 *  - 禁止深路径 @packages/<pkg>/xxx；packages 禁止反向依赖；platform 只能经 @modules/<m> 入口；mobile 禁用 element-plus
 */
import js from '@eslint/js'
import tseslint from 'typescript-eslint'
import pluginVue from 'eslint-plugin-vue'
import importX from 'eslint-plugin-import-x'
import prettier from 'eslint-config-prettier'
import globals from 'globals'

const isProd = process.env.VITE_APP_ENV === 'prod' || process.env.NODE_ENV === 'production'

const RELATIVE_PARENT = {
  regex: '^\\.\\./',
  message: '禁止 ../ 相对父级导入，跨目录请使用别名（@/ @web @mobile @modules @packages）',
}
const DEEP_PACKAGES = {
  regex: '^@packages/[^/]+/.+',
  message: '禁止深路径导入 packages，请从 @packages/<pkg> 统一出口导入',
}

const restrict = (...patterns) => [
  'error',
  { patterns: [RELATIVE_PARENT, DEEP_PACKAGES, ...patterns] },
]

export default function createConfig(options = {}) {
  const { ignores = [] } = options
  return tseslint.config(
    {
      name: 'valosync/ignores',
      ignores: [
        '**/node_modules/**',
        '**/dist/**',
        '**/.turbo/**',
        '**/unpackage/**',
        '**/*.d.ts',
        '**/stats.html',
        ...ignores,
      ],
    },
    js.configs.recommended,
    ...tseslint.configs.recommended,
    ...pluginVue.configs['flat/recommended'],
    {
      name: 'valosync/base',
      files: ['**/*.{ts,tsx,vue,js,mjs}'],
      plugins: { 'import-x': importX },
      languageOptions: {
        ecmaVersion: 'latest',
        sourceType: 'module',
        globals: {
          ...globals.browser,
          ...globals.es2022,
          uni: 'readonly',
          wx: 'readonly',
          plus: 'readonly',
        },
        parserOptions: { parser: tseslint.parser, extraFileExtensions: ['.vue'] },
      },
      rules: {
        'no-console': [isProd ? 'error' : 'warn', { allow: ['warn', 'error'] }],
        'no-debugger': isProd ? 'error' : 'warn',
        // TS 已做未定义检查；auto-import 的全局 API 由 types/auto-imports.d.ts 声明
        'no-undef': 'off',
        '@typescript-eslint/no-explicit-any': 'error',
        '@typescript-eslint/no-unused-vars': [
          'error',
          { argsIgnorePattern: '^_', varsIgnorePattern: '^_' },
        ],
        '@typescript-eslint/consistent-type-imports': [
          'error',
          { fixStyle: 'inline-type-imports' },
        ],
        'vue/multi-word-component-names': ['error', { ignores: ['App', 'index'] }],
        'vue/require-default-prop': 'off',
        'import-x/no-relative-parent-imports': 'error',
        'no-restricted-imports': restrict(),
      },
    },
    {
      name: 'valosync/packages',
      files: ['packages/**/*.{ts,vue}'],
      rules: {
        'no-restricted-imports': restrict({
          regex: '^(@modules|@web|@mobile|@components|@api)(/|$)|^@/',
          message: 'packages 禁止反向依赖 platform / modules',
        }),
      },
    },
    {
      name: 'valosync/lowcode-render-functions',
      files: ['packages/lowcode-engine/**/*.ts'],
      rules: { 'vue/one-component-per-file': 'off' },
    },
    {
      name: 'valosync/platform',
      files: ['platform/**/*.{ts,vue}'],
      ignores: ['platform/mobile/src/pages/**'],
      rules: {
        'no-restricted-imports': restrict({
          regex: '^@modules/[^/]+/.+',
          message: 'platform 只能经 @modules/<m>（index.ts）引用模块',
        }),
      },
    },
    {
      name: 'valosync/mobile',
      files: ['platform/mobile/**/*.{ts,vue}', 'modules/*/views/mobile/**/*.{ts,vue}'],
      rules: {
        'no-restricted-imports': restrict({
          regex: '^element-plus',
          message: '移动端禁止使用 element-plus',
        }),
        'vue/no-restricted-html-elements': [
          'error',
          { element: ['/^el-/'], message: '移动端禁止使用 el-* 组件' },
        ],
      },
    },
    {
      name: 'valosync/mobile-generated-pages',
      files: ['platform/mobile/src/pages/**/*.vue'],
      rules: { 'vue/multi-word-component-names': 'off' },
    },
    {
      name: 'valosync/node-scripts',
      files: [
        'scripts/**/*.mjs',
        '**/*.config.{ts,mjs,js}',
        'build/**/*.ts',
        'packages/eslint-config/**/*.mjs',
      ],
      languageOptions: { globals: { ...globals.node } },
      rules: { 'no-console': 'off' },
    },
    prettier
  )
}
