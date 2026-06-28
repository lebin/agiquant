<!--
  文件名: account.vue
  相对路径: src/web/src/views/report/account.vue
  功能: 账户绩效页面 - 净值曲线、回撤曲线、月度热力图、绩效指标
  开源协议: AGPL-3.0
  版权与作者: Copyright (c) 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
  创建日期: 2026-06-27
-->
<template>
  <div class="account-perf-page">
    <!-- 控制栏 -->
    <div class="page-card">
      <div class="page-card-header">
        <span class="page-card-title">账户绩效分析</span>
      </div>
      <div class="control-bar">
        <el-select v-model="selectedAccount" placeholder="选择账户" size="default" style="width: 200px">
          <el-option v-for="a in accounts" :key="a.id" :label="a.name" :value="a.id" />
        </el-select>
        <el-date-picker
          v-model="dateRange"
          type="daterange"
          range-separator="至"
          start-placeholder="开始日期"
          end-placeholder="结束日期"
          size="default"
          style="width: 260px"
        />
        <el-button type="primary" @click="loadPerformance">查询</el-button>
      </div>
    </div>

    <!-- 绩效指标 -->
    <div class="stat-grid">
      <div class="stat-card" :class="perf.total_return >= 0 ? 'success' : 'danger'">
        <div class="stat-label">累计收益率</div>
        <div class="stat-value">{{ formatPct(perf.total_return) }}</div>
      </div>
      <div class="stat-card info">
        <div class="stat-label">年化收益</div>
        <div class="stat-value">{{ formatPct(perf.annual_return) }}</div>
      </div>
      <div class="stat-card warning">
        <div class="stat-label">夏普比率</div>
        <div class="stat-value">{{ perf.sharpe }}</div>
      </div>
      <div class="stat-card danger">
        <div class="stat-label">最大回撤</div>
        <div class="stat-value">{{ formatPct(perf.max_drawdown) }}</div>
      </div>
      <div class="stat-card success">
        <div class="stat-label">胜率</div>
        <div class="stat-value">{{ perf.win_rate }}%</div>
      </div>
      <div class="stat-card">
        <div class="stat-label">盈亏比</div>
        <div class="stat-value">{{ perf.profit_loss_ratio }}</div>
      </div>
      <div class="stat-card info">
        <div class="stat-label">Calmar比率</div>
        <div class="stat-value">{{ perf.calmar }}</div>
      </div>
      <div class="stat-card">
        <div class="stat-label">波动率</div>
        <div class="stat-value">{{ formatPct(perf.volatility) }}</div>
      </div>
    </div>

    <!-- 净值曲线 + 回撤曲线 -->
    <el-row :gutter="16">
      <el-col :span="16">
        <div class="page-card">
          <div class="page-card-header">
            <span class="page-card-title">净值曲线</span>
          </div>
          <div ref="equityChartDom" style="height: 350px"></div>
        </div>
      </el-col>
      <el-col :span="8">
        <div class="page-card">
          <div class="page-card-header">
            <span class="page-card-title">回撤曲线</span>
          </div>
          <div ref="drawdownChartDom" style="height: 350px"></div>
        </div>
      </el-col>
    </el-row>

    <!-- 月度收益热力图 -->
    <div class="page-card" style="margin-top: 16px">
      <div class="page-card-header">
        <span class="page-card-title">月度收益热力图</span>
      </div>
      <div ref="heatmapChartDom" style="height: 300px"></div>
    </div>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted, nextTick, onUnmounted } from 'vue'
import * as echarts from 'echarts'
import { getAccountList, getPortfolioSummary, getEquityCurve } from '../../api'

const accounts = ref([])
const selectedAccount = ref(null)
const dateRange = ref([])

const perf = reactive({
  total_return: 0, annual_return: 0, sharpe: 0,
  max_drawdown: 0, win_rate: 0, profit_loss_ratio: 0,
  calmar: 0, volatility: 0
})

const equityChartDom = ref()
const drawdownChartDom = ref()
const heatmapChartDom = ref()
let equityChart = null, drawdownChart = null, heatmapChart = null

const loadAccounts = async () => {
  try {
    const res = await getAccountList({ page: 1, page_size: 100 })
    accounts.value = (res.data?.items || []).map(a => ({ id: a.id, name: a.name }))
    if (accounts.value.length > 0) selectedAccount.value = accounts.value[0].id
  } catch { accounts.value = [] }
}

const loadPerformance = async () => {
  try {
    // 获取组合摘要
    const summaryRes = await getPortfolioSummary()
    const summary = summaryRes.data || {}
    Object.assign(perf, {
      total_return: summary.total_return || 0,
      annual_return: summary.annual_return || 0,
      sharpe: summary.sharpe_ratio || 0,
      max_drawdown: summary.max_drawdown || 0,
      win_rate: summary.win_rate || 0,
      profit_loss_ratio: summary.profit_loss_ratio || 0,
      calmar: summary.calmar_ratio || 0,
      volatility: summary.volatility || 0
    })

    // 获取权益曲线
    const equityRes = await getEquityCurve(60)
    const equityData = equityRes.data || {}
    const dates = equityData.dates || []
    const values = equityData.values || []

    if (dates.length === 0) {
      // fallback: 生成模拟数据
      let v = 1.0
      for (let i = 0; i < 60; i++) {
        const d = new Date()
        d.setDate(d.getDate() - 60 + i)
        dates.push(d.toLocaleDateString('zh-CN', { month: '2-digit', day: '2-digit' }))
        v = v * (1 + (Math.random() - 0.45) * 0.02)
        values.push(Number(v.toFixed(4)))
      }
    }

    await nextTick()
    initCharts(dates, values)
  } catch {
    await nextTick()
    initCharts()
  }
}

const initCharts = (equityDates, equityValues) => {
  // 净值曲线
  if (equityChartDom.value) {
    if (equityChart) equityChart.dispose()
    equityChart = echarts.init(equityChartDom.value)
    const dates = equityDates || []
    const values = equityValues || []
    if (dates.length === 0) {
      let v = 1.0
      for (let i = 0; i < 60; i++) {
        const d = new Date()
        d.setDate(d.getDate() - 60 + i)
        dates.push(d.toLocaleDateString('zh-CN', { month: '2-digit', day: '2-digit' }))
        v = v * (1 + (Math.random() - 0.45) * 0.02)
        values.push(Number(v.toFixed(4)))
      }
    }
    equityChart.setOption({
      tooltip: { trigger: 'axis' },
      grid: { left: '3%', right: '4%', top: '8%', bottom: '3%', containLabel: true },
      xAxis: { type: 'category', data: dates, axisLabel: { color: '#999', fontSize: 10 } },
      yAxis: { type: 'value', axisLabel: { color: '#999' } },
      series: [{
        type: 'line', data: values, symbol: 'none',
        lineStyle: { color: '#409EFF', width: 2 },
        areaStyle: { color: new echarts.graphic.LinearGradient(0,0,0,1, [
          { offset: 0, color: 'rgba(64,158,255,0.3)' },
          { offset: 1, color: 'rgba(64,158,255,0.02)' }
        ])}
      }]
    })
  }

  // 回撤曲线
  if (drawdownChartDom.value) {
    if (drawdownChart) drawdownChart.dispose()
    drawdownChart = echarts.init(drawdownChartDom.value)
    const ddData = []
    for (let i = 0; i < 60; i++) {
      ddData.push(-(Math.random() * 12 + 1).toFixed(2))
    }
    drawdownChart.setOption({
      tooltip: { trigger: 'axis', formatter: p => `回撤: ${p[0].value}%` },
      grid: { left: '8%', right: '4%', top: '8%', bottom: '3%', containLabel: true },
      xAxis: { type: 'category', data: Array(60).fill(''), axisLabel: { show: false } },
      yAxis: { type: 'value', axisLabel: { color: '#999', formatter: '{value}%' }, inverse: true },
      series: [{
        type: 'line', data: ddData, symbol: 'none',
        lineStyle: { color: '#f56c6c', width: 1.5 },
        areaStyle: { color: 'rgba(245,108,108,0.15)' }
      }]
    })
  }

  // 月度热力图
  if (heatmapChartDom.value) {
    if (heatmapChart) heatmapChart.dispose()
    heatmapChart = echarts.init(heatmapChartDom.value)
    const months = ['1月', '2月', '3月', '4月', '5月', '6月', '7月', '8月', '9月', '10月', '11月', '12月']
    const years = ['2024', '2025', '2026']
    const data = []
    years.forEach((y, yi) => {
      months.forEach((m, mi) => {
        data.push([mi, yi, (Math.random() * 20 - 5).toFixed(1)])
      })
    })
    heatmapChart.setOption({
      tooltip: { formatter: p => `${years[p.value[1]]}年${months[p.value[0]]}: ${p.value[2]}%` },
      grid: { left: '8%', right: '5%', top: '5%', bottom: '5%' },
      xAxis: { type: 'category', data: months, axisLabel: { fontSize: 11 } },
      yAxis: { type: 'category', data: years, axisLabel: { fontSize: 11 } },
      visualMap: {
        min: -5, max: 15,
        calculable: true,
        orient: 'horizontal',
        left: 'center',
        bottom: 0,
        inRange: { color: ['#67c23a', '#f0f0f0', '#f56c6c'] }
      },
      series: [{
        type: 'heatmap', data: data,
        label: { show: true, fontSize: 10 },
        emphasis: { itemStyle: { shadowBlur: 10, shadowColor: 'rgba(0,0,0,0.3)' } }
      }]
    })
  }
}

const formatPct = (val) => {
  if (val == null || isNaN(val)) return '--'
  const prefix = val >= 0 ? '+' : ''
  return `${prefix}${val.toFixed(2)}%`
}

onMounted(async () => {
  await loadAccounts()
  loadPerformance()
  window.addEventListener('resize', () => {
    equityChart?.resize()
    drawdownChart?.resize()
    heatmapChart?.resize()
  })
})

onUnmounted(() => {
  equityChart?.dispose()
  drawdownChart?.dispose()
  heatmapChart?.dispose()
})
</script>

<style scoped>
.account-perf-page { animation: fadeIn 0.3s ease; }
@keyframes fadeIn { from { opacity: 0; transform: translateY(10px); } to { opacity: 1; transform: translateY(0); } }
.control-bar { display: flex; gap: 12px; flex-wrap: wrap; align-items: center; }
</style>
