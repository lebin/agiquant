// File: src/web/src/composables/usePermission.ts
/**
 * 权限控制组合函数
 * 功能：检查用户权限和角色
 */
import { computed } from 'vue'
import { useUserStore } from '@/store/modules/user'

export function usePermission() {
  const userStore = useUserStore()

  // 是否有指定权限
  const hasPermission = (permission: string): boolean => {
    const permissions = userStore.permissions
    if (permissions.includes('*:*:*')) return true
    if (permissions.includes(permission)) return true
    const resource = permission.split(':')[0]
    if (permissions.includes(`${resource}:*`)) return true
    return false
  }

  // 是否有任意一个权限
  const hasAnyPermission = (permissions: string[]): boolean => {
    return permissions.some(p => hasPermission(p))
  }

  // 是否有所有权限
  const hasAllPermissions = (permissions: string[]): boolean => {
    return permissions.every(p => hasPermission(p))
  }

  // 是否有指定角色
  const hasRole = (role: string): boolean => {
    return userStore.roles.includes(role)
  }

  // 是否有任意一个角色
  const hasAnyRole = (roles: string[]): boolean => {
    return roles.some(r => hasRole(r))
  }

  // 计算属性：是否为管理员
  const isAdmin = computed(() => {
    return userStore.roles.includes('super_admin') || userStore.roles.includes('admin')
  })

  // 计算属性：是否为策略管理员
  const isStrategyAdmin = computed(() => {
    return userStore.roles.includes('strategy_admin')
  })

  // 计算属性：是否为只读用户
  const isViewer = computed(() => {
    return userStore.roles.includes('viewer')
  })

  return {
    hasPermission,
    hasAnyPermission,
    hasAllPermissions,
    hasRole,
    hasAnyRole,
    isAdmin,
    isStrategyAdmin,
    isViewer
  }
}