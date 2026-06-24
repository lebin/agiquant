// File: src/web/src/store/modules/notification.ts
/**
 * 通知状态管理
 * 功能：通知列表、未读数量
 */
import { defineStore } from 'pinia'
import { ref } from 'vue'

export interface Notification {
  id: string
  type: 'system' | 'trade' | 'risk' | 'strategy' | 'report'
  channel: string
  title: string
  content: string
  link: string | null
  is_read: boolean
  created_at: string
}

export const useNotificationStore = defineStore('notification', () => {
  // 状态
  const notifications = ref<Notification[]>([])
  const unreadCount = ref(0)
  const loading = ref(false)
  const total = ref(0)

  // 方法
  function setNotifications(list: Notification[]) {
    notifications.value = list
  }

  function setUnreadCount(count: number) {
    unreadCount.value = count
  }

  function addNotification(notification: Notification) {
    notifications.value.unshift(notification)
    if (!notification.is_read) {
      unreadCount.value++
    }
  }

  function markAsRead(id: string) {
    const idx = notifications.value.findIndex(n => n.id === id)
    if (idx !== -1 && !notifications.value[idx].is_read) {
      notifications.value[idx].is_read = true
      unreadCount.value = Math.max(0, unreadCount.value - 1)
    }
  }

  function markAllRead() {
    notifications.value.forEach(n => { n.is_read = true })
    unreadCount.value = 0
  }

  function setTotal(count: number) {
    total.value = count
  }

  function clear() {
    notifications.value = []
    unreadCount.value = 0
  }

  return {
    notifications,
    unreadCount,
    loading,
    total,
    setNotifications,
    setUnreadCount,
    addNotification,
    markAsRead,
    markAllRead,
    setTotal,
    clear
  }
})