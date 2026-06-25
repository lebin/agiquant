// File: src/web/src/api/export.ts

/**
 * 策略导出 API
 * 功能：导出策略为JSON/Backtrader/vnpy/miniQMT格式
 */
import request from '@/utils/request'

// 导出策略（单条）
export function exportStrategy(data: {
  strategy_id: string
  format: 'json' | 'backtrader' | 'vnpy' | 'miniqmt'
  include_code?: boolean
  include_params?: boolean
}) {
  return request({
    url: '/v1/export/strategy',
    method: 'post',
    data
  })
}

// 批量导出策略
export function batchExport(strategy_ids: string[], format: string = 'json') {
  return request({
    url: '/v1/export/batch',
    method: 'post',
    params: { format },
    data: strategy_ids,
    responseType: 'blob'
  })
}

// 导出策略描述（JSON）
export function exportStrategyDescription(data: {
  strategy_id: string
}) {
  return request({
    url: '/v1/export/description',
    method: 'post',
    data
  })
}

// 导入策略（JSON → 系统）
export function importStrategy(data: {
  file: File
}) {
  const formData = new FormData()
  formData.append('file', data.file)
  return request({
    url: '/v1/export/import',
    method: 'post',
    data: formData,
    headers: {
      'Content-Type': 'multipart/form-data'
    }
  })
}