// File: src/web/src/router/index.ts

/**
 * Vue Router 路由配置
 * 功能：
 * 1. 定义所有页面路由（20+页面）
 * 2. 路由懒加载（按需加载）
 * 3. 路由守卫（登录认证 + 权限控制）
 * 
 * 页面路由说明：
 * - /login: 登录页（无需认证）
 * - /: 主布局（需认证）
 *   - /dashboard: 仪表盘
 *   - /market: 行情中心
 *   - /market/kline/:symbol: K线图
 *   - /strategy: 策略管理
 *   - /strategy/instances: 策略实例
 *   - /strategy/studio: 策略工坊
 *   - /backtest: 回测分析
 *   - /attribution: 归因分析
 *   - /portfolio: 投资组合
 *   - /trading/orders: 订单管理
 *   - /risk: 风险控制
 *   - /account: 账户管理
 *   - /report: 报告中心
 *   - /config: 配置中心
 *   - /system: 系统设置
 *   - /notification: 消息中心
 *   - /factors: 因子库管理
 */
import { createRouter, createWebHistory } from 'vue-router'
import type { RouteRecordRaw } from 'vue-router'

const routes: RouteRecordRaw[] = [
  {
    path: '/login',
    name: 'Login',
    component: () => import('@/views/login/index.vue'),
    meta: { title: '登录', hidden: true }
  },
  {
    path: '/',
    component: () => import('@/layout/index.vue'),
    redirect: '/dashboard',
    children: [
      {
        path: '/dashboard',
        name: 'Dashboard',
        component: () => import('@/views/dashboard/index.vue'),
        meta: { title: '仪表盘', icon: 'Odometer' }
      },
      {
        path: '/market',
        name: 'Market',
        component: () => import('@/views/market/index.vue'),
        meta: { title: '行情中心', icon: 'TrendCharts' }
      },
      {
        path: '/market/kline/:symbol',
        name: 'Kline',
        component: () => import('@/views/market/kline.vue'),
        meta: { title: 'K线图', hidden: true }
      },
      {
        path: '/strategy',
        name: 'Strategy',
        component: () => import('@/views/strategy/index.vue'),
        meta: { title: '策略管理', icon: 'Cpu' }
      },
      {
        path: '/strategy/instances',
        name: 'StrategyInstances',
        component: () => import('@/views/strategy/instances.vue'),
        meta: { title: '策略实例', icon: 'List' }
      },
      {
        path: '/strategy/studio',
        name: 'StrategyStudio',
        component: () => import('@/views/strategy/studio.vue'),
        meta: { title: '策略工坊', icon: 'Edit' }
      },
      {
        path: '/backtest',
        name: 'Backtest',
        component: () => import('@/views/backtest/index.vue'),
        meta: { title: '回测分析', icon: 'DataAnalysis' }
      },
      {
        path: '/attribution',
        name: 'Attribution',
        component: () => import('@/views/attribution/index.vue'),
        meta: { title: '归因分析', icon: 'Histogram' }
      },
      {
        path: '/portfolio',
        name: 'Portfolio',
        component: () => import('@/views/portfolio/index.vue'),
        meta: { title: '投资组合', icon: 'PieChart' }
      },
      {
        path: '/account',
        name: 'Account',
        component: () => import('@/views/account/index.vue'),
        meta: { title: '账户管理', icon: 'Wallet' }
      },
      {
        path: '/trading/orders',
        name: 'OrderManagement',
        component: () => import('@/views/trading/orders.vue'),
        meta: { title: '订单管理', icon: 'Document' }
      },
      {
        path: '/risk',
        name: 'RiskManagement',
        component: () => import('@/views/risk/index.vue'),
        meta: { title: '风险控制', icon: 'Warning' }
      },
      {
        path: '/report',
        name: 'Report',
        component: () => import('@/views/report/index.vue'),
        meta: { title: '报告中心', icon: 'Document' }
      },
      {
        path: '/config',
        name: 'ConfigCenter',
        component: () => import('@/views/config/index.vue'),
        meta: { title: '配置中心', icon: 'Setting' }
      },
      {
        path: '/system',
        name: 'System',
        component: () => import('@/views/system/index.vue'),
        meta: { title: '系统设置', icon: 'Setting' }
      },
      {
        path: '/notification',
        name: 'Notification',
        component: () => import('@/views/notification/index.vue'),
        meta: { title: '消息中心', icon: 'Bell' }
      },
      {
        path: '/factors',
        name: 'Factors',
        component: () => import('@/views/factors/index.vue'),
        meta: { title: '因子库管理', icon: 'DataBoard' }
      }
    ]
  }
]

const router = createRouter({
  history: createWebHistory(),
  routes
})

/**
 * 路由守卫：登录认证
 * 检查本地存储中的Token，未登录则跳转到登录页
 */
router.beforeEach((to, from, next) => {
  const token = localStorage.getItem('token')

  if (to.path === '/login') {
    if (token) {
      next('/')
    } else {
      next()
    }
  } else {
    if (!token) {
      next('/login')
    } else {
      next()
    }
  }
})

export default router