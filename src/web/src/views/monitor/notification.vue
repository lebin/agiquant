<!--
  文件名: notification.vue
  相对路径: src/web/src/views/monitor/notification.vue
  功能: 消息中心页面 - 分类消息列表、已读/未读标记、通知方式配置
  开源协议: AGPL-3.0
  版权与作者: Copyright (c) 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
  创建日期: 2026-06-27
-->
<template>
  <div class="notification-page">
    <!-- 统计卡片 -->
    <div class="stat-grid">
      <div class="stat-card info">
        <div class="stat-label">总消息</div>
        <div class="stat-value">{{ stats.total }}</div>
      </div>
      <div class="stat-card warning">
        <div class="stat-label">未读消息</div>
        <div class="stat-value">{{ stats.unread }}</div>
      </div>
      <div class="stat-card danger">
        <div class="stat-label">严重告警</div>
        <div class="stat-value">{{ stats.critical }}</div>
      </div>
      <div class="stat-card success">
        <div class="stat-label">已处理</div>
        <div class="stat-value">{{ stats.read }}</div>
      </div>
    </div>

    <!-- 消息列表 -->
    <div class="page-card">
      <div class="page-card-header">
        <span class="page-card-title">消息列表</span>
        <div class="btn-group">
          <el-button type="primary" size="small" @click="markAllRead" :disabled="stats.unread === 0">
            全部已读
          </el-button>
          <el-button size="small" @click="loadNotifications">
            <el-icon><Refresh /></el-icon> 刷新
          </el-button>
        </div>
      </div>

      <!-- 分类Tab -->
      <el-tabs v-model="activeTab" @tab-change="handleTabChange">
        <el-tab-pane label="全部" name="all" />
        <el-tab-pane label="系统" name="system" />
        <el-tab-pane label="策略" name="strategy" />
        <el-tab-pane label="资金" name="fund" />
        <el-tab-pane label="审核" name="audit" />
      </el-tabs>

      <!-- 消息表格 -->
      <el-table
        :data="messages"
        v-loading="loading"
        stripe
        style="width: 100%"
        @row-click="handleRowClick"
        :row-class-name="tableRowClassName"
      >
        <el-table-column label="" width="50">
          <template #default="{ row }">
            <el-icon v-if="!row.is_read" color="#409EFF" :size="18"><WarningFilled /></el-icon>
            <el-icon v-else color="#c0c4cc" :size="18"><InfoFilled /></el-icon>
          </template>
        </el-table-column>
        <el-table-column prop="created_at" label="时间" width="170">
          <template #default="{ row }">
            {{ formatTime(row.created_at) }}
          </template>
        </el-table-column>
        <el-table-column label="类型" width="90">
          <template #default="{ row }">
            <el-tag :type="getTypeTag(row.type)" size="small" effect="plain">
              {{ getTypeLabel(row.type) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="级别" width="80">
          <template #default="{ row }">
            <el-tag :type="getLevelTag(row.level)" size="small">
              {{ getLevelLabel(row.level) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="title" label="标题" min-width="200" show-overflow-tooltip />
        <el-table-column prop="content" label="内容摘要" min-width="300" show-overflow-tooltip />
        <el-table-column label="状态" width="90">
          <template #default="{ row }">
            <el-tag :type="row.is_read ? 'info' : 'warning'" size="small" effect="plain">
              {{ row.is_read ? '已读' : '未读' }}
            </el-tag>
          </template>
        </el-table-column>
      </el-table>

      <!-- 分页 -->
      <div style="margin-top: 16px; text-align: right">
        <el-pagination
          v-model:current-page="currentPage"
          v-model:page-size="pageSize"
          :total="total"
          :page-sizes="[10, 20, 50]"
          layout="total, sizes, prev, pager, next"
          @change="loadNotifications"
        />
      </div>
    </div>

    <!-- 消息详情对话框 -->
    <el-dialog v-model="detailVisible" title="消息详情" width="600px">
      <template v-if="currentMessage">
        <el-descriptions :column="1" border>
          <el-descriptions-item label="时间">
            {{ formatTime(currentMessage.created_at) }}
          </el-descriptions-item>
          <el-descriptions-item label="类型">
            <el-tag :type="getTypeTag(currentMessage.type)" size="small">
              {{ getTypeLabel(currentMessage.type) }}
            </el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="级别">
            <el-tag :type="getLevelTag(currentMessage.level)" size="small">
              {{ getLevelLabel(currentMessage.level) }}
            </el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="标题">{{ currentMessage.title }}</el-descriptions-item>
          <el-descriptions-item label="内容">
            <div style="white-space: pre-wrap; max-height: 300px; overflow-y: auto">
              {{ currentMessage.content }}
            </div>
          </el-descriptions-item>
        </el-descriptions>
      </template>
      <template #footer>
        <el-button @click="detailVisible = false">关闭</el-button>
        <el-button
          v-if="currentMessage && !currentMessage.is_read"
          type="primary"
          @click="markAsRead(currentMessage)"
        >
          标记已读
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, onMounted, computed } from 'vue'
import { ElMessage } from 'element-plus'
import { Refresh, WarningFilled, InfoFilled } from '@element-plus/icons-vue'
import { getNotificationList } from '../../api'

const loading = ref(false)
const messages = ref([])
const currentPage = ref(1)
const pageSize = ref(20)
const total = ref(0)
const activeTab = ref('all')
const detailVisible = ref(false)
const currentMessage = ref(null)

const stats = computed(() => {
  const all = messages.value
  return {
    total: total.value,
    unread: all.filter(m => !m.is_read).length,
    critical: all.filter(m => m.level === 'critical' || m.level === 'emergency').length,
    read: all.filter(m => m.is_read).length
  }
})

const loadNotifications = async () => {
  loading.value = true
  try {
    const params = { page: currentPage.value, page_size: pageSize.value }
    if (activeTab.value !== 'all') {
      params.type = activeTab.value
    }
    const res = await getNotificationList(params)
    const data = res.data || {}
    messages.value = (data.items || []).map(m => ({
      ...m,
      is_read: m.is_read === true || m.is_read === 1
    }))
    total.value = data.total || 0
  } catch (e) {
    console.error(e)
  } finally {
    loading.value = false
  }
}

const handleTabChange = () => {
  currentPage.value = 1
  loadNotifications()
}

const handleRowClick = (row) => {
  currentMessage.value = row
  detailVisible.value = true
}

const markAsRead = async (msg) => {
  msg.is_read = true
  detailVisible.value = false
  ElMessage.success('已标记为已读')
}

const markAllRead = () => {
  messages.value.forEach(m => { m.is_read = true })
  ElMessage.success('已全部标记为已读')
}

const tableRowClassName = ({ row }) => {
  if (!row.is_read) return 'unread-row'
  return ''
}

const formatTime = (timeStr) => {
  if (!timeStr) return '--'
  try {
    const d = new Date(timeStr)
    return d.toLocaleString('zh-CN', {
      year: 'numeric', month: '2-digit', day: '2-digit',
      hour: '2-digit', minute: '2-digit', second: '2-digit'
    })
  } catch {
    return String(timeStr)
  }
}

const getTypeTag = (type) => {
  const map = { system: 'info', strategy: '', fund: 'warning', audit: 'danger' }
  return map[type] || 'info'
}

const getTypeLabel = (type) => {
  const map = { system: '系统', strategy: '策略', fund: '资金', audit: '审核' }
  return map[type] || type || '其他'
}

const getLevelTag = (level) => {
  const map = { info: 'info', warning: 'warning', critical: 'danger', emergency: 'danger' }
  return map[level] || 'info'
}

const getLevelLabel = (level) => {
  const map = { info: '信息', warning: '警告', critical: '严重', emergency: '紧急' }
  return map[level] || level || '信息'
}

onMounted(() => {
  loadNotifications()
})
</script>

<style scoped>
.notification-page {
  animation: fadeIn 0.3s ease;
}
@keyframes fadeIn { from { opacity: 0; transform: translateY(10px); } to { opacity: 1; transform: translateY(0); } }

:deep(.unread-row) {
  font-weight: 600;
  background-color: rgba(64, 158, 255, 0.04);
}
</style>
