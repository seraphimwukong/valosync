import uniPlugin from '@dcloudio/vite-plugin-uni'
import { createViteConfig } from '@valosync/build/vite'

// @dcloudio/vite-plugin-uni 为 CJS 包，兼容 default 互操作
const uni = ((uniPlugin as unknown as { default?: typeof uniPlugin }).default ??
  uniPlugin) as typeof uniPlugin

/** Mobile 端：配置由 build/vite 组装，额外挂载 uni 插件；dev 端口 = VITE_APP_PORT + 10，避免与 web 冲突 */
export default createViteConfig({ platform: 'mobile', plugins: [uni()], portOffset: 10 })
