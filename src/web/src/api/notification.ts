// File: src/web/src/api/notification.ts

/**
 * 消息通知 API
 * 功能：通知列表、未读数量、标记已读、配置管理
 */
import request from '@/utils/request'

// 获取未读消息数量
export function getUnreadCount() {
  return request({
    url: '/v1/notification/unread-count',
    method: 'get'
  })
}

// 获取通知列表
export function getNotifications(params?: {
  page?: number
  page_size?: number
  type?: 'system' | 'trade' | 'risk' | 'strategy' | 'report'
}) {
  return request({
    url: '/v1/notification/list',
    method: 'get',
    params
  })
}

// 标记消息为已读
export function markAsRead(notification_id: string) {
  return request({
    url: `/v1/notification/${notification_id}/read`,
    method: 'post'
  })
}

// 全部标记已读
export function markAllRead() {
  return request({
    url: '/v1/notification/mark-all-read',
    method: 'post'
  })
}

// 获取通知配置
export function getNotificationConfig() {
  return request({
    url: '/v1/notification/config',
    method: 'get'
  })
}

// 更新通知配置
export function updateNotificationConfig(data: {
  enable_inapp?: boolean
  enable_wecom?: boolean
  wecom_webhook?: string
  enable_dingtalk?: boolean
  dingtalk_webhook?: string
  enable_email?: boolean
  email_address?: string
  enable_sms?: boolean
  phone_number?: string
  notify_trade_filled?: boolean
  notify_trade_cancelled?: boolean
  notify_risk_triggered?: boolean
  notify_strategy_start?: boolean
  notify_strategy_stop?: boolean
  notify_system_alert?: boolean
  notify_daily_report?: boolean
}) {
  return request({
    url: '/v1/notification/config',
    method: 'post',
    data
  })
}

// 删除通知
export function deleteNotification(notification_id: string) {
  return request({
    url: `/v1/notification/${notification_id}`,
    method: 'delete'
  })
}