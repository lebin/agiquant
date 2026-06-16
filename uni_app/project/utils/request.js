#!/usr/bin/env node
// SPDX-FileCopyrightText: 2026 Lie Bin Zheng <lebin_zheng@foxmail.com>
// SPDX-License-Identifier: AGPL-3.0-or-later
// File: uni_app/project/utils/request.js

/**
 * HTTP 请求封装
 * 支持请求/响应拦截器、Token 自动注入、统一错误处理
 */

import auth from './auth'
import config from '@/api/config'

// 请求队列（用于并发控制）
let requestQueue = []
let isRefreshing = false

/**
 * 基础请求函数
 */
function request(options) {
  const token = auth.getToken()
  const baseURL = config.baseURL || 'http://localhost:8000/api/v1'
  
  // 构建请求头
  const header = {
    'Content-Type': 'application/json',
    ...options.header
  }
  
  // 自动注入 Token
  if (token) {
    header['Authorization'] = `Bearer ${token}`
  }
  
  // 构建完整 URL
  const url = options.url.startsWith('http') 
    ? options.url 
    : `${baseURL}${options.url}`
  
  // 日志输出（开发环境）
  if (config.enableLog) {
    console.log(`[Request] ${options.method || 'GET'} ${url}`, options.data || {})
  }
  
  return new Promise((resolve, reject) => {
    uni.request({
      url: url,
      method: options.method || 'GET',
      data: options.data || options.params || {},
      header: header,
      timeout: options.timeout || config.timeout || 30000,
      success: (res) => {
        if (config.enableLog) {
          console.log(`[Response] ${res.statusCode}`, res.data)
        }
        
        if (res.statusCode === 200) {
          if (res.data && res.data.status === 'error') {
            const errorMsg = res.data.message || '业务处理失败'
            uni.showToast({ title: errorMsg, icon: 'none' })
            reject(new Error(errorMsg))
            return
          }
          resolve(res.data)
        } else if (res.statusCode === 401) {
          handleUnauthorized(options, resolve, reject)
        } else if (res.statusCode === 403) {
          uni.showToast({ title: '无权限访问', icon: 'none' })
          reject(new Error('无权限访问'))
        } else if (res.statusCode === 404) {
          uni.showToast({ title: '接口不存在', icon: 'none' })
          reject(new Error('接口不存在'))
        } else if (res.statusCode >= 500) {
          uni.showToast({ title: '服务器错误', icon: 'none' })
          reject(new Error('服务器错误'))
        } else {
          const errorMsg = res.data?.message || `请求失败 (${res.statusCode})`
          uni.showToast({ title: errorMsg, icon: 'none' })
          reject(new Error(errorMsg))
        }
      },
      fail: (err) => {
        console.error('[Request Fail]', err)
        
        if (err.errMsg && err.errMsg.includes('timeout')) {
          uni.showToast({ title: '请求超时，请重试', icon: 'none' })
          reject(new Error('请求超时'))
        } else if (err.errMsg && err.errMsg.includes('fail')) {
          uni.showToast({ title: '网络异常，请检查网络', icon: 'none' })
          reject(new Error('网络异常'))
        } else {
          uni.showToast({ title: err.errMsg || '请求失败', icon: 'none' })
          reject(err)
        }
      }
    })
  })
}

/**
 * 处理 401 未授权
 */
function handleUnauthorized(originalOptions, resolve, reject) {
  if (isRefreshing) {
    requestQueue.push({ options: originalOptions, resolve, reject })
    return
  }
  
  isRefreshing = true
  
  const refreshToken = auth.getRefreshToken()
  if (!refreshToken) {
    clearAuthAndRedirect()
    reject(new Error('请重新登录'))
    isRefreshing = false
    return
  }
  
  uni.request({
    url: `${config.baseURL}/auth/refresh`,
    method: 'POST',
    header: {
      'Content-Type': 'application/json',
      'Authorization': `Bearer ${refreshToken}`
    },
    timeout: config.timeout || 30000,
    success: (res) => {
      if (res.statusCode === 200 && res.data && res.data.token) {
        auth.setToken(res.data.token)
        if (res.data.refresh_token) {
          auth.setRefreshToken(res.data.refresh_token)
        }
        
        isRefreshing = false
        requestQueue.forEach(({ options, resolve: res, reject: rej }) => {
          request(options).then(res).catch(rej)
        })
        requestQueue = []
        
        request(originalOptions).then(resolve).catch(reject)
      } else {
        clearAuthAndRedirect()
        reject(new Error('登录已过期，请重新登录'))
        isRefreshing = false
        requestQueue = []
      }
    },
    fail: () => {
      clearAuthAndRedirect()
      reject(new Error('网络异常，请重新登录'))
      isRefreshing = false
      requestQueue = []
    }
  })
}

/**
 * 清除认证信息并跳转登录
 */
function clearAuthAndRedirect() {
  auth.clearToken()
  auth.clearRefreshToken()
  uni.reLaunch({ url: '/pages/login/index' })
}

// ==================== 封装快捷方法 ====================

request.get = (url, params = {}, options = {}) => {
  return request({ url, method: 'GET', params, ...options })
}

request.post = (url, data = {}, options = {}) => {
  return request({ url, method: 'POST', data, ...options })
}

request.put = (url, data = {}, options = {}) => {
  return request({ url, method: 'PUT', data, ...options })
}

request.delete = (url, data = {}, options = {}) => {
  return request({ url, method: 'DELETE', data, ...options })
}

request.upload = (url, filePath, formData = {}, options = {}) => {
  const token = auth.getToken()
  const baseURL = config.baseURL || 'http://localhost:8000/api/v1'
  
  return new Promise((resolve, reject) => {
    const header = { ...options.header }
    if (token) {
      header['Authorization'] = `Bearer ${token}`
    }
    
    uni.uploadFile({
      url: url.startsWith('http') ? url : `${baseURL}${url}`,
      filePath: filePath,
      name: options.fileName || 'file',
      formData: formData,
      header: header,
      timeout: options.timeout || 60000,
      success: (res) => {
        try {
          const data = JSON.parse(res.data)
          resolve(data)
        } catch (e) {
          resolve(res.data)
        }
      },
      fail: (err) => {
        console.error('[Upload Fail]', err)
        uni.showToast({ title: '上传失败', icon: 'none' })
        reject(err)
      }
    })
  })
}

request.download = (url, options = {}) => {
  const token = auth.getToken()
  const baseURL = config.baseURL || 'http://localhost:8000/api/v1'
  
  return new Promise((resolve, reject) => {
    const header = { ...options.header }
    if (token) {
      header['Authorization'] = `Bearer ${token}`
    }
    
    uni.downloadFile({
      url: url.startsWith('http') ? url : `${baseURL}${url}`,
      header: header,
      timeout: options.timeout || 60000,
      success: (res) => {
        if (res.statusCode === 200) {
          resolve(res.tempFilePath)
        } else {
          reject(new Error('下载失败'))
        }
      },
      fail: (err) => {
        console.error('[Download Fail]', err)
        uni.showToast({ title: '下载失败', icon: 'none' })
        reject(err)
      }
    })
  })
}

export default request