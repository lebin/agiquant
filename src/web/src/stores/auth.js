/**
 * 文件名: auth.js
 * 相对路径: src/web/src/stores/auth.js
 * 功能: 认证状态管理，JWT Token持久化
 * 开源协议: AGPL-3.0
 * 版权与作者: Copyright (c) 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
 * 创建日期: 2026-06-27
 */
import { defineStore } from 'pinia'
import { ref } from 'vue'
import { login as apiLogin } from '../api/auth'

export const useAuthStore = defineStore('auth', () => {
  const token = ref(localStorage.getItem('agiquant_token') || '')
  const user = ref(JSON.parse(localStorage.getItem('agiquant_user') || 'null'))

  const isLoggedIn = () => !!token.value

  const login = async (username, password) => {
    const res = await apiLogin({ username, password })
    const data = res.data || res
    token.value = data.token
    user.value = { username: data.username, user_id: data.user_id, is_staff: data.is_staff }
    localStorage.setItem('agiquant_token', data.token)
    localStorage.setItem('agiquant_user', JSON.stringify(user.value))
    return data
  }

  const logout = () => {
    token.value = ''
    user.value = null
    localStorage.removeItem('agiquant_token')
    localStorage.removeItem('agiquant_user')
  }

  return { token, user, isLoggedIn, login, logout }
})
