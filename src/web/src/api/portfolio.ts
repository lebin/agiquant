// File: src/web/src/api/portfolio.ts

import request from '@/utils/request'

// 获取投资组合列表
export function getPortfolios(params?: any) {
  return request({
    url: '/portfolio',
    method: 'get',
    params
  })
}

// 获取投资组合详情
export function getPortfolio(id: string) {
  return request({
    url: `/portfolio/${id}`,
    method: 'get'
  })
}

// 创建投资组合
export function createPortfolio(data: any) {
  return request({
    url: '/portfolio',
    method: 'post',
    data
  })
}

// 更新投资组合
export function updatePortfolio(id: string, data: any) {
  return request({
    url: `/portfolio/${id}`,
    method: 'put',
    data
  })
}

// 删除投资组合
export function deletePortfolio(id: string) {
  return request({
    url: `/portfolio/${id}`,
    method: 'delete'
  })
}

// 获取投资组合收益曲线
export function getPortfolioReturns(id: string, params?: any) {
  return request({
    url: `/portfolio/${id}/returns`,
    method: 'get',
    params
  })
}
