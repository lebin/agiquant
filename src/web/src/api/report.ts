// File: src/web/src/api/report.ts

import request from '@/utils/request'

/**
 * 报告中心 API
 */

// 生成报告
export function generateReport(data: {
  report_type: string
  start_date?: string
  end_date?: string
  strategy_id?: string
  format?: 'pdf' | 'html' | 'excel'
}) {
  return request({
    url: '/v1/report/generate',
    method: 'post',
    data,
    responseType: 'blob'
  })
}

// 获取报告列表
export function getReportList(params?: {
  page?: number
  page_size?: number
  report_type?: string
}) {
  return request({
    url: '/v1/report/list',
    method: 'get',
    params
  })
}
