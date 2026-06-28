<!--
  文件名: index.vue
  相对路径: src/web/src/views/optimizer/index.vue
  功能: 参数优化 - Optuna优化运行+热力图+参数重要性+结果排序+过拟合检查+历史记录
  开源协议: AGPL-3.0
  版权与作者: Copyright (c) 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
  创建日期: 2026-06-27
-->
<template>
  <div class="optimizer-page">
    <!-- 统计卡片 -->
    <div class="stat-grid">
      <div class="stat-card info">
        <div class="stat-label">优化总次数</div>
        <div class="stat-value">{{ history.length }}</div>
      </div>
      <div class="stat-card success" v-if="currentResult">
        <div class="stat-label">最优{{ objectiveLabel }}</div>
        <div class="stat-value">{{ formatScore(currentResult.best_score) }}</div>
      </div>
      <div class="stat-card warning" v-if="currentResult">
        <div class="stat-label">试验次数</div>
        <div class="stat-value">{{ currentResult.n_trials || 0 }}</div>
      </div>
      <div class="stat-card">
        <div class="stat-label">最佳参数组</div>
        <div class="stat-value" style="font-size: 13px;">{{ bestParamsText }}</div>
      </div>
    </div>

    <!-- 优化运行表单 -->
    <div class="page-card">
      <div class="page-card-header">
        <span class="page-card-title">优化运行</span>
      </div>
      <el-form :model="form" label-width="110px" class="optimizer-form">
        <el-row :gutter="20">
          <el-col :span="8">
            <el-form-item label="策略代码">
              <el-input v-model="form.strategy_code" placeholder="例如: s01_trend_follow" />
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="品种代码">
              <el-input v-model="form.symbol" placeholder="例如: rb2501.SHFE" />
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="优化目标">
              <el-select v-model="form.objective" style="width: 100%">
                <el-option label="夏普比率" value="sharpe" />
                <el-option label="最大收益" value="max_return" />
                <el-option label="胜率" value="win_rate" />
                <el-option label="Calmar比率" value="calmar" />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="8">
            <el-form-item label="迭代次数">
              <el-input-number v-model="form.n_trials" :min="10" :max="1000" :step="10" style="width: 100%" />
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="日期范围">
              <el-date-picker
                v-model="form.dateRange"
                type="daterange"
                range-separator="至"
                start-placeholder="开始"
                end-placeholder="结束"
                value-format="YYYY-MM-DD"
                style="width: 100%"
              />
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="参数范围(JSON)">
              <el-input
                v-model="form.paramRangesJson"
                placeholder='{"fast": [5,50], "slow": [20,200]}'
                type="textarea"
                :rows="1"
              />
            </el-form-item>
          </el-col>
        </el-row>
        <el-form-item>
          <el-button type="primary" :loading="running" @click="run" size="large">
            <el-icon v-if="!running"><VideoPlay /></el-icon> 执行优化
          </el-button>
        </el-form-item>
      </el-form>
    </div>

    <!-- 优化结果 -->
    <div v-if="currentResult" class="page-card">
      <div class="page-card-header">
        <span class="page-card-title">优化结果</span>
      </div>
      <el-tabs v-model="resultTab">
        <el-tab-pane label="热力图" name="heatmap">
          <div ref="heatmapChart" style="width: 100%; height: 400px"></div>
        </el-tab-pane>
        <el-tab-pane label="参数重要性" name="importance">
          <div ref="importanceChart" style="width: 100%; height: 350px"></div>
        </el-tab-pane>
        <el-tab-pane label="结果排序" name="table">
          <el-table :data="sortedTrials" stripe size="small" max-height="450">
            <el-table-column type="index" label="#" width="50" />
            <el-table-column label="参数" min-width="200">
              <template #default="{ row }">
                <code style="font-size: 12px;">{{ JSON.stringify(row.params) }}</code>
              </template>
            </el-table-column>
            <el-table-column prop="score" label="得分" width="120" align="right" sortable>
              <template #default="{ row }">
                <span style="font-weight: 600; color: #409EFF;">{{ formatScore(row.score) }}</span>
              </template>
            </el-table-column>
          </el-table>
        </el-tab-pane>
        <el-tab-pane label="过拟合检查" name="overfit">
          <div ref="overfitChart" style="width: 100%; height: 350px"></div>
        </el-tab-pane>
      </el-tabs>
    </div>

    <!-- 历史记录 -->
    <div class="page-card">
      <div class="page-card-header">
        <span class="page-card-title">历史记录</span>
        <el-button size="small" @click="loadHistory">
          <el-icon><Refresh /></el-icon> 刷新
        </el-button>
      </div>
      <el-table :data="history" stripe>
        <el-table-column prop="id" label="ID" width="80" />
        <el-table-column prop="strategy_code" label="策略" width="160" />
        <el-table-column prop="symbol" label="品种" width="140" />
        <el-table-column label="目标" width="100">
          <template #default="{ row }">{{ objectiveMap[row.objective] || row.objective }}</template>
        </el-table-column>
        <el-table-column prop="best_score" label="最优得分" width="120" align="right" sortable>
          <template #default="{ row }">
            <span style="font-weight: 600; color: #409EFF;">{{ formatScore(row.best_score) }}</span>
          </template>
        </el-table-column>
        <el-table-column prop="n_trials" label="迭代次数" width="100" align="right" />
        <el-table-column prop="created_at" label="时间" width="170" />
        <el-table-column label="操作" width="100">
          <template #default="{ row }">
            <el-button link type="primary" size="small" @click="viewResult(row)">查看</el-button>
          </template>
        </el-table-column>
      </el-table>
    </div>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted, nextTick, watch, computed } from 'vue'
import { runOptimizer, getOptimizerHistory } from '../../api'
import { ElMessage } from 'element-plus'
import { Refresh, VideoPlay } from '@element-plus/icons-vue'
import * as echarts from 'echarts'

const running = ref(false)
const history = ref([])
const currentResult = ref(null)
const resultTab = ref('heatmap')

const form = reactive({
  strategy_code: '', symbol: '', objective: 'sharpe',
  n_trials: 100, dateRange: [], paramRangesJson: ''
})

const heatmapChart = ref(null)
const importanceChart = ref(null)
const overfitChart = ref(null)

const objectiveMap = { sharpe: '夏普比率', max_return: '最大收益', win_rate: '胜率', calmar: 'Calmar比率' }
const objectiveLabel = computed(() => objectiveMap[form.objective] || form.objective)

const sortedTrials = computed(() => {
  if (!currentResult.value?.trials) return []
  return [...currentResult.value.trials].sort((a, b) => (b.score || 0) - (a.score || 0))
})

const bestParamsText = computed(() => {
  if (!currentResult.value?.best_params) return '--'
  const p = currentResult.value.best_params
  return Object.entries(p).map(([k, v]) => `${k}=${typeof v === 'number' ? v.toFixed(2) : v}`).join(', ')
})

const loadHistory = async () => {
  try {
    const res = await getOptimizerHistory({ limit: 20 })
    history.value = res.data || []
  } catch (e) { console.error(e) }
}

const run = async () => {
  running.value = true
  try {
    await runOptimizer({ ...form, start_date: form.dateRange?.[0], end_date: form.dateRange?.[1] })
    ElMessage.success('优化已提交')
    loadHistory()
  } catch (e) {
    ElMessage.error('提交失败')
  }
  running.value = false
}

const viewResult = (row) => {
  currentResult.value = { ...row, trials: row.trials || [], best_params: row.best_params || {} }
  resultTab.value = 'heatmap'
  nextTick(() => renderCharts())
}

const formatScore = (v) => {
  if (v == null) return '--'
  return Number(v).toFixed(4)
}

watch(resultTab, () => { nextTick(() => renderCharts()) })

const renderCharts = () => {
  if (resultTab.value === 'heatmap') renderHeatmap()
  if (resultTab.value === 'importance') renderImportance()
  if (resultTab.value === 'overfit') renderOverfit()
}

const renderHeatmap = () => {
  const el = heatmapChart.value
  if (!el || !currentResult.value) return
  const chart = echarts.init(el)
  const trials = currentResult.value.trials || []
  if (trials.length < 2) {
    chart.setOption({ title: { text: '数据不足，至少需要2组试验', left: 'center', top: 'center' } })
    return
  }
  const paramKeys = Object.keys(trials[0]?.params || {})
  if (paramKeys.length < 2) {
    // 单参数: 用散点图
    const key = paramKeys[0] || 'param'
    const data = trials.map((t) => [t.params?.[key], t.score || 0])
    chart.setOption({
      tooltip: { trigger: 'item', formatter: (p) => `${key}: ${p.value[0]}<br/>得分: ${formatScore(p.value[1])}` },
      xAxis: { type: 'value', name: key },
      yAxis: { type: 'value', name: '得分' },
      series: [{ type: 'scatter', data, symbolSize: 12, itemStyle: { color: '#409EFF' } }]
    })
    return
  }
  const xKey = paramKeys[0]; const yKey = paramKeys[1]
  const data = trials.map((t) => [t.params?.[xKey], t.params?.[yKey], t.score || 0])
  chart.setOption({
    tooltip: { position: 'top' },
    grid: { left: 70, right: 20, top: 30, bottom: 60 },
    xAxis: { type: 'value', name: xKey },
    yAxis: { type: 'value', name: yKey },
    visualMap: { min: Math.min(...trials.map((t) => t.score || 0)), max: Math.max(...trials.map((t) => t.score || 0)),
      calculable: true, orient: 'horizontal', left: 'center', bottom: 0,
      inRange: { color: ['#50a3ba', '#eac736', '#d94e5d'] } },
    series: [{ type: 'heatmap', data, label: { show: false } }]
  })
}

const renderImportance = () => {
  const el = importanceChart.value
  if (!el || !currentResult.value) return
  const chart = echarts.init(el)
  const importance = currentResult.value.param_importance || {}
  const entries = Object.entries(importance).sort((a, b) => b[1] - a[1])
  if (!entries.length) {
    chart.setOption({ title: { text: '暂无参数重要性数据', left: 'center', top: 'center' } })
    return
  }
  chart.setOption({
    tooltip: { trigger: 'axis', axisPointer: { type: 'shadow' } },
    grid: { left: 100, right: 40, top: 20, bottom: 30 },
    xAxis: { type: 'value', name: '重要性', axisLabel: { formatter: (v) => (v * 100).toFixed(0) + '%' } },
    yAxis: { type: 'category', data: entries.map((e) => e[0]), inverse: true },
    series: [{
      type: 'bar', data: entries.map((e) => e[1]),
      itemStyle: { color: new echarts.graphic.LinearGradient(0, 0, 1, 0, [
        { offset: 0, color: '#409EFF' }, { offset: 1, color: '#67c23a' }
      ]), borderRadius: [0, 4, 4, 0] }
    }]
  })
}

const renderOverfit = () => {
  const el = overfitChart.value
  if (!el || !currentResult.value) return
  const chart = echarts.init(el)
  const insample = currentResult.value.insample_score
  const outsample = currentResult.value.outsample_score
  if (insample == null && outsample == null) {
    chart.setOption({ title: { text: '暂无过拟合检验数据', left: 'center', top: 'center' } })
    return
  }
  chart.setOption({
    tooltip: { trigger: 'axis' },
    legend: { data: ['样本内', '样本外'], bottom: 0 },
    xAxis: { type: 'category', data: ['样本内', '样本外'] },
    yAxis: { type: 'value' },
    series: [{
      name: '得分', type: 'bar',
      data: [
        { value: insample || 0, itemStyle: { color: '#409EFF' } },
        { value: outsample || 0, itemStyle: { color: '#e6a23c' } }
      ],
      barWidth: 80
    }]
  })
}

onMounted(loadHistory)
</script>

<style scoped>
.optimizer-page {
  display: flex;
  flex-direction: column;
  gap: 16px;
}
.optimizer-form {
  max-width: 100%;
}
</style>
