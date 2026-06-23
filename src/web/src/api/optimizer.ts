// File: src/web/src/api/optimizer.ts

import request from '@/utils/request'

/**
 * 参数优化 API
 */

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
