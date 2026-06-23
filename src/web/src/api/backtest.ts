// File: src/web/src/api/backtest.ts

import request from '@/utils/request'

// 获取回测列表
export function getBacktests(params?: any) {
  return request({
    url: '/backtest',
    method: 'get',
    params
  })
}

// 获取回测详情
export function getBacktest(id: string) {
  return request({
    url: `/backtest/${id}`,
    method: 'get'
  })
}

// 创建回测任务
export function createBacktest(data: any) {
  return request({
    url: '/backtest',
    method: 'post',
    data
  })
}

// 删除回测
export function deleteBacktest(id: string) {
  return request({
    url: `/backtest/${id}`,
    method: 'delete'
  })
}

// 获取回测结果数据
export function getBacktestResults(id: string, params?: any) {
  return request({
    url: `/backtest/${id}/results`,
    method: 'get',
    params
  })
}
