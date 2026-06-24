// File: src/web/src/store/modules/strategy.ts
/**
 * 策略状态管理
 * 功能：策略列表、策略实例、策略状态
 */
import { defineStore } from 'pinia'
import { ref } from 'vue'

export interface Strategy {
  id: string
  name: string
  category: string
  description: string
  status: 'running' | 'stopped' | 'paused'
  signal_count: number
  win_rate: number | null
  total_return: number | null
}

export interface StrategyInstance {
  id: number
  name: string
  strategy_code: string
  symbols: string[]
  parameters: Record<string, any>
  initial_capital: number
  status: 'active' | 'inactive'
  description: string
  created_at: string
  updated_at: string
}

export const useStrategyStore = defineStore('strategy', () => {
  // 状态
  const strategies = ref<Strategy[]>([])
  const instances = ref<StrategyInstance[]>([])
  const currentStrategy = ref<Strategy | null>(null)
  const currentInstance = ref<StrategyInstance | null>(null)
  const loading = ref(false)
  const total = ref(0)

  // 方法
  function setStrategies(list: Strategy[]) {
    strategies.value = list
  }

  function setInstances(list: StrategyInstance[]) {
    instances.value = list
  }

  function updateStrategyStatus(id: string, status: string) {
    const idx = strategies.value.findIndex(s => s.id === id)
    if (idx !== -1) {
      strategies.value[idx].status = status as any
    }
  }

  function updateInstanceStatus(id: number, status: 'active' | 'inactive') {
    const idx = instances.value.findIndex(s => s.id === id)
    if (idx !== -1) {
      instances.value[idx].status = status
    }
  }

  function setTotal(count: number) {
    total.value = count
  }

  function clear() {
    strategies.value = []
    instances.value = []
    currentStrategy.value = null
    currentInstance.value = null
  }

  return {
    strategies,
    instances,
    currentStrategy,
    currentInstance,
    loading,
    total,
    setStrategies,
    setInstances,
    updateStrategyStatus,
    updateInstanceStatus,
    setTotal,
    clear
  }
})