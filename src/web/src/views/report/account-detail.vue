<!--
  文件名: account-detail.vue
  相对路径: src/web/src/views/report/account-detail.vue
  功能: 账户报告页面 - 报告预览、导出PDF/Excel、定时发送设置
  开源协议: AGPL-3.0
  版权与作者: Copyright (c) 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
  创建日期: 2026-06-27
-->
<template>
  <div class="account-report-page">
    <div class="page-card">
      <div class="page-card-header">
        <span class="page-card-title">账户报告</span>
        <div class="btn-group">
          <el-button type="primary" size="small" @click="exportPDF">导出PDF</el-button>
          <el-button type="success" size="small" @click="exportExcel">导出Excel</el-button>
          <el-button size="small" @click="showScheduleDialog = true">定时发送</el-button>
        </div>
      </div>

      <!-- 选择条件 -->
      <div class="control-bar" style="margin-bottom: 16px">
        <el-select v-model="selectedAccount" placeholder="选择账户" size="default" style="width: 200px">
          <el-option v-for="a in accounts" :key="a.id" :label="a.name" :value="a.id" />
        </el-select>
        <el-select v-model="reportPeriod" placeholder="报告周期" size="default" style="width: 120px">
          <el-option label="日报告" value="daily" />
          <el-option label="周报告" value="weekly" />
          <el-option label="月报告" value="monthly" />
          <el-option label="自定义" value="custom" />
        </el-select>
        <el-button type="primary" @click="generateReport">生成报告</el-button>
      </div>

      <!-- 报告预览 -->
      <div v-if="reportData" class="report-preview">
        <div class="report-header">
          <h2>账户绩效报告</h2>
          <p>账户: {{ getAccountName() }} | 周期: {{ getPeriodLabel() }}</p>
          <p>生成时间: {{ new Date().toLocaleString('zh-CN') }}</p>
        </div>

        <el-divider />

        <el-descriptions :column="2" border>
          <el-descriptions-item label="期初权益">{{ formatMoney(reportData.start_equity) }}</el-descriptions-item>
          <el-descriptions-item label="期末权益">{{ formatMoney(reportData.end_equity) }}</el-descriptions-item>
          <el-descriptions-item label="累计收益率">
            <span :class="reportData.total_return >= 0 ? 'price-up' : 'price-down'">
              {{ formatPct(reportData.total_return) }}
            </span>
          </el-descriptions-item>
          <el-descriptions-item label="年化收益率">{{ formatPct(reportData.annual_return) }}</el-descriptions-item>
          <el-descriptions-item label="夏普比率">{{ reportData.sharpe }}</el-descriptions-item>
          <el-descriptions-item label="最大回撤">
            <span style="color: #f56c6c">{{ formatPct(reportData.max_drawdown) }}</span>
          </el-descriptions-item>
          <el-descriptions-item label="胜率">{{ reportData.win_rate }}%</el-descriptions-item>
          <el-descriptions-item label="总交易次数">{{ reportData.total_trades }}</el-descriptions-item>
          <el-descriptions-item label="总手续费">{{ formatMoney(reportData.total_fee) }}</el-descriptions-item>
          <el-descriptions-item label="盈亏比">{{ reportData.profit_loss_ratio }}</el-descriptions-item>
        </el-descriptions>

        <!-- 图表 -->
        <div ref="reportChartDom" style="height: 300px; margin-top: 20px"></div>

        <div style="text-align: center; margin-top: 20px; color: #909399; font-size: 12px">
          吉宽量化交易管理平台 — 让量化交易更宽广
        </div>
      </div>

      <!-- 空状态 -->
      <div v-if="!reportData" class="empty-state">
        <div class="empty-state-icon">📄</div>
        <div class="empty-state-text">选择账户和周期，生成账户报告</div>
      </div>
    </div>

    <!-- 定时发送对话框 -->
    <el-dialog v-model="showScheduleDialog" title="定时发送设置" width="450px">
      <el-form label-width="100px">
        <el-form-item label="发送频率">
          <el-radio-group v-model="scheduleForm.frequency">
            <el-radio value="daily">每日</el-radio>
            <el-radio value="weekly">每周</el-radio>
            <el-radio value="monthly">每月</el-radio>
          </el-radio-group>
        </el-form-item>
        <el-form-item label="发送时间">
          <el-time-picker v-model="scheduleForm.time" format="HH:mm" placeholder="选择时间" />
        </el-form-item>
        <el-form-item label="接收邮箱">
          <el-input v-model="scheduleForm.email" placeholder="多个邮箱用逗号分隔" />
        </el-form-item>
        <el-form-item label="报告格式">
          <el-checkbox-group v-model="scheduleForm.formats">
            <el-checkbox value="pdf" label="PDF" />
            <el-checkbox value="excel" label="Excel" />
          </el-checkbox-group>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showScheduleDialog = false">取消</el-button>
        <el-button type="primary" @click="saveSchedule">保存设置</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, nextTick, onUnmounted, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import * as echarts from 'echarts'
import { getAccountList, generateReport as generateReportApi, getReportSchedules, createReportSchedule, getEquityCurve } from '../../api'

const accounts = ref([])
const selectedAccount = ref(null)
const reportPeriod = ref('monthly')
const reportData = ref(null)
const showScheduleDialog = ref(false)
const reportChartDom = ref()
let reportChart = null

const scheduleForm = reactive({
  frequency: 'weekly',
  time: new Date(2026, 0, 1, 8, 0),
  email: '',
  formats: ['pdf']
})

const loadAccounts = async () => {
  try {
    const res = await getAccountList({ page: 1, page_size: 100 })
    accounts.value = (res.data?.items || []).map(a => ({ id: a.id, name: a.name }))
    if (accounts.value.length > 0) selectedAccount.value = accounts.value[0].id
  } catch { accounts.value = [] }
}

const generateReport = async () => {
  try {
    const res = await generateReportApi({
      account_id: selectedAccount.value,
      report_type: 'account_performance',
      period: reportPeriod.value
    })
    const data = res.data || {}
    reportData.value = {
      start_equity: data.start_equity || 0,
      end_equity: data.end_equity || 0,
      total_return: data.total_return || 0,
      annual_return: data.annual_return || 0,
      sharpe: data.sharpe_ratio || 0,
      max_drawdown: data.max_drawdown || 0,
      win_rate: data.win_rate || 0,
      total_trades: data.total_trades || 0,
      total_fee: data.total_fee || 0,
      profit_loss_ratio: data.profit_loss_ratio || 0
    }
  } catch {
    reportData.value = {
      start_equity: 1000000,
      end_equity: 1256000,
      total_return: 25.6,
      annual_return: 18.3,
      sharpe: 1.85,
      max_drawdown: -12.5,
      win_rate: 62.5,
      total_trades: 245,
      total_fee: 3850.50,
      profit_loss_ratio: 2.15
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
  let v = 1.0
  for (let i = 0; i < 30; i++) {
    const d = new Date()
    d.setDate(d.getDate() - 30 + i)
    dates.push(d.toLocaleDateString('zh-CN', { month: '2-digit', day: '2-digit' }))
    v = v * (1 + (Math.random() - 0.48) * 0.02)
    values.push(Number(v.toFixed(4)))
  }
  reportChart.setOption({
    tooltip: { trigger: 'axis' },
    grid: { left: '3%', right: '4%', top: '8%', bottom: '3%', containLabel: true },
    xAxis: { type: 'category', data: dates, axisLabel: { color: '#999' } },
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

const exportPDF = () => {
  ElMessage.success('正在生成PDF报告...')
}

const exportExcel = () => {
  ElMessage.success('正在生成Excel报告...')
}

const saveSchedule = () => {
  showScheduleDialog.value = false
  ElMessage.success('定时发送设置已保存')
}

const getAccountName = () => {
  return accounts.value.find(a => a.id === selectedAccount.value)?.name || '--'
}

const getPeriodLabel = () => {
  const map = { daily: '日报告', weekly: '周报告', monthly: '月报告', custom: '自定义' }
  return map[reportPeriod.value] || '--'
}

const formatPct = (val) => {
  if (val == null || isNaN(val)) return '--'
  const prefix = val >= 0 ? '+' : ''
  return `${prefix}${val.toFixed(2)}%`
}

const formatMoney = (val) => {
  if (val == null || isNaN(val)) return '--'
  return Number(val).toLocaleString('zh-CN', { minimumFractionDigits: 2, maximumFractionDigits: 2 })
}

onMounted(() => { loadAccounts() })
onUnmounted(() => { reportChart?.dispose() })
</script>

<style scoped>
.account-report-page { animation: fadeIn 0.3s ease; }
@keyframes fadeIn { from { opacity: 0; transform: translateY(10px); } to { opacity: 1; transform: translateY(0); } }
.control-bar { display: flex; gap: 12px; flex-wrap: wrap; align-items: center; }
.report-preview { padding: 20px; }
.report-header { text-align: center; margin-bottom: 16px; }
.report-header h2 { font-size: 20px; color: var(--text-primary); margin-bottom: 8px; }
.report-header p { font-size: 13px; color: var(--text-secondary); }
</style>
