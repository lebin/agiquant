<!-- File: src/web/src/views/notification/index.vue -->
<!--
  消息通知中心
  功能：
  1. 通知列表（系统/交易/风控/策略/报告）
  2. 消息已读/全部已读
  3. 通知删除
  4. 未读数量角标
-->
<template>
  <div class="notification-container">
    <el-card shadow="hover">
      <template #header>
        <div class="card-header">
          <span>消息通知中心</span>
          <el-space>
            <el-button type="primary" :disabled="unreadCount === 0" @click="handleMarkAllRead">
              <el-icon><Select /></el-icon>全部已读
            </el-button>
          </el-space>
        </div>
      </template>

      <!-- 筛选 -->
      <el-form :inline="true" class="filter-form">
        <el-form-item label="类型">
          <el-select v-model="filterType" placeholder="全部" clearable @change="loadNotifications">
            <el-option label="全部" value="" />
            <el-option label="系统通知" value="system" />
            <el-option label="交易通知" value="trade" />
            <el-option label="风控通知" value="risk" />
            <el-option label="策略通知" value="strategy" />
            <el-option label="报告通知" value="report" />
          </el-select>
        </el-form-item>
        <el-form-item>
          <el-button type="primary" @click="loadNotifications">查询</el-button>
          <el-button @click="filterType = ''; loadNotifications()">重置</el-button>
        </el-form-item>
      </el-form>

      <!-- 通知列表 -->
      <el-table :data="notificationList" v-loading="loading" row-class-name="notification-row">
        <el-table-column label="" width="50">
          <template #default="{ row }">
            <el-badge v-if="!row.is_read" :value="1" class="item" type="danger" />
          </template>
        </el-table-column>
        <el-table-column label="类型" width="100">
          <template #default="{ row }">
            <el-tag :type="getTypeColor(row.type)" size="small">{{ getTypeName(row.type) }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="title" label="标题" min-width="200" show-overflow-tooltip>
          <template #default="{ row }">
            <span :class="{ 'unread-text': !row.is_read }">{{ row.title }}</span>
          </template>
        </el-table-column>
        <el-table-column prop="content" label="内容" min-width="300" show-overflow-tooltip />
        <el-table-column prop="created_at" label="时间" width="180" />
        <el-table-column label="操作" width="150" fixed="right">
          <template #default="{ row }">
            <el-button
              v-if="!row.is_read"
              link
              type="primary"
              size="small"
              @click="handleMarkRead(row)"
            >标记已读</el-button>
            <el-button link type="danger" size="small" @click="handleDelete(row)">
              <el-icon><Delete /></el-icon>删除
            </el-button>
          </template>
        </el-table-column>
      </el-table>

      <el-empty v-if="!loading && notificationList.length === 0" description="暂无通知" />

      <el-pagination
        v-model:current-page="currentPage"
        v-model:page-size="pageSize"
        :total="total"
        layout="total, prev, pager, next"
        @current-change="loadNotifications"
        class="pagination"
      />
    </el-card>

    <!-- 通知详情对话框 -->
    <el-dialog v-model="detailDialogVisible" title="通知详情" width="600px">
      <el-descriptions :column="1" border v-if="currentNotification">
        <el-descriptions-item label="类型">
          <el-tag :type="getTypeColor(currentNotification.type)" size="small">{{ getTypeName(currentNotification.type) }}</el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="标题">{{ currentNotification.title }}</el-descriptions-item>
        <el-descriptions-item label="内容">{{ currentNotification.content }}</el-descriptions-item>
        <el-descriptions-item label="时间">{{ currentNotification.created_at }}</el-descriptions-item>
        <el-descriptions-item label="状态">
          <el-tag :type="currentNotification.is_read ? 'info' : 'danger'">{{ currentNotification.is_read ? '已读' : '未读' }}</el-tag>
        </el-descriptions-item>
      </el-descriptions>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Select, Delete } from '@element-plus/icons-vue'
import {
  getNotifications,
  markAsRead,
  markAllRead,
  deleteNotification,
  getUnreadCount
} from '@/api/notification'

const loading = ref(false)
const notificationList = ref<any[]>([])
const total = ref(0)
const currentPage = ref(1)
const pageSize = ref(20)
const filterType = ref('')
const unreadCount = ref(0)
const detailDialogVisible = ref(false)
const currentNotification = ref<any>(null)

const loadNotifications = async () => {
  loading.value = true
  try {
    const res = await getNotifications({
      page: currentPage.value,
      page_size: pageSize.value,
      type: filterType.value || undefined
    })
    notificationList.value = res.items || []
    total.value = res.total || 0
  } catch { ElMessage.error('加载通知列表失败') }
  finally { loading.value = false }
}

const loadUnreadCount = async () => {
  try {
    const res = await getUnreadCount()
    unreadCount.value = res.count || 0
  } catch { /* 静默失败 */ }
}

const handleMarkRead = async (row: any) => {
  try {
    await markAsRead(row.id)
    row.is_read = true
    unreadCount.value = Math.max(0, unreadCount.value - 1)
    ElMessage.success('已标记为已读')
  } catch { ElMessage.error('操作失败') }
}

const handleMarkAllRead = async () => {
  try {
    await ElMessageBox.confirm('确定将所有通知标记为已读？', '提示')
    await markAllRead()
    notificationList.value.forEach(n => n.is_read = true)
    unreadCount.value = 0
    ElMessage.success('全部已标记为已读')
  } catch { /* 用户取消 */ }
}

const handleDelete = (row: any) => {
  ElMessageBox.confirm('确定删除该通知？', '提示', {
    confirmButtonText: '确定',
    cancelButtonText: '取消',
    type: 'warning'
  }).then(async () => {
    try {
      await deleteNotification(row.id)
      if (!row.is_read) unreadCount.value = Math.max(0, unreadCount.value - 1)
      ElMessage.success('删除成功')
      loadNotifications()
    } catch { ElMessage.error('删除失败') }
  }).catch(() => { /* 用户取消 */ })
}

const getTypeColor = (type: string) => {
  const map: Record<string, string> = {
    system: '', trade: 'success', risk: 'danger',
    strategy: 'warning', report: 'info'
  }
  return map[type] || ''
}

const getTypeName = (type: string) => {
  const map: Record<string, string> = {
    system: '系统', trade: '交易', risk: '风控',
    strategy: '策略', report: '报告'
  }
  return map[type] || type
}

onMounted(() => {
  loadNotifications()
  loadUnreadCount()
})
</script>

<style scoped lang="scss">
.notification-container { padding: 20px; }
.card-header { display: flex; justify-content: space-between; align-items: center; }
.filter-form { margin-bottom: 20px; }
.pagination { margin-top: 20px; justify-content: flex-end; }

:deep(.notification-row) {
  cursor: pointer;
  &:hover { background-color: #f5f7fa; }
}

.unread-text { font-weight: bold; color: #303133; }
</style>
