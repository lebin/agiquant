// File: src/web/src/api/attribution.ts

import request from '@/utils/request'

/**
 * 归因分析 API
 */

// 获取归因分析报告
export function getAttributionReport(params: {
  start_date?: string
  end_date?: string
  strategy_id?: string
}) {
  return request({
    url: '/v1/attribution/report',
    method: 'get',
    params
  })
}

// 按方向归因
export function getAttributionByDirection(params: any) {
  return request({
    url: '/v1/attribution/by_direction',
    method: 'get',
    params
  })
}

// 按信号类型归因
export function getAttributionBySignalType(params: any) {
  return request({
    url: '/v1/attribution/by_signal_type',
    method: 'get',
    params
  })
}

// 按品种归因
export function getAttributionBySymbol(params: any) {
  return request({
    url: '/v1/attribution/by_symbol',
    method: 'get',
    params
  })
}
