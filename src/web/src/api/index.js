/**
 * 文件名: index.js
 * 相对路径: src/web/src/api/index.js
 * 功能: 管理后台API汇总，所有业务接口封装
 * 开源协议: AGPL-3.0
 * 版权与作者: Copyright (c) 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
 * 创建日期: 2026-06-27
 */
import request from './request'

export const getDashboardStats = () => request.get('/admin/dashboard/stats')
export const getDashboardReturns = (days = 30) => request.get('/admin/dashboard/returns', { params: { days } })
export const getDashboardAllocation = () => request.get('/admin/dashboard/allocation')
export const getMarketIndices = () => request.get('/admin/market/indices')
export const getMarketData = (params) => request.get('/admin/market/data', { params })
export const batchTick = (symbols) => request.post('/admin/market/batch-tick', { symbols })
export const getKlineData = (params) => request.get('/admin/kline/data', { params })
export const getTickData = (symbol) => request.get(`/admin/kline/tick/${symbol}`)
export const getStrategyList = (params) => request.get('/admin/strategy/list', { params })
export const strategyAction = (id, action) => request.post(`/admin/strategy/${id}/${action}`)
export const getStrategyPlugins = () => request.get('/admin/strategy/plugins')
export const runBacktest = (data) => request.post('/admin/backtest/run', data)
export const getBacktestTasks = (params) => request.get('/admin/backtest/tasks', { params })
export const runOptimizer = (data) => request.post('/admin/optimizer/run', data)
export const getOptimizerHistory = (params) => request.get('/admin/optimizer/history', { params })
export const getPortfolioSummary = () => request.get('/admin/portfolio/summary')
export const getEquityCurve = (days = 30) => request.get('/admin/portfolio/equity', { params: { days } })
export const getAttribution = (params) => request.get('/admin/attribution/data', { params })
export const getRiskRules = (params) => request.get('/admin/risk/rules', { params })
export const createRiskRule = (data) => request.post('/admin/risk/rules', data)
export const enableRiskRule = (id) => request.post(`/admin/risk/rules/${id}/enable`)
export const disableRiskRule = (id) => request.post(`/admin/risk/rules/${id}/disable`)
export const deleteRiskRule = (id) => request.delete(`/admin/risk/rules/${id}`)
export const getRiskMonitor = () => request.get('/admin/risk/monitor')
export const getCircuitBreakerRules = () => request.get('/admin/risk/circuit-breaker')
export const createCircuitBreaker = (data) => request.post('/admin/risk/circuit-breaker', data)
export const resetCircuitBreaker = (id) => request.post(`/admin/risk/circuit-breaker/${id}/reset`)
export const generateReport = (data) => request.post('/admin/report/generate', data)
export const getReportList = () => request.get('/admin/report/list')
export const getReportSchedules = () => request.get('/admin/report/schedules')
export const createReportSchedule = (data) => request.post('/admin/report/schedule', data)
export const deleteReportSchedule = (id) => request.delete(`/admin/report/schedule/${id}`)
export const getDatasourceList = () => request.get('/admin/datasource/list')
export const checkDatasource = (name) => request.post(`/admin/datasource/${name}/check`)
export const enableDatasource = (name) => request.post(`/admin/datasource/${name}/enable`)
export const disableDatasource = (name) => request.post(`/admin/datasource/${name}/disable`)
export const saveDatasourceConfig = (name, data) => request.put(`/admin/datasource/${name}/config`, data)
export const getDatasourceConfigTemplate = (name) => request.get(`/admin/datasource/${name}/config-template`)
export const getTradingInterfaceList = () => request.get('/admin/trading-interface/list')
export const checkTradingInterface = (name) => request.post(`/admin/trading-interface/${name}/check`)
export const saveTradingInterfaceConfig = (name, data) => request.put(`/admin/trading-interface/${name}/config`, data)
export const getTradingInterfaceConfigTemplate = (name) => request.get(`/admin/trading-interface/${name}/config-template`)
export const getMarketSectors = () => request.get('/admin/market/sectors')
export const getKlineAIAnalysis = (symbol, period = '1d') => request.get(`/admin/market/ai-analysis/${symbol}`, { params: { period } })
export const getFactorList = (params) => request.get('/admin/factor/list', { params })
export const evaluateFactor = (data) => request.post('/admin/factor/evaluate', data)
export const registerFactor = (data) => request.post('/admin/factor/register', data)
export const getThirdPartyList = (params) => request.get('/admin/third-party/list', { params })
export const saveThirdParty = (data) => request.post('/admin/third-party/save', data)
export const deleteThirdParty = (id) => request.delete(`/admin/third-party/${id}`)
export const getAccountList = (params) => request.get('/admin/account/list', { params })
export const getOrderList = (params) => request.get('/admin/order/list', { params })
export const getPositionList = (params) => request.get('/admin/position/list', { params })
export const getNotificationList = (params) => request.get('/admin/notification/list', { params })
export const getAuditList = (params) => request.get('/admin/audit/list', { params })
export const saveCustomStrategy = (data) => request.post('/admin/custom-strategy/save', data)
export const verifyStrategy = (id) => request.post(`/admin/custom-strategy/${id}/verify`)
export const deployStrategy = (id, data) => request.post(`/admin/custom-strategy/${id}/deploy`, data)
export const exportStrategy = (data) => request.post('/admin/export', data)

// 智能品种搜索
export const searchSymbols = (params) => request.get('/symbol-search/search', { params })
export const resolveSymbol = (symbol) => request.get('/symbol-search/resolve', { params: { symbol } })
export const getMainContract = (prodCode) => request.get('/symbol-search/main-contract', { params: { prod_code: prodCode } })
export const getSymbolDataSources = (symbol) => request.get('/symbol-search/data-sources', { params: { symbol } })

// 交易信号
export const getSignalList = (params) => request.get('/admin/trade/signals', { params })
export const approveSignal = (id) => request.post(`/admin/trade/signals/${id}/approve`)
export const rejectSignal = (id) => request.post(`/admin/trade/signals/${id}/reject`)
export const updateSignal = (id, data) => request.put(`/admin/trade/signals/${id}`, data)
export const batchApproveSignals = (ids) => request.post('/admin/trade/signals/batch-approve', { ids })
export const batchRejectSignals = (ids) => request.post('/admin/trade/signals/batch-reject', { ids })

// 交易计划
export const getPlanList = (params) => request.get('/admin/trade/plans', { params })
export const createPlan = (data) => request.post('/admin/trade/plans', data)
export const planAction = (id, action) => request.post(`/admin/trade/plans/${id}/${action}`)
export const getPlanDetail = (id) => request.get(`/admin/trade/plans/${id}`)

// 成交明细
export const getExecutionList = (params) => request.get('/admin/trade/executions', { params })

// 交易模板
export const getTemplateList = (params) => request.get('/admin/trade/templates', { params })
export const createTemplate = (data) => request.post('/admin/trade/templates', data)
export const deleteTemplate = (id) => request.delete(`/admin/trade/templates/${id}`)

// 策略组合
export const getComboList = (params) => request.get('/admin/strategy/combos', { params })
export const createCombo = (data) => request.post('/admin/strategy/combos', data)
export const deleteCombo = (id) => request.delete(`/admin/strategy/combos/${id}`)

// 策略实例
export const getInstanceList = (params) => request.get('/admin/strategy/instances', { params })
export const createInstance = (data) => request.post('/admin/strategy/instances', data)
export const updateInstance = (id, data) => request.put(`/admin/strategy/instances/${id}`, data)
export const deleteInstance = (id) => request.delete(`/admin/strategy/instances/${id}`)

// AI模型管理（Kronos为内嵌预测模型，无需心跳检查）
export const getAIModels = () => request.get('/admin/ai/models/external')
export const createAIModel = (data) => request.post('/admin/ai/models/external', data)
export const deleteAIModel = (id) => request.delete(`/admin/ai/models/external/${id}`)

// 网关优先级配置
export const getGatewayPriorities = (params) => request.get('/admin/gateway/priorities', { params })
export const saveGatewayPriorities = (data) => request.post('/admin/gateway/priorities', data)
export const getGatewayRoutingStatus = () => request.get('/admin/gateway/routing-status')
export const getGatewayDefaultPriorities = (params) => request.get('/admin/gateway/default-priorities', { params })
export const resetGatewayPriorities = (data) => request.post('/admin/gateway/reset-priorities', data)

// 交易接口配置管理
export const getTradingInterfaceConfigs = (params) => request.get('/admin/trading-interface-configs', { params })
export const createTradingInterfaceConfig = (data) => request.post('/admin/trading-interface-configs', data)
export const updateTradingInterfaceConfig = (id, data) => request.put(`/admin/trading-interface-configs/${id}`, data)
export const deleteTradingInterfaceConfig = (id) => request.delete(`/admin/trading-interface-configs/${id}`)
