// File: src/web/src/api/optimizer.ts
/**
 * 参数优化 API
 * 功能：策略参数优化和组合优化
 */
import request from '@/utils/request'

// 运行参数优化
export function runOptimizer(data: {
  strategy_id: string
  param_ranges: Record<string, any[]>
  optimization_target?: string
}) {
  return request({
    url: '/v1/optimizer/run',
    method: 'post',
    data
  })
}

// 获取优化历史
export function getOptimizerHistory(params?: {
  strategy_id?: string
  limit?: number
}) {
  return request({
    url: '/v1/optimizer/history',
    method: 'get',
    params
  })
}

// 组合优化
export function optimizePortfolio(data: {
  symbols: string[]
  start_date: string
  end_date: string
  method: 'max_sharpe' | 'min_volatility' | 'max_return'
}) {
  return request({
    url: '/v1/optimizer/portfolio',
    method: 'post',
    data
  })
}