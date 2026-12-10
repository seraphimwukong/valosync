import { createViteConfig } from '@valosync/build/vite'

/** Web 端：配置全部由 build/vite 组装（alias / proxy / 插件 / 分包） */
export default createViteConfig({ platform: 'web' })
