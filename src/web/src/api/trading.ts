// File: src/web/src/api/trading.ts

import request from '@/utils/request'

/**
 * 订单管理 API
 */

// 创建订单
export function createOrder(data: any) {
  return request({
    url: '/api/v1/orders',
    method: 'post',
    data
  })
}

// 获取订单列表
export function getOrderList(page = 1, page_size = 20, account_id?: number, status?: string) {
  const params: any = { page, page_size }
  if (account_id) params.account_id = account_id
  if (status) params.status = status
  
  return request({
    url: '/api/v1/orders',
    method: 'get',
    params
  })
}

// 获取订单详情
export function getOrderDetail(id: number) {
  return request({
    url: `/api/v1/orders/${id}`,
    method: 'get'
  })
}

// 撤销订单
export function cancelOrder(id: number) {
  return request({
    url: `/api/v1/orders/${id}/cancel`,
    method: 'post'
  })
}
