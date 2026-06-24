// File: src/web/src/main.ts

/**
 * AgiQuant Web 应用入口
 * 功能：
 * 1. 创建Vue应用实例
 * 2. 注册Element Plus组件库
 * 3. 注册Pinia状态管理
 * 4. 注册Vue Router路由
 * 5. 注册全局组件和指令
 */
import { createApp } from 'vue'
import { createPinia } from 'pinia'
import ElementPlus from 'element-plus'
import 'element-plus/dist/index.css'
import zhCn from 'element-plus/es/locale/lang/zh-cn'
import * as ElementPlusIconsVue from '@element-plus/icons-vue'
import App from './App.vue'
import router from './router'
import 'uno.css'
import './assets/styles/index.scss'

const app = createApp(App)
const pinia = createPinia()

// 注册Element Plus图标
for (const [key, component] of Object.entries(ElementPlusIconsVue)) {
  app.component(key, component)
}

app.use(pinia)
app.use(router)
app.use(ElementPlus, {
  locale: zhCn,
})

app.mount('#app')