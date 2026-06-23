// File: src/web/src/router/index.ts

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
      }
    ]
  }
]

const router = createRouter({
  history: createWebHistory(),
  routes
})

// 路由守卫
router.beforeEach((to, from, next) => {
  const token = localStorage.getItem('token')
  
  if (to.path === '/login') {
    // 如果已登录，跳转到首页
    if (token) {
      next('/')
    } else {
      next()
    }
  } else {
    // 未登录，跳转到登录页
    if (!token) {
      next('/login')
    } else {
      next()
    }
  }
})

export default router
