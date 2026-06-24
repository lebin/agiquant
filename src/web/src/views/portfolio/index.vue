<!-- File: src/web/src/views/portfolio/index.vue -->
<!--
  投资组合
  功能：
  1. 组合概览
  2. 持仓明细
  3. 收益曲线
  4. 资产配置
  5. 风险指标
-->
<template>
  <div class="portfolio-container">
    <!-- 概览 -->
    <el-row :gutter="20" class="stats-row">
      <el-col :xs="24" :sm="12" :md="6" v-for="item in summary" :key="item.label">
        <el-card shadow="hover">
          <div class="stat-item">
            <div class="stat-label">{{ item.label }}</div>
            <div class="stat-value">{{ item.value }}</div>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <!-- 持仓 -->
    <el-card shadow="hover" class="table-card">
      <template #header><span>持仓明细</span></template>
      <el-table :data="positions" stripe>
        <el-table-column prop="symbol" label="品种" width="150" />
        <el-table-column prop="qty" label="数量" width="100" align="right" />
        <el-table-column prop="avg_price" label="均价" width="120" align="right" />
        <el-table-column prop="current_price" label="现价" width="120" align="right" />
        <el-table-column prop="market_value" label="市值" width="120" align="right" />
        <el-table-column prop="pnl" label="盈亏" width="120" align="right">
          <template #default="{ row }"><span :class="row.pnl >= 0 ? 'text-success' : 'text-danger'">{{ row.pnl.toFixed(2) }}</span></template>
        </el-table-column>
        <el-table-column prop="pnl_pct" label="盈亏%" width="100" align="right">
          <template #default="{ row }"><span :class="row.pnl_pct >= 0 ? 'text-success' : 'text-danger'">{{ (row.pnl_pct * 100).toFixed(2) }}%</span></template>
        </el-table-column>
      </el-table>
    </el-card>

    <!-- 图表 -->
    <el-row :gutter="20" style="margin-top: 20px">
      <el-col :xs="24" :lg="16">
        <el-card shadow="hover">
          <template #header><span>收益曲线</span></template>
          <div ref="equityChartRef" style="height: 350px"></div>
        </el-card>
      </el-col>
      <el-col :xs="24" :lg="8">
        <el-card shadow="hover">
          <template #header><span>资产配置</span></template>
          <div ref="allocationChartRef" style="height: 350px"></div>
        </el-card>
      </el-col>
    </el-row>

    <!-- 风险指标 -->
    <el-row :gutter="20" style="margin-top: 20px">
      <el-col :xs="24" :sm="12" :md="6" v-for="item in riskMetrics" :key="item.label">
        <el-card shadow="hover">
          <div class="stat-item">
            <div class="stat-label">{{ item.label }}</div>
            <div class="stat-value">{{ item.value }}</div>
          </div>
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import * as echarts from 'echarts'
import { getPortfolios, getPortfolioReturns } from '@/api/portfolio'

const summary = ref([
  { label: '总资产', value: '¥1,234,567' },
  { label: '持仓市值', value: '¥567,890' },
  { label: '可用资金', value: '¥666,677' },
  { label: '总收益', value: '+23.4%' }
])
const positions = ref<any[]>([])
const riskMetrics = ref([
  { label: '夏普比率', value: 1.82 },
  { label: '最大回撤', value: '-8.23%' },
  { label: '波动率', value: '12.5%' },
  { label: '卡尔玛比率', value: 2.25 }
])
const equityChartRef = ref<HTMLDivElement>()
const allocationChartRef = ref<HTMLDivElement>()

const loadData = async () => {
  try {
    const res = await getPortfolios()
    if (res.data) {
      summary.value[0].value = '¥' + res.data.total_equity?.toLocaleString() || '¥0'
      positions.value = res.data.positions || []
    }
  } catch { console.error('加载数据失败') }
}

const renderCharts = () => {
  if (!equityChartRef.value || !allocationChartRef.value) return
  const eqChart = echarts.init(equityChartRef.value)
  const alChart = echarts.init(allocationChartRef.value)
  eqChart.setOption({
    tooltip: { trigger: 'axis' },
    grid: { left: '3%', right: '4%', bottom: '3%', containLabel: true },
    xAxis: { type: 'category', data: ['01-01', '01-02', '01-03', '01-04', '01-05'] },
    yAxis: { type: 'value', axisLabel: { formatter: '¥{value}' } },
    series: [{ name: '净值', type: 'line', smooth: true, data: [100000, 102000, 105000, 103000, 108000] }]
  })
  alChart.setOption({
    tooltip: { trigger: 'item' },
    legend: { orient: 'vertical', left: 'left' },
    series: [{ name: '资产配置', type: 'pie', radius: '60%', data: [{ value: 40, name: '期货' }, { value: 30, name: '股票' }, { value: 20, name: '基金' }, { value: 10, name: '现金' }] }]
  })
}

onMounted(() => { loadData(); renderCharts() })
</script>

<style scoped lang="scss">
.portfolio-container { padding: 20px; }
.stats-row { margin-bottom: 20px; }
.stat-item { text-align: center;
  .stat-label { font-size: 14px; color: #909399; margin-bottom: 8px; }
  .stat-value { font-size: 24px; font-weight: bold; }
}
.table-card { margin-bottom: 20px; }
.text-success { color: #67C23A; }
.text-danger { color: #F56C6C; }
</style>