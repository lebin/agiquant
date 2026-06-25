// File: src/web/src/api/auth.ts

import request from '@/utils/request'

/**
 * 用户认证 API
 */

// 用户登录
export function login(data: {
  username: string
  password: string
  code?: string
  uuid?: string
}) {
  return request({
    url: '/v1/auth/login',
    method: 'post',
    data
  })
}

// 获取验证码
export function getCodeImg() {
  return request({
    url: '/v1/auth/code',
    method: 'get'
  })
}

// 用户注册
export function register(data: any) {
  return request({
    url: '/v1/auth/register',
    method: 'post',
    data
  })
}

// 获取用户信息
export function getUserInfo() {
  return request({
    url: '/v1/auth/info',
    method: 'get'
  })
}

// 用户登出
export function logout() {
  return request({
    url: '/v1/auth/logout',
    method: 'post'
  })
}

// 刷新Token
export function refreshToken() {
  return request({
    url: '/v1/auth/refresh',
    method: 'post'
  })
}

// 修改密码
export function changePassword(data: {
  old_password: string
  new_password: string
}) {
  return request({
    url: '/v1/auth/password',
    method: 'put',
    data
  })
}
