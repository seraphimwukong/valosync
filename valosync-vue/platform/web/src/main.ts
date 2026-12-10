import { createApp } from 'vue'
import { createPinia } from 'pinia'
import 'element-plus/theme-chalk/dark/css-vars.css'
import App from '@/App.vue'
import { router } from '@/router'
import { i18n } from '@/i18n'
import { setupWebHttp } from '@/api/http'
import '@/styles/index.css'

const app = createApp(App)
app.use(createPinia())
setupWebHttp()
app.use(i18n)
app.use(router)
app.mount('#app')
