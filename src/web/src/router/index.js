/**
 * 文件名: index.js
 * 相对路径: src/web/src/router/index.js
 * 功能: 路由配置，22个页面路由+登录守卫
 * 开源协议: AGPL-3.0
 * 版权与作者: Copyright (c) 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
 * 创建日期: 2026-06-27
 */
import { createRouter, createWebHistory } from 'vue-router'
import { useAuthStore } from '../stores/auth'

const routes = [
  {
    path: '/login',
    name: 'Login',
    component: () => import('../views/login/index.vue'),
    meta: { public: true }
  },
  {
    path: '/',
    component: () => import('../layouts/AdminLayout.vue'),
    redirect: '/dashboard',
    children: [
      { path: 'dashboard', name: 'Dashboard', component: () => import('../views/dashboard/index.vue'), meta: { title: '仪表盘' } },
      { path: 'market', name: 'Market', component: () => import('../views/market/index.vue'), meta: { title: '行情中心' } },
      { path: 'kline/:symbol?', name: 'Kline', component: () => import('../views/kline/index.vue'), meta: { title: 'K线图' } },
      { path: 'strategy', name: 'Strategy', component: () => import('../views/strategy/index.vue'), meta: { title: '策略管理' } },
      { path: 'studio', name: 'Studio', component: () => import('../views/strategy/studio.vue'), meta: { title: '策略工坊' } },
      { path: 'export', name: 'Export', component: () => import('../views/strategy/export.vue'), meta: { title: '策略导出' } },
      { path: 'backtest', name: 'Backtest', component: () => import('../views/backtest/index.vue'), meta: { title: '回测分析' } },
      { path: 'optimizer', name: 'Optimizer', component: () => import('../views/optimizer/index.vue'), meta: { title: '参数优化' } },
      { path: 'portfolio', name: 'Portfolio', component: () => import('../views/portfolio/index.vue'), meta: { title: '投资组合' } },
      { path: 'attribution', name: 'Attribution', component: () => import('../views/portfolio/attribution.vue'), meta: { title: '归因分析' } },
      { path: 'risk', name: 'Risk', component: () => import('../views/risk/index.vue'), meta: { title: '风险控制' } },
      { path: 'circuit-breaker', name: 'CircuitBreaker', component: () => import('../views/risk/circuit-breaker.vue'), meta: { title: '熔断管理' } },
      { path: 'report', name: 'Report', component: () => import('../views/report/index.vue'), meta: { title: '报告中心' } },
      { path: 'config', name: 'Config', component: () => import('../views/config/index.vue'), meta: { title: '配置中心' } },
      { path: 'datasource', name: 'Datasource', component: () => import('../views/config/datasource.vue'), meta: { title: '数据源管理' } },
      { path: 'factors', name: 'Factors', component: () => import('../views/config/factors.vue'), meta: { title: '因子库' } },
      { path: 'third-party', name: 'ThirdParty', component: () => import('../views/config/third-party.vue'), meta: { title: '第三方配置' } },
      { path: 'account', name: 'Account', component: () => import('../views/system/account.vue'), meta: { title: '账户管理' } },
      { path: 'order', name: 'Order', component: () => import('../views/system/order.vue'), meta: { title: '订单管理' } },
      { path: 'position', name: 'Position', component: () => import('../views/system/position.vue'), meta: { title: '持仓管理' } },
      { path: 'audit', name: 'Audit', component: () => import('../views/system/audit.vue'), meta: { title: '审计日志' } },
    ]
  }
]

const router = createRouter({
  history: createWebHistory(),
  routes
})

router.beforeEach((to, from, next) => {
  if (to.meta.public) return next()
  const auth = useAuthStore()
  if (!auth.isLoggedIn()) return next('/login')
  next()
})

export default router
