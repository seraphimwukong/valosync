/** 全仓统一 Prettier（单引号、无分号、printWidth 100） */
export default {
  singleQuote: true,
  semi: false,
  printWidth: 100,
  trailingComma: 'es5',
  vueIndentScriptAndStyle: true,
  endOfLine: 'lf',
  overrides: [{ files: '*.json', options: { trailingComma: 'none' } }],
}
