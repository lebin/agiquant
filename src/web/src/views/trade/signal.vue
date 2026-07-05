<!--
  文件名: signal.vue
  相对路径: src/web/src/views/trade/signal.vue
  功能: 交易信号页面 - 信号队列、审批（批准/拒绝/修改）、批量操作
  开源协议: AGPL-3.0
  版权与作者: Copyright (c) 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
  创建日期: 2026-06-27
-->
<template>
  <div class="trade-signal-page">
    <!-- 统计卡片 -->
    <div class="stat-grid">
      <div class="stat-card warning">
        <div class="stat-label">待审批</div>
        <div class="stat-value">{{ countByStatus.pending }}</div>
      </div>
      <div class="stat-card success">
        <div class="stat-label">已批准</div>
        <div class="stat-value">{{ countByStatus.approved }}</div>
      </div>
      <div class="stat-card danger">
        <div class="stat-label">已拒绝</div>
        <div class="stat-value">{{ countByStatus.rejected }}</div>
      </div>
      <div class="stat-card info">
        <div class="stat-label">今日信号</div>
        <div class="stat-value">{{ signals.length }}</div>
      </div>
    </div>

    <!-- 信号列表 -->
    <div class="page-card">
      <div class="page-card-header">
        <span class="page-card-title">信号列表</span>
        <div class="btn-group">
          <span class="ws-indicator" :class="{ connected: wsConnected }"></span>
          <el-select v-model="statusFilter" placeholder="状态筛选" clearable size="small" style="width: 120px" @change="loadSignals">
            <el-option label="待审批" value="pending" />
            <el-option label="已批准" value="approved" />
            <el-option label="已拒绝" value="rejected" />
            <el-option label="已报单" value="submitted" />
            <el-option label="已成交" value="filled" />
          </el-select>
          <el-button size="small" @click="loadSignals">
            <el-icon><Refresh /></el-icon> 刷新
          </el-button>
        </div>
      </div>

      <el-table
        :data="filteredSignals"
        v-loading="loading"
        stripe
        style="width: 100%"
        @selection-change="handleSelectionChange"
      >
        <el-table-column type="selection" width="50" />
        <el-table-column prop="created_at" label="时间" width="170">
          <template #default="{ row }">
            {{ formatTime(row.created_at || row.signal_time) }}
          </template>
        </el-table-column>
        <el-table-column prop="plan_name" label="交易计划" min-width="140" show-overflow-tooltip />
        <el-table-column prop="symbol" label="标的" width="120">
          <template #default="{ row }">
            <span style="font-weight: 600">{{ row.symbol }}</span>
          </template>
        </el-table-column>
        <el-table-column label="方向" width="70">
          <template #default="{ row }">
            <el-tag :type="row.direction === 'buy' || row.side === 'buy' ? 'success' : 'danger'" size="small" effect="dark">
              {{ row.direction === 'buy' || row.side === 'buy' ? '买入' : '卖出' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="quantity" label="数量" width="100" align="right" />
        <el-table-column label="价格类型" width="90">
          <template #default="{ row }">
            <el-tag size="small" effect="plain">{{ getPriceTypeLabel(row.price_type || row.order_type) }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="price" label="委托价" width="100" align="right">
          <template #default="{ row }">
            {{ row.price != null ? Number(row.price).toFixed(2) : '市价' }}
          </template>
        </el-table-column>
        <el-table-column label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="getSignalStatusTag(row.status)" size="small" effect="dark">
              {{ getSignalStatusLabel(row.status) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="240" fixed="right">
          <template #default="{ row }">
            <template v-if="row.status === 'pending'">
              <el-button type="success" size="small" @click="approveSignal(row)">批准</el-button>
              <el-button type="warning" size="small" @click="modifySignal(row)">修改</el-button>
              <el-button type="danger" size="small" @click="rejectSignal(row)">拒绝</el-button>
            </template>
            <template v-else-if="row.status === 'submitted'">
              <el-button size="small" @click="viewOrder(row)">查看订单</el-button>
            </template>
            <template v-else>
              <span style="color: #909399; font-size: 12px">--</span>
            </template>
          </template>
        </el-table-column>
      </el-table>

      <!-- 批量操作 -->
      <div style="margin-top: 12px; display: flex; gap: 8px" v-if="selectedSignals.length > 0">
        <el-button type="success" size="small" @click="batchApprove">批量批准 ({{ selectedSignals.length }})</el-button>
        <el-button type="danger" size="small" @click="batchReject">批量拒绝</el-button>
      </div>
    </div>

    <!-- 修改信号对话框 -->
    <el-dialog v-model="modifyVisible" title="修改信号" width="450px">
      <el-form :model="modifyForm" label-width="100px" v-if="modifyForm.signal">
        <el-descriptions :column="1" border size="small">
          <el-descriptions-item label="标的">{{ modifyForm.signal.symbol }}</el-descriptions-item>
          <el-descriptions-item label="方向">
            <el-tag :type="modifyForm.signal.direction === 'buy' ? 'success' : 'danger'" size="small">
              {{ modifyForm.signal.direction === 'buy' ? '买入' : '卖出' }}
            </el-tag>
          </el-descriptions-item>
        </el-descriptions>
        <el-form-item label="数量" style="margin-top: 16px">
          <el-input-number v-model="modifyForm.quantity" :min="1" />
        </el-form-item>
        <el-form-item label="价格类型">
          <el-radio-group v-model="modifyForm.priceType">
            <el-radio value="limit">限价</el-radio>
            <el-radio value="market">市价</el-radio>
          </el-radio-group>
        </el-form-item>
        <el-form-item label="委托价" v-if="modifyForm.priceType === 'limit'">
          <el-input-number v-model="modifyForm.price" :precision="2" :min="0.01" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="modifyVisible = false">取消</el-button>
        <el-button type="primary" @click="confirmModify">确认修改并批准</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Refresh } from '@element-plus/icons-vue'
import { getSignalList, approveSignal as approveSignalApi, rejectSignal as rejectSignalApi, updateSignal as updateSignalApi, batchApproveSignals, batchRejectSignals } from '../../api'
import { getTradeWs } from '../../utils/websocket'

const loading = ref(false)
const signals = ref([])
const statusFilter = ref('')
const selectedSignals = ref([])
const modifyVisible = ref(false)
const modifyForm = ref({ signal: null, quantity: 0, priceType: 'limit', price: 0 })
const wsConnected = ref(false)
let wsUnsubscribers = []

const filteredSignals = computed(() => {
  if (!statusFilter.value) return signals.value
  return signals.value.filter(s => s.status === statusFilter.value)
})

const countByStatus = computed(() => {
  const all = signals.value
  return {
    pending: all.filter(s => s.status === 'pending').length,
    approved: all.filter(s => s.status === 'approved').length,
    rejected: all.filter(s => s.status === 'rejected').length
  }
})

const loadSignals = async () => {
  loading.value = true
  try {
    const res = await getSignalList({ page: 1, page_size: 100, status: statusFilter.value || undefined })
    const data = res.data || {}
    signals.value = (data.items || []).map(s => ({
      ...s,
      signal_time: s.created_at || s.signal_time,
      direction: s.direction || s.side
    }))
  } catch (e) {
    console.error(e)
    signals.value = []
  } finally {
    loading.value = false
  }
}

const handleSelectionChange = (val) => {
  selectedSignals.value = val
}

const approveSignal = async (row) => {
  try {
    await ElMessageBox.confirm(`确认批准 ${row.symbol} 的${(row.direction || row.side) === 'buy' ? '买入' : '卖出'}信号?`, '审批确认', {
      confirmButtonText: '确认批准',
      cancelButtonText: '取消',
      type: 'warning'
    })
    await approveSignalApi(row.id)
    ElMessage.success('信号已批准')
    loadSignals()
  } catch (e) {
    if (e !== 'cancel') ElMessage.error('操作失败: ' + (e.message || e))
  }
}

const rejectSignal = async (row) => {
  try {
    await ElMessageBox.confirm(`确认拒绝 ${row.symbol} 的交易信号?`, '拒绝确认', {
      confirmButtonText: '确认拒绝',
      cancelButtonText: '取消',
      type: 'danger'
    })
    await rejectSignalApi(row.id)
    ElMessage.success('信号已拒绝')
    loadSignals()
  } catch (e) {
    if (e !== 'cancel') ElMessage.error('操作失败: ' + (e.message || e))
  }
}

const modifySignal = (row) => {
  modifyForm.value = {
    signal: row,
    quantity: row.quantity || 0,
    priceType: row.price_type || row.order_type || 'limit',
    price: row.price || 0
  }
  modifyVisible.value = true
}

const confirmModify = async () => {
  const row = modifyForm.value.signal
  try {
    await updateSignalApi(row.id, {
      quantity: modifyForm.value.quantity,
      price_type: modifyForm.value.priceType,
      price: modifyForm.value.priceType === 'market' ? null : modifyForm.value.price
    })
    await approveSignalApi(row.id)
    modifyVisible.value = false
    ElMessage.success('信号已修改并批准')
    loadSignals()
  } catch (e) {
    ElMessage.error('操作失败: ' + (e.message || e))
  }
}

const batchApprove = async () => {
  try {
    await ElMessageBox.confirm(`确认批量批准 ${selectedSignals.value.length} 个信号?`, '批量审批', {
      confirmButtonText: '确认',
      cancelButtonText: '取消',
      type: 'warning'
    })
    const ids = selectedSignals.value.map(s => s.id)
    await batchApproveSignals(ids)
    ElMessage.success(`已批准 ${selectedSignals.value.length} 个信号`)
    selectedSignals.value = []
    loadSignals()
  } catch (e) {
    if (e !== 'cancel') ElMessage.error('操作失败: ' + (e.message || e))
  }
}

const batchReject = async () => {
  try {
    await ElMessageBox.confirm(`确认批量拒绝 ${selectedSignals.value.length} 个信号?`, '批量拒绝', {
      confirmButtonText: '确认',
      cancelButtonText: '取消',
      type: 'danger'
    })
    const ids = selectedSignals.value.map(s => s.id)
    await batchRejectSignals(ids)
    ElMessage.success(`已拒绝 ${selectedSignals.value.length} 个信号`)
    selectedSignals.value = []
    loadSignals()
  } catch (e) {
    if (e !== 'cancel') ElMessage.error('操作失败: ' + (e.message || e))
  }
}

const viewOrder = (row) => {
  ElMessage.info(`查看订单: ${row.order_id || row.id}`)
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

const getPriceTypeLabel = (type) => {
  const map = { limit: '限价', market: '市价', twap: 'TWAP', vwap: 'VWAP' }
  return map[type] || type || '限价'
}

const getSignalStatusTag = (status) => {
  const map = { pending: 'warning', approved: 'success', rejected: 'danger', submitted: '', filled: 'success', cancelled: 'info' }
  return map[status] || 'info'
}

const getSignalStatusLabel = (status) => {
  const map = { pending: '待审批', approved: '已批准', rejected: '已拒绝', submitted: '已报单', partial_filled: '部分成交', filled: '已成交', cancelled: '已撤销' }
  return map[status] || status
}

onMounted(() => {
  loadSignals()
  setupWebSocket()
})

onUnmounted(() => {
  wsUnsubscribers.forEach(unsub => unsub())
  wsUnsubscribers = []
})

const setupWebSocket = () => {
  const ws = getTradeWs()

  ws.on('ws:connected', () => { wsConnected.value = true })
  ws.on('ws:disconnected', () => { wsConnected.value = false })

  // 订阅新信号事件
  wsUnsubscribers.push(
    ws.on('trade.signal', (data) => {
      if (data.event === 'new') {
        // 新信号到来，刷新列表
        loadSignals()
      } else if (data.event === 'approved' || data.event === 'rejected') {
        // 信号状态变更，刷新列表
        loadSignals()
      }
    })
  )

  ws.connect()
  ws.subscribe('trade.*')
}
</script>

<style scoped>
.trade-signal-page {
  animation: fadeIn 0.3s ease;
}
@keyframes fadeIn { from { opacity: 0; transform: translateY(10px); } to { opacity: 1; transform: translateY(0); } }
.ws-indicator {
  display: inline-block;
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: #f56c6c;
  margin-right: 8px;
}
.ws-indicator.connected {
  background: #67c23a;
}
</style>
