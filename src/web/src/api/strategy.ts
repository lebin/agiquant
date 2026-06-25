// File: src/web/src/api/strategy.ts

import request from '@/utils/request'

/**
 * 策略管理 API
 */

// 获取策略列表
export function getStrategies(params?: any) {
  return request({
    url: '/v1/strategy/list',
    method: 'get',
    params
  })
}

// 获取策略详情
export function getStrategy(id: string) {
  return request({
    url: `/v1/strategy/${id}`,
    method: 'get'
  })
}

// 创建策略
export function createStrategy(data: any) {
  return request({
    url: '/v1/strategy',
    method: 'post',
    data
  })
}

// 更新策略
export function updateStrategy(id: string, data: any) {
  return request({
    url: `/v1/strategy/${id}`,
    method: 'put',
    data
  })
}

// 删除策略
export function deleteStrategy(id: string) {
  return request({
    url: `/v1/strategy/${id}`,
    method: 'delete'
  })
}

// 启动策略
export function startStrategy(id: string) {
  return request({
    url: `/v1/strategy/${id}/start`,
    method: 'post'
  })
}

// 停止策略
export function stopStrategy(id: string) {
  return request({
    url: `/v1/strategy/${id}/stop`,
    method: 'post'
  })
}

// 暂停策略
export function pauseStrategy(id: string) {
  return request({
    url: `/v1/strategy/${id}/pause`,
    method: 'post'
  })
}

// 恢复策略
export function resumeStrategy(id: string) {
  return request({
    url: `/v1/strategy/${id}/resume`,
    method: 'post'
  })
}

// 获取策略状态
export function getStrategyStatus(id: string) {
  return request({
    url: `/v1/strategy/${id}/status`,
    method: 'get'
  })
}

// 更新策略模式
export function updateStrategyMode(id: string, mode: string) {
  return request({
    url: `/v1/strategy/${id}/mode`,
    method: 'put',
    data: { mode }
  })
}

// 更新策略参数
export function updateStrategyParams(id: string, params: any) {
  return request({
    url: `/v1/strategy/${id}/params`,
    method: 'put',
    data: params
  })
}

// 获取策略插件列表
export function getStrategyPlugins() {
  return request({
    url: '/v1/strategy/plugins',
    method: 'get'
  })
}

// 获取策略实例列表
export function getStrategyInstances(params?: any) {
  return request({
    url: '/v1/strategy/instances',
    method: 'get',
    params
  })
}

// 创建策略实例
export function createStrategyInstance(data: any) {
  return request({
    url: '/v1/strategy/instances',
    method: 'post',
    data
  })
}

// 更新策略实例
export function updateStrategyInstance(id: number, data: any) {
  return request({
    url: `/v1/strategy/instances/${id}`,
    method: 'put',
    data
  })
}

// 删除策略实例
export function deleteStrategyInstance(id: number) {
  return request({
    url: `/v1/strategy/instances/${id}`,
    method: 'delete'
  })
}

// 激活策略实例
export function activateStrategyInstance(id: number) {
  return request({
    url: `/v1/strategy/instances/${id}/activate`,
    method: 'post'
  })
}

// 停用策略实例
export function deactivateStrategyInstance(id: number) {
  return request({
    url: `/v1/strategy/instances/${id}/deactivate`,
    method: 'post'
  })
}

// 执行策略回测
export function runStrategyBacktest(id: number) {
  return request({
    url: `/v1/strategy/instances/${id}/backtest`,
    method: 'post'
  })
}

// 保存策略草稿（策略工坊）
export function saveStrategyDraft(data: { name: string; code: string }) {
  return request({
    url: '/v1/strategy/draft',
    method: 'post',
    data
  })
}

// 验证策略代码
export function verifyStrategy(data: { code: string }) {
  return request({
    url: '/v1/strategy/verify',
    method: 'post',
    data
  })
}

// 部署策略
export function deployStrategy(data: { name: string; code: string }) {
  return request({
    url: '/v1/strategy/deploy',
    method: 'post',
    data
  })
}
