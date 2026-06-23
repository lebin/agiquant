// File: src/web/src/api/symbol.ts

import request from '@/utils/request'

/**
 * 行情/品种管理 API
 */

// 获取品种列表
export function getSymbolList(params?: any) {
  return request({
    url: '/v1/symbol/list',
    method: 'get',
    params
  })
}

// 搜索品种
export function searchSymbol(keyword: string, limit?: number) {
  return request({
    url: '/v1/symbol/search',
    method: 'get',
    params: { keyword, limit }
  })
}

// 解析品种代码
export function parseSymbol(symbol: string) {
  return request({
    url: `/v1/symbol/parse/${symbol}`,
    method: 'get'
  })
}

// 获取品种类型
export function getSymbolType(symbol: string) {
  return request({
    url: `/v1/symbol/type/${symbol}`,
    method: 'get'
  })
}

// 转换品种代码
export function convertSymbol(data: { symbol: string; target_format: string }) {
  return request({
    url: '/v1/symbol/convert',
    method: 'post',
    data
  })
}

// 刷新品种数据
export function refreshSymbol() {
  return request({
    url: '/v1/symbol/refresh',
    method: 'post'
  })
}

// 获取品种统计
export function getSymbolStats() {
  return request({
    url: '/v1/symbol/stats',
    method: 'get'
  })
}

// 获取数据源配置
export function getDataSourceConfig(symbol: string) {
  return request({
    url: `/v1/config/data_source/${symbol}`,
    method: 'get'
  })
}

// 获取交易源配置
export function getTradingSourceConfig(symbol: string) {
  return request({
    url: `/v1/config/trading_source/${symbol}`,
    method: 'get'
  })
}

// 获取品种详情
export function getSymbolDetail(symbol: string) {
  return request({
    url: `/v1/symbol/parse/${symbol}`,
    method: 'get'
  })
}

// 获取K线数据
export function getKlineData(symbol: string, params?: any) {
  return request({
    url: `/v1/market/kline/${symbol}`,
    method: 'get',
    params
  })
}
