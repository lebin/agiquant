// File: src/web/src/directives/permission.ts
/**
 * 权限指令 v-permission
 * 功能：根据权限控制元素显示/隐藏
 *
 * 使用示例：
 *   <el-button v-permission="'strategy:delete'">删除</el-button>
 *   <el-button v-permission="['strategy:delete', 'strategy:update']">操作</el-button>
 */
import type { Directive, DirectiveBinding } from 'vue'
import { useUserStore } from '@/store/modules/user'

// 检查权限
function checkPermission(permission: string | string[]): boolean {
  const userStore = useUserStore()
  const permissions = userStore.permissions

  if (permissions.includes('*:*:*')) return true

  if (typeof permission === 'string') {
    if (permissions.includes(permission)) return true
    const resource = permission.split(':')[0]
    if (permissions.includes(`${resource}:*`)) return true
    return false
  }

  if (Array.isArray(permission)) {
    return permission.some(p => {
      if (permissions.includes(p)) return true
      const resource = p.split(':')[0]
      if (permissions.includes(`${resource}:*`)) return true
      return false
    })
  }

  return false
}

export const permission: Directive = {
  mounted(el: HTMLElement, binding: DirectiveBinding) {
    const { value } = binding
    if (!value) return

    const hasPermission = checkPermission(value)
    if (!hasPermission) {
      el.style.display = 'none'
      // 或使用 v-if 方式：el.parentNode?.removeChild(el)
    }
  },

  updated(el: HTMLElement, binding: DirectiveBinding) {
    const { value, oldValue } = binding
    if (value === oldValue) return

    const hasPermission = checkPermission(value)
    if (!hasPermission) {
      el.style.display = 'none'
    } else {
      el.style.display = ''
    }
  }
}