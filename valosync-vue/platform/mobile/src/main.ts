import { createSSRApp } from 'vue'
import { createPinia } from 'pinia'
import App from '@/App.vue'
import { i18n } from '@/i18n'
import { setupMobileHttp } from '@/utils/http'

export function createApp() {
  const app = createSSRApp(App)
  app.use(createPinia())
  setupMobileHttp()
  app.use(i18n)
  return { app }
}
