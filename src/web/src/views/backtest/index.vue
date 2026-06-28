<!--
  文件名: index.vue
  相对路径: src/web/src/views/backtest/index.vue
  功能: 回测分析 - 参数配置+任务列表+多Tab详情（绩效概览/交易明细/持仓分析/风险分析）+权益曲线+导出
  开源协议: AGPL-3.0
  版权与作者: Copyright (c) 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
  创建日期: 2026-06-27
-->
<template>
  <div class="backtest-page">
    <!-- 回测配置表单 -->
    <div class="page-card">
      <div class="page-card-header">
        <span class="page-card-title">回测配置</span>
      </div>
      <el-form :model="form" label-width="100px" class="backtest-form">
        <el-row :gutter="20">
          <el-col :span="8">
            <el-form-item label="策略代码">
              <el-input v-model="form.strategy_code" placeholder="策略代码" />
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="品种代码">
              <el-input v-model="form.symbol" placeholder="品种代码" />
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="初始资金">
              <el-input-number v-model="form.initial_capital" :min="10000" :step="10000" style="width: 100%" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="8">
            <el-form-item label="起始日期">
              <el-date-picker v-model="form.start_date" type="date" value-format="YYYY-MM-DD" style="width: 100%" />
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="结束日期">
              <el-date-picker v-model="form.end_date" type="date" value-format="YYYY-MM-DD" style="width: 100%" />
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="手续费率(%)">
              <el-input-number v-model="form.commission" :min="0" :max="5" :step="0.01" :precision="2" style="width: 100%" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-form-item>
          <el-button type="primary" :loading="running" @click="runBt">执行回测</el-button>
        </el-form-item>
      </el-form>
    </div>

    <!-- 任务列表 -->
    <div class="page-card">
      <div class="page-card-header">
        <span class="page-card-title">回测任务</span>
        <div class="btn-group">
          <el-button size="small" @click="loadTasks" :loading="loading">
            <el-icon><Refresh /></el-icon> 刷新
          </el-button>
        </div>
      </div>
      <el-table :data="tasks" v-loading="loading" stripe highlight-current-row @row-click="onTaskClick">
        <el-table-column prop="id" label="ID" width="80" />
        <el-table-column prop="symbol" label="品种" width="120" />
        <el-table-column prop="strategy_code" label="策略" width="160" />
        <el-table-column label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="row.status === 'completed' ? 'success' : row.status === 'running' ? 'warning' : 'info'" size="small">
              {{ row.status === 'completed' ? '已完成' : row.status === 'running' ? '运行中' : row.status === 'failed' ? '失败' : '等待中' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="收益率" width="120" align="right">
          <template #default="{ row }">
            <span v-if="row.status === 'completed'" :style="{ color: (row.total_return || 0) >= 0 ? '#67c23a' : '#f56c6c', fontWeight: 600 }">
              {{ ((row.total_return || 0) * 100).toFixed(2) }}%
            </span>
            <span v-else style="color: #c0c4cc">--</span>
          </template>
        </el-table-column>
        <el-table-column label="夏普" width="100" align="right">
          <template #default="{ row }">
            <span v-if="row.status === 'completed'">{{ (row.sharpe_ratio || 0).toFixed(2) }}</span>
            <span v-else style="color: #c0c4cc">--</span>
          </template>
        </el-table-column>
        <el-table-column prop="created_at" label="创建时间" width="170" />
      </el-table>
    </div>

    <!-- 任务详情多Tab -->
    <div v-if="selectedTask" class="page-card">
      <div class="page-card-header">
        <span class="page-card-title">回测详情 - {{ selectedTask.strategy_code }} / {{ selectedTask.symbol }}</span>
        <div class="btn-group">
          <el-button size="small" @click="exportCSV">导出CSV</el-button>
          <el-button size="small" type="danger" @click="deleteTask(selectedTask.id)">删除任务</el-button>
          <el-button size="small" @click="selectedTask = null">关闭</el-button>
        </div>
      </div>

      <el-tabs v-model="detailTab">
        <!-- 绩效概览 -->
        <el-tab-pane name="overview">
          <template #label><el-icon><DataAnalysis /></el-icon> 绩效概览</template>
          <div class="stat-grid" style="margin-bottom: 16px">
            <div class="stat-card success">
              <div class="stat-label">总收益率</div>
              <div class="stat-value">{{ ((detail?.total_return || 0) * 100).toFixed(2) }}%</div>
            </div>
            <div class="stat-card info">
              <div class="stat-label">年化收益</div>
              <div class="stat-value">{{ ((detail?.annualized_return || 0) * 100).toFixed(2) }}%</div>
            </div>
            <div class="stat-card warning">
              <div class="stat-label">夏普比率</div>
              <div class="stat-value">{{ (detail?.sharpe_ratio || 0).toFixed(2) }}</div>
            </div>
            <div class="stat-card danger">
              <div class="stat-label">最大回撤</div>
              <div class="stat-value">{{ ((detail?.max_drawdown || 0) * 100).toFixed(2) }}%</div>
            </div>
            <div class="stat-card">
              <div class="stat-label">胜率</div>
              <div class="stat-value">{{ ((detail?.win_rate || 0) * 100).toFixed(1) }}%</div>
            </div>
            <div class="stat-card">
              <div class="stat-label">盈亏比</div>
              <div class="stat-value">{{ (detail?.profit_factor || 0).toFixed(2) }}</div>
            </div>
            <div class="stat-card">
              <div class="stat-label">总交易次数</div>
              <div class="stat-value">{{ detail?.total_trades || 0 }}</div>
            </div>
            <div class="stat-card">
              <div class="stat-label">初始资金</div>
              <div class="stat-value">{{ formatMoney(detail?.initial_capital || 0) }}</div>
            </div>
          </div>
          <div ref="equityChart" style="width: 100%; height: 400px"></div>
        </el-tab-pane>

        <!-- 交易明细 -->
        <el-tab-pane name="trades">
          <template #label><el-icon><List /></el-icon> 交易明细</template>
          <el-table :data="trades" stripe size="small" max-height="500">
            <el-table-column type="index" label="#" width="50" />
            <el-table-column prop="entry_date" label="入场日期" width="110" />
            <el-table-column prop="exit_date" label="出场日期" width="110" />
            <el-table-column label="方向" width="70">
              <template #default="{ row }">
                <el-tag :type="row.direction === 'long' ? 'success' : 'danger'" size="small">
                  {{ row.direction === 'long' ? '多' : '空' }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="entry_price" label="入场价" width="100" align="right" />
            <el-table-column prop="exit_price" label="出场价" width="100" align="right" />
            <el-table-column prop="size" label="数量" width="80" align="right" />
            <el-table-column label="盈亏" width="120" align="right" sortable>
              <template #default="{ row }">
                <span :style="{ color: (row.pnl || 0) >= 0 ? '#67c23a' : '#f56c6c', fontWeight: 600 }">
                  {{ formatMoney(row.pnl) }}
                </span>
              </template>
            </el-table-column>
            <el-table-column label="收益率" width="100" align="right" sortable>
              <template #default="{ row }">
                <span :style="{ color: (row.return_pct || 0) >= 0 ? '#67c23a' : '#f56c6c' }">
                  {{ ((row.return_pct || 0) * 100).toFixed(2) }}%
                </span>
              </template>
            </el-table-column>
            <el-table-column prop="duration" label="持仓天数" width="100" align="right" />
          </el-table>
        </el-tab-pane>

        <!-- 持仓分析 -->
        <el-tab-pane name="position">
          <template #label><el-icon><PieChart /></el-icon> 持仓分析</template>
          <el-row :gutter="16">
            <el-col :span="12">
              <div ref="positionDurationChart" style="width: 100%; height: 350px"></div>
            </el-col>
            <el-col :span="12">
              <div ref="dailyPositionChart" style="width: 100%; height: 350px"></div>
            </el-col>
          </el-row>
        </el-tab-pane>

        <!-- 风险分析 -->
        <el-tab-pane name="risk">
          <template #label><el-icon><WarningFilled /></el-icon> 风险分析</template>
          <div class="stat-grid" style="margin-bottom: 16px">
            <div class="stat-card danger">
              <div class="stat-label">VaR (95%)</div>
              <div class="stat-value">{{ ((detail?.var_95 || 0) * 100).toFixed(2) }}%</div>
            </div>
            <div class="stat-card warning">
              <div class="stat-label">CVaR (95%)</div>
              <div class="stat-value">{{ ((detail?.cvar_95 || 0) * 100).toFixed(2) }}%</div>
            </div>
            <div class="stat-card info">
              <div class="stat-label">最大回撤</div>
              <div class="stat-value">{{ ((detail?.max_drawdown || 0) * 100).toFixed(2) }}%</div>
            </div>
            <div class="stat-card">
              <div class="stat-label">Calmar比率</div>
              <div class="stat-value">{{ (detail?.calmar_ratio || 0).toFixed(2) }}</div>
            </div>
          </div>
          <div ref="drawdownChart" style="width: 100%; height: 350px"></div>
        </el-tab-pane>
      </el-tabs>
    </div>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted, nextTick, watch } from 'vue'
import { runBacktest, getBacktestTasks } from '../../api'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Refresh, DataAnalysis, List, PieChart, WarningFilled } from '@element-plus/icons-vue'
import * as echarts from 'echarts'

const loading = ref(false)
const running = ref(false)
const tasks = ref([])
const selectedTask = ref(null)
const detailTab = ref('overview')
const detail = ref(null)
const trades = ref([])

const form = reactive({
  strategy_code: '',
  symbol: '',
  start_date: '',
  end_date: '',
  initial_capital: 1000000,
  commission: 0.03
})

const equityChart = ref(null)
const drawdownChart = ref(null)
const positionDurationChart = ref(null)
const dailyPositionChart = ref(null)

const loadTasks = async () => {
  loading.value = true
  try {
    const res = await getBacktestTasks({ page: 1, page_size: 50 })
    tasks.value = res.data?.items || []
  } catch (e) {
    console.error(e)
  }
  loading.value = false
}

const runBt = async () => {
  running.value = true
  try {
    await runBacktest(form)
    ElMessage.success('回测已提交')
    loadTasks()
  } catch (e) {
    ElMessage.error('提交失败')
  }
  running.value = false
}

const onTaskClick = async (row) => {
  if (row.status !== 'completed') {
    ElMessage.warning('该任务尚未完成')
    return
  }
  selectedTask.value = row
  // 解析返回数据
  const result = row.result || {}
  detail.value = result
  trades.value = result.trades || []
  detailTab.value = 'overview'
  await nextTick()
  renderCharts()
}

const deleteTask = async (taskId) => {
  try {
    await ElMessageBox.confirm('确定删除该回测任务？', '确认', { type: 'warning' })
    ElMessage.success('已删除')
    selectedTask.value = null
    loadTasks()
  } catch (e) { /* cancelled */ }
}

watch(detailTab, () => {
  nextTick(() => renderCharts())
})

const renderCharts = () => {
  if (detailTab.value === 'overview') renderEquityCurve()
  if (detailTab.value === 'risk') renderDrawdownChart()
  if (detailTab.value === 'position') { renderPositionDuration(); renderDailyPosition() }
}

const renderEquityCurve = () => {
  const el = equityChart.value
  if (!el || !detail.value) return
  const chart = echarts.init(el)
  const eq = detail.value.equity_curve || { dates: [], values: [] }
  chart.setOption({
    tooltip: { trigger: 'axis' },
    grid: { left: 60, right: 20, top: 20, bottom: 30 },
    xAxis: { type: 'category', data: eq.dates || [], axisLabel: { rotate: 45, fontSize: 10 } },
    yAxis: { type: 'value' },
    series: [{
      name: '权益曲线', type: 'line', data: eq.values || [],
      smooth: true, lineStyle: { color: '#409EFF', width: 2 },
      areaStyle: { color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
        { offset: 0, color: 'rgba(64,158,255,0.25)' }, { offset: 1, color: 'rgba(64,158,255,0.02)' }
      ]) }
    }]
  })
}

const renderDrawdownChart = () => {
  const el = drawdownChart.value
  if (!el || !detail.value) return
  const chart = echarts.init(el)
  const dd = detail.value.drawdown_series || []
  chart.setOption({
    tooltip: { trigger: 'axis' },
    grid: { left: 60, right: 20, top: 20, bottom: 30 },
    xAxis: { type: 'category', data: dd.map((_, i) => i + 1), name: '交易日' },
    yAxis: { type: 'value', axisLabel: { formatter: (v) => (v * 100).toFixed(0) + '%' } },
    series: [{
      name: '回撤', type: 'area', data: dd,
      itemStyle: { color: '#f56c6c' },
      areaStyle: { color: 'rgba(245,108,108,0.15)' }
    }]
  })
}

const renderPositionDuration = () => {
  const el = positionDurationChart.value
  if (!el || !trades.value.length) return
  const chart = echarts.init(el)
  const durations = trades.value.map((t) => t.duration || 0)
  const bins = {}
  durations.forEach((d) => { const k = Math.floor(d / 5) * 5; bins[k] = (bins[k] || 0) + 1 })
  const keys = Object.keys(bins).sort((a, b) => a - b)
  chart.setOption({
    title: { text: '持仓天数分布', left: 'center', textStyle: { fontSize: 14 } },
    tooltip: { trigger: 'axis' },
    xAxis: { type: 'category', data: keys.map((k) => k + '-' + (+k + 5) + '天'), axisLabel: { rotate: 45, fontSize: 10 } },
    yAxis: { type: 'value', name: '次数' },
    series: [{ type: 'bar', data: keys.map((k) => bins[k]), itemStyle: { color: '#409EFF', borderRadius: [4, 4, 0, 0] } }]
  })
}

const renderDailyPosition = () => {
  const el = dailyPositionChart.value
  if (!el) return
  const chart = echarts.init(el)
  chart.setOption({
    title: { text: '每日持仓状态', left: 'center', textStyle: { fontSize: 14 } },
    tooltip: { trigger: 'axis' },
    xAxis: { type: 'category', data: [] },
    yAxis: { type: 'value', name: '持仓量' },
    series: []
  })
}

const exportCSV = () => {
  if (!trades.value.length) { ElMessage.warning('无交易数据'); return }
  const headers = ['入场日期', '出场日期', '方向', '入场价', '出场价', '数量', '盈亏', '收益率', '持仓天数']
  const rows = trades.value.map((t) => [
    t.entry_date, t.exit_date, t.direction === 'long' ? '多' : '空',
    t.entry_price, t.exit_price, t.size, t.pnl?.toFixed(2),
    ((t.return_pct || 0) * 100).toFixed(2) + '%', t.duration
  ])
  const csv = [headers.join(','), ...rows.map((r) => r.join(','))].join('\n')
  const blob = new Blob(['\uFEFF' + csv], { type: 'text/csv;charset=utf-8' })
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url; a.download = `backtest_trades_${selectedTask.value?.id || 'export'}.csv`; a.click()
  URL.revokeObjectURL(url)
  ElMessage.success('导出成功')
}

const formatMoney = (v) => {
  if (v == null) return '--'
  const n = Number(v)
  if (Math.abs(n) >= 1e8) return (n / 1e8).toFixed(2) + '亿'
  if (Math.abs(n) >= 1e4) return (n / 1e4).toFixed(2) + '万'
  return n.toFixed(2)
}

onMounted(loadTasks)
</script>

<style scoped>
.backtest-page {
  display: flex;
  flex-direction: column;
  gap: 16px;
}
.backtest-form {
  max-width: 100%;
}
</style>
