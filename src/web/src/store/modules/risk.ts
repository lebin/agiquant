// File: src/web/src/store/modules/risk.ts
/**
 * 风险控制状态管理
 * 功能：风控规则、熔断状态、监控数据
 */
import { defineStore } from 'pinia'
import { ref } from 'vue'

export interface RiskRule {
  id: number
  name: string
  rule_type: string
  parameters: Record<string, any>
  is_active: boolean
  priority: number
  description: string
  version: number
  created_at: string
  updated_at: string
}

export interface RiskMonitor {
  total_positions: number
  total_exposure: number
  daily_pnl: number
  alerts: Array<{
    id: string
    level: 'info' | 'warning' | 'danger'
    message: string
    timestamp: string
  }>
}

export const useRiskStore = defineStore('risk', () => {
  // 状态
  const rules = ref<RiskRule[]>([])
  const monitor = ref<RiskMonitor | null>(null)
  const loading = ref(false)
  const total = ref(0)

  // 方法
  function setRules(list: RiskRule[]) {
    rules.value = list
  }

  function updateRuleStatus(id: number, isActive: boolean) {
    const idx = rules.value.findIndex(r => r.id === id)
    if (idx !== -1) {
      rules.value[idx].is_active = isActive
    }
  }

  function setMonitor(data: RiskMonitor) {
    monitor.value = data
  }

  function addAlert(alert: RiskMonitor['alerts'][0]) {
    if (monitor.value) {
      monitor.value.alerts.unshift(alert)
    }
  }

  function setTotal(count: number) {
    total.value = count
  }

  function clear() {
    rules.value = []
    monitor.value = null
  }

  return {
    rules,
    monitor,
    loading,
    total,
    setRules,
    updateRuleStatus,
    setMonitor,
    addAlert,
    setTotal,
    clear
  }
})