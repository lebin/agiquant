// File: src/uni_app/project/store/modules/portfolio.js
import api from '@/api'

const portfolio = {
    namespaced: true,
    state: {
        summary: {},
        equityCurve: [],
        positions: [],
        trades: []
    },
    mutations: {
        SET_SUMMARY(state, data) {
            state.summary = data
        },
        SET_EQUITY_CURVE(state, data) {
            state.equityCurve = data
        },
        SET_POSITIONS(state, data) {
            state.positions = data
        },
        SET_TRADES(state, data) {
            state.trades = data
        }
    },
    actions: {
        async loadSummary({ commit }) {
            const data = await api.getPortfolioSummary()
            commit('SET_SUMMARY', data)
        },
        async loadEquityCurve({ commit }, days = 30) {
            const data = await api.getEquityCurve(days)
            commit('SET_EQUITY_CURVE', data)
        },
        async loadPositions({ commit }) {
            const data = await api.getPositions()
            commit('SET_POSITIONS', data)
        },
        async loadTrades({ commit }, limit = 50) {
            const data = await api.getTrades(limit)
            commit('SET_TRADES', data)
        }
    }
}

export default portfolio