// File: src/web/src/api/fee.ts
/**
 * 费用计算 API
 * 功能：计算交易费用和保证金
 */
import request from '@/utils/request'

// 计算交易费用
export function calculateFee(data: {
  symbol: string
  volume: number
  price: number
  direction: 'buy' | 'sell'
}) {
  return request({
    url: '/v1/fee/calculate',
    method: 'post',
    data
  })
}

// 计算保证金
export function calculateMargin(data: {
  symbol: string
  volume: number
  price: number
}) {
  return request({
    url: '/v1/fee/margin/calculate',
    method: 'post',
    data
  })
}