<!-- File: src/web/src/components/Common/NotificationBell.vue -->

<!--
  消息铃铛组件
  功能：
  1. 显示未读消息红点
  2. 下拉显示最近5条未读消息
  3. 点击"查看更多"跳转到消息中心
-->
<template>
  <el-popover
    placement="bottom"
    :width="400"
    trigger="click"
    @show="loadNotifications"
  >
    <template #reference>
      <el-badge :value="unreadCount" :hidden="unreadCount === 0" class="bell-badge">
        <el-icon class="bell-icon" @click="togglePopover">
          <Bell />
        </el-icon>
      </el-badge>
    </template>

    <div class="notification-popover">
      <div class="popover-header">
        <span>消息通知</span>
        <el-button link type="primary" size="small" @click="markAllRead">
          全部已读
        </el-button>
      </div>

      <el-divider style="margin: 8px 0" />

      <div class="popover-list">
        <div v-if="loading" class="loading-center">
          <el-icon class="is-loading"><Loading /></el-icon>
        </div>
        <div v-else-if="notifications.length === 0" class="empty-center">
          <el-empty description="暂无消息" :image-size="60" />
        </div>
        <div
          v-for="item in notifications"
          :key="item.id"
          class="notification-item"
          :class="{ unread: !item.is_read }"
          @click="handleClick(item)"
        >
          <div class="item-title">
            <el-tag :type="getTypeColor(item.type)" size="small">
              {{ getTypeName(item.type) }}
            </el-tag>
            <span class="item-text">{{ item.title }}</span>
          </div>
          <div class="item-time">{{ formatTime(item.created_at) }}</div>
        </div>
      </div>

      <el-divider style="margin: 8px 0" />

      <div class="popover-footer">
        <el-button link type="primary" size="small" @click="goToNotification">
          查看更多
        </el-button>
      </div>
    </div>
  </el-popover>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { Bell, Loading } from '@element-plus/icons-vue'
import { getUnreadCount, getNotifications, markAllRead } from '@/api/notification'

const router = useRouter()
const unreadCount = ref(0)
const notifications = ref<any[]>([])
const loading = ref(false)

// 加载未读数量
const loadUnreadCount = async () => {
  try {
    const res = await getUnreadCount()
    unreadCount.value = res.count || 0
  } catch (error) {
    console.error('加载未读数量失败', error)
  }
}

// 加载通知列表
const loadNotifications = async () => {
  loading.value = true
  try {
    const res = await getNotifications({ page: 1, page_size: 5 })
    notifications.value = res.items || []
  } catch (error) {
    console.error('加载通知列表失败', error)
  } finally {
    loading.value = false
  }
}

// 全部已读
const markAllRead = async () => {
  try {
    await markAllRead()
    unreadCount.value = 0
    notifications.value.forEach(item => { item.is_read = true })
    ElMessage.success('全部已读')
  } catch (error) {
    ElMessage.error('操作失败')
  }
}

// 点击通知跳转
const handleClick = (item: any) => {
  // TODO: 标记已读
  if (item.link) {
    router.push(item.link)
  }
}

// 跳转到消息中心
const goToNotification = () => {
  router.push('/notification')
}

// 获取类型颜色
const getTypeColor = (type: string) => {
  const map: Record<string, string> = {
    system: '',
    trade: 'success',
    risk: 'danger',
    strategy: 'warning',
    report: 'info'
  }
  return map[type] || ''
}

// 获取类型名称
const getTypeName = (type: string) => {
  const map: Record<string, string> = {
    system: '系统',
    trade: '交易',
    risk: '风控',
    strategy: '策略',
    report: '报告'
  }
  return map[type] || type
}

// 格式化时间
const formatTime = (time: string) => {
  if (!time) return ''
  const date = new Date(time)
  const now = new Date()
  const diff = (now.getTime() - date.getTime()) / 1000
  if (diff < 60) return '刚刚'
  if (diff < 3600) return `${Math.floor(diff / 60)}分钟前`
  if (diff < 86400) return `${Math.floor(diff / 3600)}小时前`
  return date.toLocaleDateString('zh-CN')
}

// 切换popover
const togglePopover = () => {
  // popover自动处理
}

onMounted(() => {
  loadUnreadCount()
  // 定时刷新未读数量（每60秒）
  setInterval(loadUnreadCount, 60000)
})
</script>

<style scoped lang="scss">
.bell-badge {
  cursor: pointer;
}

.bell-icon {
  font-size: 22px;
  color: #5a5e66;

  &:hover {
    color: #409EFF;
  }
}

.notification-popover {
  .popover-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    font-weight: 600;
  }

  .popover-list {
    max-height: 300px;
    overflow-y: auto;

    .loading-center,
    .empty-center {
      display: flex;
      justify-content: center;
      align-items: center;
      min-height: 100px;
    }
  }

  .notification-item {
    padding: 10px 0;
    border-bottom: 1px solid #f0f0f0;
    cursor: pointer;
    transition: background-color 0.2s;

    &:hover {
      background-color: #f5f7fa;
    }

    &.unread {
      border-left: 3px solid #409EFF;
      padding-left: 10px;
    }

    .item-title {
      display: flex;
      align-items: center;
      gap: 8px;
      margin-bottom: 4px;

      .item-text {
        font-size: 14px;
        color: #303133;
      }
    }

    .item-time {
      font-size: 12px;
      color: #909399;
      padding-left: 4px;
    }
  }

  .popover-footer {
    text-align: center;
  }
}
</style>