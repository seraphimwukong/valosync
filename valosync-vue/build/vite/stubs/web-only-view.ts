/** 移动端构建时替换 modules/<m>/views/web/*.vue 的空组件（见 plugins.auto-import.ts stubWebViewsOnMobile） */
import { defineComponent } from 'vue'

export default defineComponent({ name: 'WebOnlyView', render: () => null })
