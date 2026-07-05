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
      // ==================== 仪表盘 ====================
      { path: 'dashboard', name: 'Dashboard', component: () => import('../views/dashboard/index.vue'), meta: { title: '仪表盘' } },

      // ==================== 行情中心 ====================
      { path: 'market', name: 'Market', component: () => import('../views/market/index.vue'), meta: { title: '行情总览' } },
      { path: 'kline/:symbol?', name: 'Kline', component: () => import('../views/kline/index.vue'), meta: { title: 'K线图表' } },
      { path: 'ai-analysis', name: 'AiAnalysis', component: () => import('../views/market/ai-analysis.vue'), meta: { title: 'AI分析' } },
      { path: 'ai-predict', name: 'AiPredict', component: () => import('../views/market/ai-predict.vue'), meta: { title: 'AI预测' } },

      // ==================== 策略管理 ====================
      { path: 'strategy', name: 'Strategy', component: () => import('../views/strategy/index.vue'), meta: { title: '策略模板' } },
      { path: 'strategy-instance', name: 'StrategyInstance', component: () => import('../views/strategy/instance.vue'), meta: { title: '策略实例' } },
      { path: 'strategy-combo', name: 'StrategyCombo', component: () => import('../views/strategy/combo.vue'), meta: { title: '策略组合' } },
      { path: 'backtest', name: 'Backtest', component: () => import('../views/backtest/index.vue'), meta: { title: '回测分析' } },
      { path: 'optimizer', name: 'Optimizer', component: () => import('../views/optimizer/index.vue'), meta: { title: '参数优化' } },
      { path: 'simulation', name: 'Simulation', component: () => import('../views/strategy/simulation.vue'), meta: { title: '仿真验证' } },

      // ==================== 交易执行 ====================
      { path: 'trade-plan', name: 'TradePlan', component: () => import('../views/trade/plan.vue'), meta: { title: '交易计划' } },
      { path: 'trade-signal', name: 'TradeSignal', component: () => import('../views/trade/signal.vue'), meta: { title: '交易信号' } },
      { path: 'account', name: 'Account', component: () => import('../views/system/account.vue'), meta: { title: '账户管理' } },
      { path: 'position', name: 'Position', component: () => import('../views/system/position.vue'), meta: { title: '持仓管理' } },
      { path: 'order', name: 'Order', component: () => import('../views/system/order.vue'), meta: { title: '订单管理' } },
      { path: 'trade-detail', name: 'TradeDetail', component: () => import('../views/trade/detail.vue'), meta: { title: '成交明细' } },
      { path: 'trade-template', name: 'TradeTemplate', component: () => import('../views/trade/template.vue'), meta: { title: '交易模板' } },

      // ==================== 风控中心 ====================
      { path: 'risk-dashboard', name: 'RiskDashboard', component: () => import('../views/risk/dashboard.vue'), meta: { title: '风控仪表盘' } },
      { path: 'risk', name: 'Risk', component: () => import('../views/risk/index.vue'), meta: { title: '风控规则' } },
      { path: 'risk-circuit-breaker', name: 'RiskCircuitBreaker', component: () => import('../views/risk/circuit-breaker.vue'), meta: { title: '熔断管理' } },
      { path: 'risk-withdrawal', name: 'RiskWithdrawal', component: () => import('../views/risk/withdrawal.vue'), meta: { title: '提现管理' } },
      { path: 'risk/stop-loss', name: 'RiskStopLoss', component: () => import('../views/risk/stop-loss.vue'), meta: { title: '止损监控' } },
      { path: 'risk/sector', name: 'RiskSector', component: () => import('../views/risk/sector.vue'), meta: { title: '板块敞口' } },
      { path: 'risk/extreme', name: 'RiskExtreme', component: () => import('../views/risk/extreme.vue'), meta: { title: '极端事件' } },

      // ==================== 绩效分析 ====================
      { path: 'report-account', name: 'ReportAccount', component: () => import('../views/report/account.vue'), meta: { title: '账户绩效' } },
      { path: 'report-plan', name: 'ReportPlan', component: () => import('../views/report/plan.vue'), meta: { title: '计划绩效' } },
      { path: 'report-trades', name: 'ReportTrades', component: () => import('../views/report/trades.vue'), meta: { title: '成交分析' } },
      { path: 'report-attribution', name: 'ReportAttribution', component: () => import('../views/portfolio/attribution.vue'), meta: { title: '归因分析' } },
      { path: 'report-radar', name: 'ReportRadar', component: () => import('../views/report/radar.vue'), meta: { title: '雷达图' } },
      { path: 'report-monthly', name: 'ReportMonthly', component: () => import('../views/report/monthly.vue'), meta: { title: '月度报告' } },

      // ==================== 系统配置 ====================
      { path: 'datasource', name: 'Datasource', component: () => import('../views/config/datasource.vue'), meta: { title: '数据源管理' } },
      { path: 'trading-interface', name: 'TradingInterface', component: () => import('../views/config/trading-interface.vue'), meta: { title: '交易接口' } },
      { path: 'third-party', name: 'ThirdParty', component: () => import('../views/config/third-party.vue'), meta: { title: '第三方凭证' } },
      { path: 'factors', name: 'Factors', component: () => import('../views/config/factors.vue'), meta: { title: '因子库' } },
      { path: 'ai-models', name: 'AiModels', component: () => import('../views/config/ai-models.vue'), meta: { title: 'AI模型' } },
      { path: 'config/params', name: 'ConfigParams', component: () => import('../views/config/params.vue'), meta: { title: '系统参数' } },

      // ==================== 系统管理 ====================
      { path: 'user', name: 'User', component: () => import('../views/system/user.vue'), meta: { title: '用户管理' } },
      { path: 'role', name: 'Role', component: () => import('../views/system/role.vue'), meta: { title: '角色权限' } },
      { path: 'audit', name: 'Audit', component: () => import('../views/system/audit.vue'), meta: { title: '审计日志' } },
      { path: 'notification', name: 'Notification', component: () => import('../views/monitor/notification.vue'), meta: { title: '消息中心' } },
      { path: 'strategy-monitor', name: 'StrategyMonitor', component: () => import('../views/monitor/strategy.vue'), meta: { title: '策略监控' } },
      { path: 'fund-monitor', name: 'FundMonitor', component: () => import('../views/monitor/fund.vue'), meta: { title: '资金监控' } },
      { path: 'api-monitor', name: 'ApiMonitor', component: () => import('../views/monitor/api.vue'), meta: { title: '接口监控' } },
      { path: 'sys-monitor', name: 'SysMonitor', component: () => import('../views/monitor/system.vue'), meta: { title: '系统监控' } },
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
