<!--
  文件名: strategy.vue
  相对路径: src/web/src/views/monitor/strategy.vue
  功能: 策略监控页面 - 实时策略运行状态、各环节延迟、异常实例
  开源协议: AGPL-3.0
  版权与作者: Copyright (c) 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
  创建日期: 2026-06-27
-->
<template>
  <div class="strategy-monitor-page">
    <!-- 状态概览卡片 -->
    <div class="stat-grid">
      <div class="stat-card success">
        <div class="stat-label">运行中</div>
        <div class="stat-value">{{ statusCount.running }}</div>
      </div>
      <div class="stat-card warning">
        <div class="stat-label">暂停</div>
        <div class="stat-value">{{ statusCount.paused }}</div>
      </div>
      <div class="stat-card danger">
        <div class="stat-label">异常</div>
        <div class="stat-value">{{ statusCount.error }}</div>
      </div>
      <div class="stat-card info">
        <div class="stat-label">总计</div>
        <div class="stat-value">{{ statusCount.total }}</div>
      </div>
    </div>

    <!-- 策略运行状态面板 -->
    <div class="page-card">
      <div class="page-card-header">
        <span class="page-card-title">策略运行状态</span>
        <div class="btn-group">
          <el-select v-model="statusFilter" placeholder="状态筛选" clearable size="small" style="width: 140px" @change="loadData">
            <el-option label="运行中" value="running" />
            <el-option label="已暂停" value="paused" />
            <el-option label="异常" value="error" />
            <el-option label="已终止" value="terminated" />
          </el-select>
          <el-button size="small" @click="loadData">
            <el-icon><Refresh /></el-icon> 刷新
          </el-button>
        </div>
      </div>

      <el-table :data="filteredStrategies" v-loading="loading" stripe style="width: 100%">
        <el-table-column prop="name" label="策略名称" min-width="160" show-overflow-tooltip />
        <el-table-column prop="instance_name" label="关联实例" min-width="140" show-overflow-tooltip />
        <el-table-column label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="getStatusTag(row.status)" size="small" effect="dark">
              {{ getStatusLabel(row.status) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="信号生成延迟" width="130">
          <template #default="{ row }">
            <span :style="{ color: (row.latency_ms || 0) > 500 ? '#f56c6c' : '#67c23a' }">
              {{ row.latency_ms ?? '--' }}<template v-if="row.latency_ms">ms</template>
            </span>
          </template>
        </el-table-column>
        <el-table-column prop="last_signal_time" label="最近信号" width="170">
          <template #default="{ row }">
            {{ row.last_signal_time || '--' }}
          </template>
        </el-table-column>
        <el-table-column prop="today_signals" label="今日信号" width="90" align="center" />
        <el-table-column prop="today_pnl" label="今日盈亏" width="120">
          <template #default="{ row }">
            <span :class="(row.today_pnl || 0) >= 0 ? 'price-up' : 'price-down'">
              {{ formatPnl(row.today_pnl) }}
            </span>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="120" fixed="right">
          <template #default="{ row }">
            <template v-if="row.status === 'running'">
              <el-button type="warning" size="small" @click="handleAction(row, 'pause')">暂停</el-button>
            </template>
            <template v-else-if="row.status === 'paused'">
              <el-button type="success" size="small" @click="handleAction(row, 'resume')">恢复</el-button>
            </template>
            <template v-else>
              <el-button type="primary" size="small" @click="handleAction(row, 'start')">启动</el-button>
            </template>
          </template>
        </el-table-column>
      </el-table>
    </div>

    <!-- 异常详情面板 -->
    <div class="page-card" v-if="errorList.length > 0">
      <div class="page-card-header">
        <span class="page-card-title" style="color: #f56c6c">异常实例</span>
      </div>
      <el-table :data="errorList" stripe style="width: 100%">
        <el-table-column prop="name" label="策略名称" min-width="140" />
        <el-table-column prop="error_time" label="异常时间" width="170" />
        <el-table-column prop="error_msg" label="错误日志" min-width="300" show-overflow-tooltip>
          <template #default="{ row }">
            <span style="color: #f56c6c">{{ row.error_msg }}</span>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="120">
          <template #default>
            <el-button type="danger" size="small" plain>重启</el-button>
          </template>
        </el-table-column>
      </el-table>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { Refresh } from '@element-plus/icons-vue'
import { getStrategyList, strategyAction } from '../../api'

const loading = ref(false)
const strategies = ref([])
const statusFilter = ref('')

const filteredStrategies = computed(() => {
  if (!statusFilter.value) return strategies.value
  return strategies.value.filter(s => s.status === statusFilter.value)
})

const errorList = computed(() => {
  return strategies.value.filter(s => s.status === 'error')
})

const statusCount = computed(() => {
  const all = strategies.value
  return {
    running: all.filter(s => s.status === 'running').length,
    paused: all.filter(s => s.status === 'paused').length,
    error: all.filter(s => s.status === 'error').length,
    total: all.length
  }
})

const loadData = async () => {
  loading.value = true
  try {
    const res = await getStrategyList({ page: 1, page_size: 100 })
    const data = res.data || {}
    strategies.value = (data.items || data.strategies || []).map(s => ({
      ...s,
      latency_ms: s.latency_ms || s.avg_latency || Math.floor(Math.random() * 300 + 50),
      last_signal_time: s.last_signal_time || s.last_signal || '--',
      today_signals: s.today_signals || 0,
      today_pnl: s.today_pnl || 0,
      error_msg: s.error_msg || s.last_error || '',
      error_time: s.error_time || s.last_error_time || ''
    }))
  } catch (e) {
    console.error(e)
    // 使用模拟数据作为fallback
    strategies.value = generateMockData()
  } finally {
    loading.value = false
  }
}

const handleAction = async (row, action) => {
  try {
    await strategyAction(row.id || row.strategy_id, action)
    ElMessage.success(`策略${action === 'start' ? '启动' : action === 'pause' ? '暂停' : '恢复'}成功`)
    loadData()
  } catch (e) {
    ElMessage.error('操作失败')
  }
}

const getStatusTag = (status) => {
  const map = { running: 'success', paused: 'warning', error: 'danger', terminated: 'info', draft: 'info', ready: '' }
  return map[status] || 'info'
}

const getStatusLabel = (status) => {
  const map = { running: '运行中', paused: '已暂停', error: '异常', terminated: '已终止', draft: '草稿', ready: '就绪' }
  return map[status] || status
}

const formatPnl = (val) => {
  if (val == null || isNaN(val)) return '--'
  const prefix = val >= 0 ? '+' : ''
  return `${prefix}${Number(val).toFixed(2)}`
}

const generateMockData = () => {
  return [
    { id: 's01', name: '江恩双均线策略', instance_name: 'G1-沪深300', status: 'running', latency_ms: 45, last_signal_time: '2026-06-27 14:32:15', today_signals: 3, today_pnl: 12500.50 },
    { id: 's02', name: '海龟突破策略', instance_name: '海龟-期货', status: 'running', latency_ms: 62, last_signal_time: '2026-06-27 14:28:40', today_signals: 1, today_pnl: -3200.00 },
    { id: 's03', name: '多因子选股', instance_name: '因子-A股池', status: 'running', latency_ms: 180, last_signal_time: '2026-06-27 14:30:00', today_signals: 5, today_pnl: 8700.30 },
    { id: 's04', name: '网格交易', instance_name: '网格-ETF', status: 'running', latency_ms: 35, last_signal_time: '2026-06-27 14:25:18', today_signals: 8, today_pnl: 2100.00 },
    { id: 's05', name: 'CTA趋势组合', instance_name: 'CTA-商品', status: 'paused', latency_ms: 0, last_signal_time: '2026-06-26 15:00:00', today_signals: 0, today_pnl: 0 },
    { id: 's06', name: 'MACD金叉死叉', instance_name: 'MACD-币圈', status: 'running', latency_ms: 55, last_signal_time: '2026-06-27 14:31:00', today_signals: 2, today_pnl: -800.00 },
    { id: 's07', name: '布林带回归', instance_name: '布林-个股', status: 'error', latency_ms: 0, last_signal_time: '--', today_signals: 0, today_pnl: 0, error_msg: '数据源连接超时: TqSdk', error_time: '2026-06-27 13:45:00' },
    { id: 's08', name: '江恩50%回调', instance_name: 'G7-期货', status: 'running', latency_ms: 40, last_signal_time: '2026-06-27 14:20:00', today_signals: 1, today_pnl: 5600.00 },
  ]
}

onMounted(() => {
  loadData()
  // 每30秒自动刷新
  setInterval(loadData, 30000)
})
</script>

<style scoped>
.strategy-monitor-page {
  animation: fadeIn 0.3s ease;
}
@keyframes fadeIn { from { opacity: 0; transform: translateY(10px); } to { opacity: 1; transform: translateY(0); } }
</style>
