// File: src/web/src/store/modules/backtest.ts
/**
 * 回测状态管理
 * 功能：回测任务、回测结果
 */
import { defineStore } from 'pinia'
import { ref } from 'vue'

export interface BacktestTask {
  id: string
  instance_id: number
  symbol: string
  start_date: string
  end_date: string
  status: 'pending' | 'running' | 'completed' | 'failed'
  total_return: number | null
  sharpe_ratio: number | null
  max_drawdown: number | null
  win_rate: number | null
  total_trades: number | null
  created_at: string
}

export interface BacktestResult {
  task_id: string
  status: string
  summary: {
    total_return: number
    annual_return: number
    sharpe_ratio: number
    max_drawdown: number
    win_rate: number
    total_trades: number
  }
  equity_curve: Array<{ date: string; value: number }>
  drawdown_curve: Array<{ date: string; value: number }>
  trades: Array<{
    date: string
    symbol: string
    side: string
    quantity: number
    price: number
    pnl: number
  }>
}

export const useBacktestStore = defineStore('backtest', () => {
  // 状态
  const tasks = ref<BacktestTask[]>([])
  const currentResult = ref<BacktestResult | null>(null)
  const loading = ref(false)
  const running = ref(false)
  const total = ref(0)

  // 方法
  function setTasks(list: BacktestTask[]) {
    tasks.value = list
  }

  function setResult(result: BacktestResult) {
    currentResult.value = result
  }

  function updateTaskStatus(id: string, status: string) {
    const idx = tasks.value.findIndex(t => t.id === id)
    if (idx !== -1) {
      tasks.value[idx].status = status as any
    }
  }

  function setTotal(count: number) {
    total.value = count
  }

  function setRunning(status: boolean) {
    running.value = status
  }

  function clear() {
    tasks.value = []
    currentResult.value = null
  }

  return {
    tasks,
    currentResult,
    loading,
    running,
    total,
    setTasks,
    setResult,
    updateTaskStatus,
    setTotal,
    setRunning,
    clear
  }
})