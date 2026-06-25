// File: src/web/src/api/account.ts

import request from '@/utils/request'

// 获取账户列表
export function getAccounts(params?: any) {
  return request({
    url: '/v1/accounts',
    method: 'get',
    params
  })
}

// 获取账户详情
export function getAccount(id: string) {
  return request({
    url: `/v1/accounts/${id}`,
    method: 'get'
  })
}

// 创建账户
export function createAccount(data: any) {
  return request({
    url: '/v1/accounts',
    method: 'post',
    data
  })
}

// 更新账户
export function updateAccount(id: string, data: any) {
  return request({
    url: `/v1/accounts/${id}`,
    method: 'put',
    data
  })
}

// 删除账户
export function deleteAccount(id: string) {
  return request({
    url: `/v1/accounts/${id}`,
    method: 'delete'
  })
}

// 获取账户资金曲线
export function getAccountEquity(id: string, params?: any) {
  return request({
    url: `/v1/accounts/${id}/equity`,
    method: 'get',
    params
  })
}

// 同步账户余额
export function syncAccountBalance(id: string) {
  return request({
    url: `/v1/accounts/${id}/sync/balance`,
    method: 'post'
  })
}

// 同步账户持仓
export function syncAccountPositions(id: string) {
  return request({
    url: `/v1/accounts/${id}/sync/positions`,
    method: 'post'
  })
}
