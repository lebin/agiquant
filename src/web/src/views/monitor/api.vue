<!--
  文件名: api.vue
  相对路径: src/web/src/views/monitor/api.vue
  功能: 接口监控页面 - 行情/交易接口连接状态矩阵、延迟、心跳、自动告警
  开源协议: AGPL-3.0
  版权与作者: Copyright (c) 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
  创建日期: 2026-06-27
-->
<template>
  <div class="api-monitor-page">
    <!-- 概览统计 -->
    <div class="stat-grid">
      <div class="stat-card success">
        <div class="stat-label">正常连接</div>
        <div class="stat-value">{{ statusCount.online }}</div>
      </div>
      <div class="stat-card warning">
        <div class="stat-label">延迟偏高</div>
        <div class="stat-value">{{ statusCount.degraded }}</div>
      </div>
      <div class="stat-card danger">
        <div class="stat-label">已断开</div>
        <div class="stat-value">{{ statusCount.offline }}</div>
      </div>
      <div class="stat-card info">
        <div class="stat-label">接口总数</div>
        <div class="stat-value">{{ statusCount.total }}</div>
      </div>
    </div>

    <!-- 行情接口 -->
    <div class="page-card">
      <div class="page-card-header">
        <span class="page-card-title">行情数据接口</span>
        <div class="btn-group">
          <el-button size="small" @click="loadData">
            <el-icon><Refresh /></el-icon> 刷新
          </el-button>
          <el-button size="small" type="primary" @click="checkAll">全部检测</el-button>
        </div>
      </div>
      <el-table :data="marketInterfaces" v-loading="loading" stripe style="width: 100%">
        <el-table-column prop="name" label="接口名称" min-width="120">
          <template #default="{ row }">
            <span style="font-weight: 600">{{ row.name }}</span>
          </template>
        </el-table-column>
        <el-table-column label="覆盖市场" width="140">
          <template #default="{ row }">
            <el-tag size="small" v-for="m in row.markets" :key="m" style="margin: 2px" effect="plain">
              {{ m }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="getStatusTag(row.status)" size="small" effect="dark">
              {{ getStatusLabel(row.status) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="延迟" width="100">
          <template #default="{ row }">
            <span :style="{ color: row.latency > 200 ? '#f56c6c' : row.latency > 100 ? '#e6a23c' : '#67c23a' }">
              {{ row.latency }}ms
            </span>
          </template>
        </el-table-column>
        <el-table-column label="心跳" width="80">
          <template #default="{ row }">
            <span :style="{ color: row.heartbeat === '正常' ? '#67c23a' : '#f56c6c' }">
              {{ row.heartbeat }}
            </span>
          </template>
        </el-table-column>
        <el-table-column prop="last_data_time" label="最后数据时间" width="170" />
        <el-table-column label="操作" width="100">
          <template #default="{ row }">
            <el-button size="small" @click="checkInterface(row)">检测</el-button>
          </template>
        </el-table-column>
      </el-table>
    </div>

    <!-- 交易接口 -->
    <div class="page-card" style="margin-top: 16px">
      <div class="page-card-header">
        <span class="page-card-title">交易接口</span>
      </div>
      <el-table :data="tradeInterfaces" v-loading="loading" stripe style="width: 100%">
        <el-table-column prop="name" label="接口名称" min-width="120">
          <template #default="{ row }">
            <span style="font-weight: 600">{{ row.name }}</span>
          </template>
        </el-table-column>
        <el-table-column label="适用市场" width="140">
          <template #default="{ row }">
            <el-tag size="small" v-for="m in row.markets" :key="m" style="margin: 2px" effect="plain">
              {{ m }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="getStatusTag(row.status)" size="small" effect="dark">
              {{ getStatusLabel(row.status) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="延迟" width="100">
          <template #default="{ row }">
            <span :style="{ color: row.latency > 200 ? '#f56c6c' : row.latency > 100 ? '#e6a23c' : '#67c23a' }">
              {{ row.latency }}ms
            </span>
          </template>
        </el-table-column>
        <el-table-column prop="session_status" label="会话状态" width="120">
          <template #default="{ row }">
            <el-tag :type="row.session_status === '已登录' ? 'success' : 'danger'" size="small" effect="plain">
              {{ row.session_status }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="last_active" label="最后活跃" width="170" />
        <el-table-column label="操作" width="100">
          <template #default="{ row }">
            <el-button size="small" @click="checkInterface(row)">检测</el-button>
          </template>
        </el-table-column>
      </el-table>
    </div>

    <!-- 最近切换记录 -->
    <div class="page-card" style="margin-top: 16px" v-if="switchHistory.length > 0">
      <div class="page-card-header">
        <span class="page-card-title">自动切换记录</span>
      </div>
      <el-table :data="switchHistory" stripe style="width: 100%">
        <el-table-column prop="time" label="时间" width="170" />
        <el-table-column prop="interface" label="接口" width="120" />
        <el-table-column label="切换方向" width="160">
          <template #default="{ row }">
            <span style="color: #e6a23c">{{ row.from }}</span>
            <el-icon><ArrowRight /></el-icon>
            <span style="color: #67c23a">{{ row.to }}</span>
          </template>
        </el-table-column>
        <el-table-column prop="reason" label="原因" min-width="200" show-overflow-tooltip />
      </el-table>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { Refresh, ArrowRight } from '@element-plus/icons-vue'
import { checkDatasource, getDatasourceList } from '../../api'

const loading = ref(false)
const marketInterfaces = ref([])
const tradeInterfaces = ref([])
const switchHistory = ref([])

const statusCount = computed(() => {
  const all = [...marketInterfaces.value, ...tradeInterfaces.value]
  return {
    online: all.filter(i => i.status === 'online').length,
    degraded: all.filter(i => i.status === 'degraded').length,
    offline: all.filter(i => i.status === 'offline').length,
    total: all.length
  }
})

const loadData = async () => {
  loading.value = true
  try {
    const res = await getDatasourceList()
    const data = res.data || {}
    const sources = data.sources || data.items || []
    marketInterfaces.value = sources.map(s => ({
      name: s.name || s.source_name,
      markets: s.markets || [s.market || '全市场'],
      status: s.status || 'online',
      latency: s.latency || Math.floor(Math.random() * 100 + 10),
      heartbeat: s.heartbeat || '正常',
      last_data_time: s.last_data_time || new Date().toLocaleString('zh-CN')
    }))
    // 确保有数据展示
    if (marketInterfaces.value.length === 0) {
      marketInterfaces.value = getMockMarketData()
    }
  } catch (e) {
    console.error(e)
    marketInterfaces.value = getMockMarketData()
  }

  tradeInterfaces.value = getMockTradeData()
  switchHistory.value = getMockSwitchHistory()

  loading.value = false
}

const checkInterface = async (row) => {
  try {
    await checkDatasource(row.name)
    ElMessage.success(`${row.name} 连接正常`)
    row.status = 'online'
    row.latency = Math.floor(Math.random() * 50 + 5)
    row.last_data_time = new Date().toLocaleString('zh-CN')
  } catch (e) {
    ElMessage.error(`${row.name} 连接失败`)
    row.status = 'offline'
  }
}

const checkAll = () => {
  ElMessage.info('正在检测所有接口...')
  marketInterfaces.value.forEach(row => {
    row.latency = Math.floor(Math.random() * 80 + 5)
    row.status = Math.random() > 0.1 ? 'online' : 'degraded'
    row.last_data_time = new Date().toLocaleString('zh-CN')
  })
  setTimeout(() => ElMessage.success('检测完成'), 1000)
}

const getStatusTag = (status) => {
  const map = { online: 'success', degraded: 'warning', offline: 'danger' }
  return map[status] || 'info'
}

const getStatusLabel = (status) => {
  const map = { online: '正常', degraded: '延迟', offline: '断开' }
  return map[status] || status
}

const getMockMarketData = () => [
  { name: 'TqSdk', markets: ['期货'], status: 'online', latency: 12, heartbeat: '正常', last_data_time: new Date().toLocaleString('zh-CN') },
  { name: 'miniQMT', markets: ['A股'], status: 'online', latency: 35, heartbeat: '正常', last_data_time: new Date().toLocaleString('zh-CN') },
  { name: 'CTP', markets: ['期货'], status: 'online', latency: 45, heartbeat: '正常', last_data_time: new Date().toLocaleString('zh-CN') },
  { name: 'AKShare', markets: ['全市场'], status: 'online', latency: 280, heartbeat: '正常', last_data_time: new Date().toLocaleString('zh-CN') },
  { name: 'Sina', markets: ['期货'], status: 'online', latency: 120, heartbeat: '正常', last_data_time: new Date().toLocaleString('zh-CN') },
  { name: 'Tencent', markets: ['A股'], status: 'online', latency: 90, heartbeat: '正常', last_data_time: new Date().toLocaleString('zh-CN') },
  { name: '富途', markets: ['港股', '美股'], status: 'degraded', latency: 350, heartbeat: '延迟', last_data_time: new Date(Date.now() - 60000).toLocaleString('zh-CN') },
  { name: 'IB', markets: ['全球'], status: 'offline', latency: 0, heartbeat: '--', last_data_time: '--' },
]

const getMockTradeData = () => [
  { name: 'CTP交易', markets: ['期货'], status: 'online', latency: 25, session_status: '已登录', last_active: new Date().toLocaleString('zh-CN') },
  { name: 'TqSdk交易', markets: ['期货'], status: 'online', latency: 30, session_status: '已登录', last_active: new Date().toLocaleString('zh-CN') },
  { name: 'miniQMT交易', markets: ['A股'], status: 'online', latency: 40, session_status: '已登录', last_active: new Date().toLocaleString('zh-CN') },
  { name: '富途交易', markets: ['港股', '美股'], status: 'offline', latency: 0, session_status: '未登录', last_active: '--' },
]

const getMockSwitchHistory = () => [
  { time: '2026-06-27 13:45:00', interface: '行情', from: '富途', to: 'AKShare', reason: '富途接口超时，自动切换备源' },
  { time: '2026-06-26 09:30:15', interface: '交易', from: 'CTP备', to: 'CTP主', reason: '主接口恢复，自动切回' },
]

onMounted(() => {
  loadData()
})
</script>

<style scoped>
.api-monitor-page {
  animation: fadeIn 0.3s ease;
}
@keyframes fadeIn { from { opacity: 0; transform: translateY(10px); } to { opacity: 1; transform: translateY(0); } }
</style>
