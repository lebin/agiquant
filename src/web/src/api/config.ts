// File: src/web/src/api/config.ts

import request from '@/utils/request'

/**
 * 配置管理 API
 */

// 获取配置源列表
export function getConfigSources() {
  return request({
    url: '/v1/config/sources',
    method: 'get'
  })
}

// 获取数据源列表
export function getDataSources() {
  return request({
    url: '/api/v1/config/data_sources',
    method: 'get'
  })
}

// 健康检查数据源
export function checkDataSource(name: string) {
  return request({
    url: `/api/v1/config/data_sources/${name}/check`,
    method: 'post'
  })
}

// 启用数据源
export function enableDataSource(name: string) {
  return request({
    url: `/api/v1/config/data_sources/${name}/enable`,
    method: 'post'
  })
}

// 禁用数据源
export function disableDataSource(name: string) {
  return request({
    url: `/api/v1/config/data_sources/${name}/disable`,
    method: 'post'
  })
}

// 获取交易接口列表
export function getTradingInterfaces() {
  return request({
    url: '/api/v1/config/trading_interfaces',
    method: 'get'
  })
}

// 健康检查交易接口
export function checkTradingInterface(name: string) {
  return request({
    url: `/api/v1/config/trading_interfaces/${name}/check`,
    method: 'post'
  })
}

// 获取第三方配置列表
export function getThirdPartyConfigs() {
  return request({
    url: '/v1/config/third_party/list',
    method: 'get'
  })
}

// 获取第三方配置模板
export function getThirdPartyTemplate(sourceType: string) {
  return request({
    url: `/v1/config/third_party/template/${sourceType}`,
    method: 'get'
  })
}

// 验证第三方配置
export function verifyThirdPartyConfig(sourceType: string, config: any) {
  return request({
    url: `/v1/config/third_party/verify/${sourceType}`,
    method: 'post',
    data: config
  })
}

// 更新第三方配置
export function updateThirdPartyConfig(data: {
  source_type: string
  config_name: string
  config_data: any
}) {
  return request({
    url: '/v1/config/third_party/update',
    method: 'post',
    data
  })
}

// 获取第三方配置详情
export function getThirdPartyConfigDetail(sourceType: string, configName: string) {
  return request({
    url: `/v1/config/third_party/get/${sourceType}/${configName}`,
    method: 'get'
  })
}
