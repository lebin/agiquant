/**
 * 文件名: auth.js
 * 相对路径: src/web/src/api/auth.js
 * 功能: 认证API，登录/刷新/获取用户信息/验证码
 * 开源协议: AGPL-3.0
 * 版权与作者: Copyright (c) 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
 * 创建日期: 2026-06-27
 */
import axios from 'axios'

const authApi = axios.create({
  baseURL: '/api',
  timeout: 30000,
})

export const login = (data) => authApi.post('/auth/login', data)
export const refreshToken = (token) => authApi.post('/auth/refresh', { token })
export const getMe = () => authApi.get('/auth/me')
export const getCaptcha = () => authApi.get('/auth/captcha')
