// File: src/web/src/store/index.ts

/**
 * Pinia 状态管理配置
 * 统一管理应用状态，模块化设计
 * 
 * 注意：Pinia 实例在 main.ts 中通过 createPinia() 创建并注册，
 * 此处仅作为 store 模块的统一导出入口，不再重复创建实例。
 */
export { useUserStore } from './modules/user'
export { useMarketStore } from './modules/market'
export { useStrategyStore } from './modules/strategy'
export { useBacktestStore } from './modules/backtest'
export { usePortfolioStore } from './modules/portfolio'
export { useOrderStore } from './modules/order'
export { useRiskStore } from './modules/risk'
export { useAccountStore } from './modules/account'
export { useWatchlistStore } from './modules/watchlist'
export { useNotificationStore } from './modules/notification'