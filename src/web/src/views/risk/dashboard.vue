<template>
  <div class="risk-dashboard">
    <!-- 连接状态指示 -->
    <div class="ws-status" :class="{ connected: wsConnected }">
      <span class="ws-dot"></span>
      {{ wsConnected ? '实时连接' : '离线模式' }}
    </div>

    <!-- 第一行：核心指标卡片 -->
    <el-row :gutter="16">
      <el-col :span="6">
        <el-card shadow="hover">
          <template #header><span>N值状态</span></template>
          <el-statistic title="当前N值" :value="nValue.current" suffix="元" />
          <el-statistic title="N值比例" :value="(nValue.ratio * 100).toFixed(1)" suffix="%" style="margin-top: 12px" />
          <el-tag :type="nValue.is_reduced ? 'danger' : 'success'" style="margin-top: 8px">
            {{ nValue.is_reduced ? '已缩减至5%' : '正常10%' }}
          </el-tag>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card shadow="hover">
          <template #header><span>熔断状态</span></template>
          <el-statistic title="当前级别" :value="circuitBreaker.level" />
          <el-statistic title="账号回撤" :value="(circuitBreaker.account_dd * 100).toFixed(2)" suffix="%" style="margin-top: 12px" />
          <el-statistic title="计划回撤" :value="(circuitBreaker.plan_dd * 100).toFixed(2)" suffix="%" style="margin-top: 12px" />
          <el-tag :type="circuitBreaker.level === 'normal' ? 'success' : 'danger'" style="margin-top: 8px">
            {{ circuitBreaker.level === 'normal' ? '正常' : '熔断中' }}
          </el-tag>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card shadow="hover">
          <template #header><span>月度开仓频率</span></template>
          <el-statistic title="本月开仓次数" :value="monthlyFreq.count" />
          <el-statistic title="上限" :value="monthlyFreq.max" suffix="次" style="margin-top: 12px" />
          <el-progress :percentage="(monthlyFreq.count / monthlyFreq.max * 100)" :status="monthlyFreq.count >= monthlyFreq.max ? 'exception' : ''" style="margin-top: 8px" />
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card shadow="hover">
          <template #header><span>盈亏比筛选</span></template>
          <el-statistic title="当前盈亏比" :value="profitRatio.ratio.toFixed(2)" suffix=":1" />
          <el-statistic title="最低要求" :value="1.5" suffix=":1" style="margin-top: 12px" />
          <el-tag :type="profitRatio.is_valid ? 'success' : 'danger'" style="margin-top: 8px">
            {{ profitRatio.is_valid ? '通过' : '不满足' }}
          </el-tag>
        </el-card>
      </el-col>
    </el-row>

    <!-- 第二行：止损监控 + 交易时段 -->
    <el-row :gutter="16" style="margin-top: 16px">
      <el-col :span="12">
        <el-card shadow="hover">
          <template #header><span>止损监控</span></template>
          <el-table :data="stopLossMonitor" stripe max-height="300">
            <el-table-column prop="symbol" label="品种" width="100" />
            <el-table-column prop="direction" label="方向" width="80" />
            <el-table-column prop="entry_price" label="入场价" width="100" />
            <el-table-column prop="current_price" label="现价" width="100" />
            <el-table-column prop="stop_loss" label="止损价" width="100" />
            <el-table-column prop="pnl_pct" label="盈亏%" width="100">
              <template #default="{ row }">
                <span :style="{ color: row.pnl_pct >= 0 ? '#67C23A' : '#F56C6C' }">
                  {{ row.pnl_pct >= 0 ? '+' : '' }}{{ row.pnl_pct.toFixed(2) }}%
                </span>
              </template>
            </el-table-column>
            <el-table-column label="止损状态" width="100">
              <template #default="{ row }">
                <el-tag :type="row.pnl_pct > 0 ? 'success' : row.pnl_pct > -3 ? 'warning' : 'danger'" size="small">
                  {{ row.pnl_pct > 0 ? '保本止损' : row.pnl_pct > -3 ? '追踪中' : '接近止损' }}
                </el-tag>
              </template>
            </el-table-column>
          </el-table>
        </el-card>
      </el-col>
      <el-col :span="12">
        <el-card shadow="hover">
          <template #header><span>交易时段状态</span></template>
          <el-descriptions :column="1" border>
            <el-descriptions-item label="期货夜盘">
              <el-tag :type="silentPeriod.futures_night ? 'danger' : 'success'">
                {{ silentPeriod.futures_night ? '静默期(21:00-05:00)' : '正常交易' }}
              </el-tag>
            </el-descriptions-item>
            <el-descriptions-item label="期货早盘集合竞价">
              <el-tag :type="silentPeriod.futures_morning ? 'danger' : 'success'">
                {{ silentPeriod.futures_morning ? '静默期(09:00-09:05)' : '正常交易' }}
              </el-tag>
            </el-descriptions-item>
            <el-descriptions-item label="股票集合竞价">
              <el-tag :type="silentPeriod.stock_morning ? 'danger' : 'success'">
                {{ silentPeriod.stock_morning ? '静默期(09:15-09:25)' : '正常交易' }}
              </el-tag>
            </el-descriptions-item>
          </el-descriptions>
        </el-card>
      </el-col>
    </el-row>

    <!-- 第三行：板块敞口 + 绩效雷达 -->
    <el-row :gutter="16" style="margin-top: 16px">
      <el-col :span="12">
        <el-card shadow="hover">
          <template #header><span>板块敞口（20%上限）</span></template>
          <div ref="sectorChart" style="height: 300px"></div>
        </el-card>
      </el-col>
      <el-col :span="12">
        <el-card shadow="hover">
          <template #header><span>绩效雷达图</span></template>
          <div ref="radarChart" style="height: 300px"></div>
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted, onUnmounted, nextTick } from 'vue'
import { ElNotification } from 'element-plus'
import axios from 'axios'
import * as echarts from 'echarts'
import { getMonitorWs } from '../../utils/websocket'

const nValue = reactive({ current: 0, ratio: 0.10, is_reduced: false })
const circuitBreaker = reactive({ level: 'normal', account_dd: 0, plan_dd: 0 })
const monthlyFreq = reactive({ count: 0, max: 10 })
const profitRatio = reactive({ ratio: 0, is_valid: false })
const stopLossMonitor = ref([])
const silentPeriod = reactive({ futures_night: false, futures_morning: false, stock_morning: false })
const sectorChart = ref(null)
const radarChart = ref(null)
const wsConnected = ref(false)
let timer = null
let sectorChartInstance = null
let radarChartInstance = null
let wsUnsubscribers = []

const loadData = async () => {
  try {
    const res = await axios.get('/api/v1/risk/dashboard')
    if (res.data?.data) {
      Object.assign(nValue, res.data.data.n_value || {})
      Object.assign(circuitBreaker, res.data.data.circuit_breaker || {})
      Object.assign(monthlyFreq, res.data.data.monthly_freq || {})
      Object.assign(profitRatio, res.data.data.profit_ratio || {})
      stopLossMonitor.value = res.data.data.stop_loss_monitor || []
      await nextTick()
      renderSectorChart(res.data.data.sector_exposure || {})
      renderRadarChart(res.data.data.performance_radar || {})
    }
  } catch (e) {
    console.error('加载风控数据失败:', e)
  }

  const now = new Date()
  const h = now.getHours(), m = now.getMinutes()
  silentPeriod.futures_night = (h >= 21 || h < 5)
  silentPeriod.futures_morning = (h === 9 && m < 5)
  silentPeriod.stock_morning = (h === 9 && m >= 15 && m < 25)
}

const renderSectorChart = (data) => {
  if (!sectorChart.value) return
  if (!sectorChartInstance) {
    sectorChartInstance = echarts.init(sectorChart.value)
  }
  const sectors = Object.keys(data)
  const values = sectors.map(s => (data[s].usage_ratio * 100).toFixed(1))

  sectorChartInstance.setOption({
    tooltip: { trigger: 'axis' },
    xAxis: { type: 'category', data: sectors },
    yAxis: { type: 'value', max: 100, axisLabel: { formatter: '{value}%' } },
    series: [{
      type: 'bar',
      data: values,
      itemStyle: {
        color: (params) => params.value > 80 ? '#F56C6C' : params.value > 50 ? '#E6A23C' : '#67C23A'
      }
    }],
    grid: { left: 60, right: 20, top: 20, bottom: 30 }
  })
}

const renderRadarChart = (data) => {
  if (!radarChart.value) return
  if (!radarChartInstance) {
    radarChartInstance = echarts.init(radarChart.value)
  }
  radarChartInstance.setOption({
    tooltip: {},
    radar: {
      indicator: [
        { name: '胜率', max: 30 },
        { name: '盈亏比', max: 20 },
        { name: '回撤控制', max: 20 },
        { name: '操作频率', max: 15 },
        { name: '提现比例', max: 15 }
      ]
    },
    series: [{
      type: 'radar',
      data: [{
        value: [
          data.win_rate_score || 0,
          data.profit_ratio_score || 0,
          data.drawdown_score || 0,
          data.frequency_score || 0,
          data.withdrawal_score || 0
        ],
        name: '绩效评分'
      }]
    }]
  })
}

const setupWebSocket = () => {
  const ws = getMonitorWs()

  ws.on('ws:connected', () => { wsConnected.value = true })
  ws.on('ws:disconnected', () => { wsConnected.value = false })

  // 订阅风控仪表盘实时更新
  wsUnsubscribers.push(
    ws.on('risk.dashboard', (data) => {
      if (data.n_value) Object.assign(nValue, data.n_value)
      if (data.circuit_breaker) Object.assign(circuitBreaker, data.circuit_breaker)
      if (data.monthly_freq) Object.assign(monthlyFreq, data.monthly_freq)
      if (data.profit_ratio) Object.assign(profitRatio, data.profit_ratio)
      if (data.stop_loss_monitor) stopLossMonitor.value = data.stop_loss_monitor
    })
  )

  // 订阅熔断状态变更
  wsUnsubscribers.push(
    ws.on('risk.circuit_breaker', (data) => {
      if (data.level) circuitBreaker.level = data.level
      if (data.account_dd != null) circuitBreaker.account_dd = data.account_dd
      if (data.plan_dd != null) circuitBreaker.plan_dd = data.plan_dd
    })
  )

  // 订阅风控告警
  wsUnsubscribers.push(
    ws.on('risk.alert', (data) => {
      ElNotification({
        title: '风控告警',
        message: data.message || '检测到风控事件',
        type: 'warning',
        duration: 5000
      })
    })
  )

  ws.connect()
  ws.subscribe('risk.*')
}

onMounted(() => {
  loadData()
  // REST 轮询作为 WebSocket 断线时的降级方案（60秒间隔）
  timer = setInterval(loadData, 60000)
  setupWebSocket()
  window.addEventListener('resize', () => {
    sectorChartInstance?.resize()
    radarChartInstance?.resize()
  })
})
onUnmounted(() => {
  if (timer) clearInterval(timer)
  sectorChartInstance?.dispose()
  radarChartInstance?.dispose()
  // 清理 WebSocket 订阅
  wsUnsubscribers.forEach(unsub => unsub())
  wsUnsubscribers = []
})
</script>

<style scoped>
.risk-dashboard .el-card { margin-bottom: 16px; }
.ws-status {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 4px 12px;
  border-radius: 12px;
  font-size: 12px;
  background: #fef0f0;
  color: #f56c6c;
  margin-bottom: 12px;
}
.ws-status.connected {
  background: #f0f9eb;
  color: #67c23a;
}
.ws-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: currentColor;
}
</style>
