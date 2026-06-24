// File: src/web/src/utils/permission.ts
/**
 * 权限工具函数
 * 功能：检查用户权限和角色
 */
import { useUserStore } from '@/store/modules/user'

/**
 * 检查是否有指定权限
 * @param permission 权限字符串（如 'strategy:delete'）
 */
export function hasPermission(permission: string): boolean {
  const userStore = useUserStore()
  const permissions = userStore.permissions

  if (permissions.includes('*:*:*')) return true
  if (permissions.includes(permission)) return true

  const resource = permission.split(':')[0]
  if (permissions.includes(`${resource}:*`)) return true

  return false
}

/**
 * 检查是否有任意一个指定权限
 */
export function hasAnyPermission(permissions: string[]): boolean {
  return permissions.some(p => hasPermission(p))
}

/**
 * 检查是否有所有指定权限
 */
export function hasAllPermissions(permissions: string[]): boolean {
  return permissions.every(p => hasPermission(p))
}

/**
 * 检查是否有指定角色
 */
export function hasRole(role: string): boolean {
  const userStore = useUserStore()
  return userStore.roles.includes(role)
}

/**
 * 检查是否有任意一个指定角色
 */
export function hasAnyRole(roles: string[]): boolean {
  return roles.some(r => hasRole(r))
}