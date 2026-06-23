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
