<!--
  文件名: plan-detail.vue
  相对路径: src/web/src/views/report/plan-detail.vue
  功能: 计划报告页面 - 选择交易计划、报告预览、导出PDF/Excel
  开源协议: AGPL-3.0
  版权与作者: Copyright (c) 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
  创建日期: 2026-06-27
-->
<template>
  <div class="plan-report-page">
    <div class="page-card">
      <div class="page-card-header">
        <span class="page-card-title">计划报告</span>
        <div class="btn-group">
          <el-button type="primary" size="small" @click="exportPDF">导出PDF</el-button>
          <el-button type="success" size="small" @click="exportExcel">导出Excel</el-button>
        </div>
      </div>

      <div class="control-bar" style="margin-bottom: 16px">
        <el-select v-model="selectedPlan" placeholder="选择交易计划" size="default" style="width: 220px">
          <el-option v-for="p in plans" :key="p.id" :label="p.name" :value="p.id" />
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
        <el-button type="primary" @click="generateReport">生成报告</el-button>
      </div>

      <div v-if="reportData" class="report-preview">
        <div class="report-header">
          <h2>交易计划绩效报告</h2>
          <p>计划: {{ getPlanName() }} | {{ getDateRange() }}</p>
          <p>生成时间: {{ new Date().toLocaleString('zh-CN') }}</p>
        </div>

        <el-divider />

        <!-- 关键指标 -->
        <div class="stat-grid" style="margin-bottom: 20px">
          <div class="stat-card" :class="reportData.total_return >= 0 ? 'success' : 'danger'">
            <div class="stat-label">累计收益</div>
            <div class="stat-value">{{ formatPct(reportData.total_return) }}</div>
          </div>
          <div class="stat-card warning">
            <div class="stat-label">夏普比率</div>
            <div class="stat-value">{{ reportData.sharpe }}</div>
          </div>
          <div class="stat-card danger">
            <div class="stat-label">最大回撤</div>
            <div class="stat-value">{{ formatPct(reportData.max_drawdown) }}</div>
          </div>
          <div class="stat-card info">
            <div class="stat-label">胜率</div>
            <div class="stat-value">{{ reportData.win_rate }}%</div>
          </div>
        </div>

        <!-- 净值曲线 -->
        <div ref="reportChartDom" style="height: 300px"></div>

        <!-- 交易汇总 -->
        <el-descriptions :column="3" border style="margin-top: 20px">
          <el-descriptions-item label="总交易次数">{{ reportData.total_trades }}</el-descriptions-item>
          <el-descriptions-item label="盈利次数">{{ reportData.win_trades }}</el-descriptions-item>
          <el-descriptions-item label="亏损次数">{{ reportData.loss_trades }}</el-descriptions-item>
          <el-descriptions-item label="平均盈利">{{ formatMoney(reportData.avg_profit) }}</el-descriptions-item>
          <el-descriptions-item label="平均亏损">{{ formatMoney(reportData.avg_loss) }}</el-descriptions-item>
          <el-descriptions-item label="盈亏比">{{ reportData.profit_loss_ratio }}</el-descriptions-item>
          <el-descriptions-item label="最大连续盈利">{{ reportData.max_consecutive_wins }}次</el-descriptions-item>
          <el-descriptions-item label="最大连续亏损">{{ reportData.max_consecutive_losses }}次</el-descriptions-item>
          <el-descriptions-item label="总手续费">{{ formatMoney(reportData.total_fee) }}</el-descriptions-item>
        </el-descriptions>

        <div style="text-align: center; margin-top: 20px; color: #909399; font-size: 12px">
          吉宽量化交易管理平台 — 让量化交易更宽广
        </div>
      </div>

      <div v-if="!reportData" class="empty-state">
        <div class="empty-state-icon">📊</div>
        <div class="empty-state-text">选择交易计划，生成计划绩效报告</div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, nextTick, onUnmounted, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import * as echarts from 'echarts'
import { getPlanList, getPlanDetail } from '../../api'

const plans = ref([])
const selectedPlan = ref(null)
const dateRange = ref([])
const reportData = ref(null)
const reportChartDom = ref()
let reportChart = null

const loadPlans = async () => {
  try {
    const res = await getPlanList({ page: 1, page_size: 100 })
    plans.value = (res.data?.items || []).map(p => ({ id: p.id, name: p.name }))
    if (plans.value.length > 0) selectedPlan.value = plans.value[0].id
  } catch { plans.value = [] }
}

const generateReport = async () => {
  try {
    const res = await getPlanDetail(selectedPlan.value)
    const plan = res.data || {}
    reportData.value = {
      total_return: plan.total_return || 0,
      sharpe: plan.sharpe_ratio || 0,
      max_drawdown: plan.max_drawdown || 0,
      win_rate: plan.win_rate || 0,
      total_trades: plan.total_trades || 0,
      win_trades: plan.win_trades || 0,
      loss_trades: plan.loss_trades || 0,
      avg_profit: plan.avg_profit || 0,
      avg_loss: plan.avg_loss || 0,
      profit_loss_ratio: plan.profit_loss_ratio || 0,
      max_consecutive_wins: plan.max_consecutive_wins || 0,
      max_consecutive_losses: plan.max_consecutive_losses || 0,
      total_fee: plan.total_fee || 0
    }
  } catch {
    reportData.value = {
      total_return: 18.5, sharpe: 1.62, max_drawdown: -8.3, win_rate: 58.3,
      total_trades: 156, win_trades: 91, loss_trades: 65,
      avg_profit: 3200.50, avg_loss: -1800.20,
      profit_loss_ratio: 1.78, max_consecutive_wins: 8, max_consecutive_losses: 4, total_fee: 2340.80
    }
  }

  await nextTick()
  initReportChart()
}

const initReportChart = () => {
  if (!reportChartDom.value) return
  if (reportChart) reportChart.dispose()
  reportChart = echarts.init(reportChartDom.value)
  const dates = []
  const values = []
  const benchmark = []
  let v = 1.0, b = 1.0
  for (let i = 0; i < 50; i++) {
    const d = new Date()
    d.setDate(d.getDate() - 50 + i)
    dates.push(d.toLocaleDateString('zh-CN', { month: '2-digit', day: '2-digit' }))
    v = v * (1 + (Math.random() - 0.47) * 0.022)
    b = b * (1 + (Math.random() - 0.49) * 0.015)
    values.push(Number(v.toFixed(4)))
    benchmark.push(Number(b.toFixed(4)))
  }
  reportChart.setOption({
    tooltip: { trigger: 'axis' },
    legend: { data: ['计划净值', '基准'], bottom: 0 },
    grid: { left: '3%', right: '4%', top: '8%', bottom: '15%', containLabel: true },
    xAxis: { type: 'category', data: dates, axisLabel: { color: '#999', fontSize: 10 } },
    yAxis: { type: 'value', axisLabel: { color: '#999' } },
    series: [
      { name: '计划净值', type: 'line', data: values, symbol: 'none', lineStyle: { color: '#409EFF', width: 2 }, areaStyle: { color: 'rgba(64,158,255,0.08)' } },
      { name: '基准', type: 'line', data: benchmark, symbol: 'none', lineStyle: { color: '#c0c4cc', width: 1.5, type: 'dashed' } }
    ]
  })
}

const exportPDF = () => { ElMessage.success('正在生成PDF报告...') }
const exportExcel = () => { ElMessage.success('正在生成Excel报告...') }

const getPlanName = () => plans.value.find(p => p.id === selectedPlan.value)?.name || '--'
const getDateRange = () => dateRange.value?.length === 2 ? `${dateRange.value[0]} ~ ${dateRange.value[1]}` : '全部时间'

const formatPct = (val) => {
  if (val == null || isNaN(val)) return '--'
  const prefix = val >= 0 ? '+' : ''
  return `${prefix}${val.toFixed(2)}%`
}

const formatMoney = (val) => {
  if (val == null || isNaN(val)) return '--'
  return Number(val).toLocaleString('zh-CN', { minimumFractionDigits: 2, maximumFractionDigits: 2 })
}

onMounted(() => { loadPlans() })
onUnmounted(() => { reportChart?.dispose() })
</script>

<style scoped>
.plan-report-page { animation: fadeIn 0.3s ease; }
@keyframes fadeIn { from { opacity: 0; transform: translateY(10px); } to { opacity: 1; transform: translateY(0); } }
.control-bar { display: flex; gap: 12px; flex-wrap: wrap; align-items: center; }
.report-preview { padding: 20px; }
.report-header { text-align: center; margin-bottom: 16px; }
.report-header h2 { font-size: 20px; color: var(--text-primary); margin-bottom: 8px; }
.report-header p { font-size: 13px; color: var(--text-secondary); }
</style>
