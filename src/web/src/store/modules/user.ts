// File: src/web/src/store/modules/user.ts

/**
 * 用户状态管理
 * 功能：
 * 1. Token管理（登录/登出）
 * 2. 用户信息管理
 * 3. 角色和权限管理
 * 4. 持久化存储（localStorage）
 */
import { defineStore } from 'pinia'
import { ref } from 'vue'

export const useUserStore = defineStore('user', () => {
  // 状态
  const token = ref<string>(localStorage.getItem('token') || '')
  const userInfo = ref<any>(JSON.parse(localStorage.getItem('userInfo') || 'null'))
  const roles = ref<string[]>([])
  const permissions = ref<string[]>([])

  // 设置Token
  function setToken(newToken: string) {
    token.value = newToken
    localStorage.setItem('token', newToken)
  }

  // 设置用户信息
  function setUserInfo(info: any) {
    userInfo.value = info
    localStorage.setItem('userInfo', JSON.stringify(info))

    if (info?.roles) {
      roles.value = info.roles
    }
    if (info?.permissions) {
      permissions.value = info.permissions
    }
  }

  // 获取用户信息
  function getUserInfo() {
    return userInfo.value
  }

  // 检查是否有某个角色
  function hasRole(role: string): boolean {
    return roles.value.includes(role)
  }

  // 检查是否有某个权限
  function hasPermission(permission: string): boolean {
    return permissions.value.includes(permission)
  }

  // 登出
  function logout() {
    token.value = ''
    userInfo.value = null
    roles.value = []
    permissions.value = []
    localStorage.removeItem('token')
    localStorage.removeItem('userInfo')
  }

  return {
    token,
    userInfo,
    roles,
    permissions,
    setToken,
    setUserInfo,
    getUserInfo,
    hasRole,
    hasPermission,
    logout
  }
})