// File: src/uni_app/project/api/index.js
import request from '../utils/request'

export default {
    // ==================== 投资组合 ====================
    getPortfolioSummary() {
        return request.get('/portfolio/summary')
    },
    getEquityCurve(days = 30) {
        return request.get('/portfolio/equity', { days })
    },
    getPositions() {
        return request.get('/portfolio/positions')
    },
    getTrades(limit = 50) {
        return request.get('/portfolio/trades', { limit })
    },

    // ==================== 策略管理 ====================
    getStrategies() {
        return request.get('/strategy/list')
    },
    startStrategy(id) {
        return request.post(`/strategy/${id}/start`)
    },
    stopStrategy(id) {
        return request.post(`/strategy/${id}/stop`)
    },
    getStrategyParams(id, mode = 'sim') {
        return request.get(`/strategy/${id}/params`, { mode })
    },

    // ==================== 配置管理 ====================
    getDataSources() {
        return request.get('/config/sources')
    },
    getDataSource(symbol) {
        return request.get(`/config/data_source/${symbol}`)
    },
    setDataSource(symbol, sourceName) {
        return request.post(`/config/data_source/${symbol}`, { source_name: sourceName })
    },

    // ==================== 账户管理 ====================
    getAccounts() {
        return request.get('/accounts')
    },
    createAccount(data) {
        return request.post('/accounts', data)
    },
    deleteAccount(id) {
        return request.delete(`/accounts/${id}`)
    },

    // ==================== 回测 ====================
    runBacktest(data) {
        return request.post('/backtest/run', data)
    },
    compareBacktest(data) {
        return request.post('/backtest/compare', data)
    },

    // ==================== 优化 ====================
    runOptimization(data) {
        return request.post('/optimizer/run', data)
    },

    // ==================== 归因分析 ====================
    getAttributionReport(params) {
        return request.get('/attribution/report', params)
    },
    getAttributionBySymbol(params) {
        return request.get('/attribution/by_symbol', params)
    }
}