// File: src/web/src/api/risk.ts

import request from '@/utils/request'

/**
 * 风险控制 API
 */

// 创建风控规则
export function createRiskRule(data: any) {
  return request({
    url: '/v1/risk/rules',
    method: 'post',
    data
  })
}

// 获取风控规则列表
export function getRiskRules(page = 1, page_size = 20) {
  return request({
    url: '/v1/risk/rules',
    method: 'get',
    params: { page, page_size }
  })
}

// 更新风控规则
export function updateRiskRule(id: string, data: any) {
  return request({
    url: `/v1/risk/rules/${id}`,
    method: 'put',
    data
  })
}

// 删除风控规则
export function deleteRiskRule(id: string) {
  return request({
    url: `/v1/risk/rules/${id}`,
    method: 'delete'
  })
}

// 启用风控规则
export function enableRiskRule(id: string) {
  return request({
    url: `/v1/risk/rules/${id}/enable`,
    method: 'post'
  })
}

// 禁用风控规则
export function disableRiskRule(id: string) {
  return request({
    url: `/v1/risk/rules/${id}/disable`,
    method: 'post'
  })
}

// 订单风控检查
export function checkOrderRisk(order_id: number) {
  return request({
    url: `/v1/risk/check/${order_id}`,
    method: 'post'
  })
}

// 获取风险监控面板
export function getRiskMonitor() {
  return request({
    url: '/v1/risk/monitor',
    method: 'get'
  })
}
