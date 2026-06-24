// File: src/web/src/store/modules/portfolio.ts
/**
 * 投资组合状态管理
 * 功能：组合概览、持仓明细、权益曲线
 */
import { defineStore } from 'pinia'
import { ref } from 'vue'

export interface Position {
  symbol: string
  qty: number
  avg_price: number
  current_price: number
  market_value: number
  unrealized_pnl: number
  pnl_pct: number
}

export interface PortfolioSummary {
  total_equity: number
  cash: number
  market_value: number
  unrealized_pnl: number
  realized_pnl: number
  total_return: number
  positions_count: number
}

export const usePortfolioStore = defineStore('portfolio', () => {
  // 状态
  const summary = ref<PortfolioSummary | null>(null)
  const positions = ref<Position[]>([])
  const equityCurve = ref<Array<{ date: string; value: number }>>([])
  const loading = ref(false)

  // 方法
  function setSummary(data: PortfolioSummary) {
    summary.value = data
  }

  function setPositions(list: Position[]) {
    positions.value = list
  }

  function setEquityCurve(data: Array<{ date: string; value: number }>) {
    equityCurve.value = data
  }

  function updatePosition(symbol: string, data: Partial<Position>) {
    const idx = positions.value.findIndex(p => p.symbol === symbol)
    if (idx !== -1) {
      positions.value[idx] = { ...positions.value[idx], ...data }
    }
  }

  function clear() {
    summary.value = null
    positions.value = []
    equityCurve.value = []
  }

  return {
    summary,
    positions,
    equityCurve,
    loading,
    setSummary,
    setPositions,
    setEquityCurve,
    updatePosition,
    clear
  }
})