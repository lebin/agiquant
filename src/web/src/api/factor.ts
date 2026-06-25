// File: src/web/src/api/factor.ts

/**
 * 因子库管理 API
 * 功能：因子列表、详情、评估、自定义注册
 */
import request from '@/utils/request'

// 获取因子列表
export function getFactorList(params?: {
  category?: 'technical' | 'fundamental' | 'sentiment' | 'custom'
}) {
  return request({
    url: '/v1/factor/list',
    method: 'get',
    params
  })
}

// 获取因子详情
export function getFactorDetail(name: string) {
  return request({
    url: `/v1/factor/${name}`,
    method: 'get'
  })
}

// 注册自定义因子
export function registerFactor(data: {
  name: string
  category: string
  description: string
  formula: string
  params_schema?: Record<string, any>
}) {
  return request({
    url: '/v1/factor/register',
    method: 'post',
    data
  })
}

// 评估因子
export function evaluateFactor(data: {
  factor_name: string
  symbol: string
  start_date: string
  end_date: string
  params?: Record<string, any>
  period?: number
}) {
  return request({
    url: '/v1/factor/evaluate',
    method: 'post',
    data
  })
}

// 获取技术因子列表
export function getTechnicalFactors() {
  return request({
    url: '/v1/factor/builtin/technical',
    method: 'get'
  })
}

// 获取基本面因子列表
export function getFundamentalFactors() {
  return request({
    url: '/v1/factor/builtin/fundamental',
    method: 'get'
  })
}

// 删除自定义因子
export function deleteFactor(name: string) {
  return request({
    url: `/v1/factor/${name}`,
    method: 'delete'
  })
}