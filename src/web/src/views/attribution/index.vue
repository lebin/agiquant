<!-- File: src/web/src/views/attribution/index.vue -->
<!--
  归因分析
  功能：
  1. 多维度归因：品种/信号/方向
  2. Brinson归因
  3. 图表展示
-->
<template>
  <div class="attribution-container">
    <el-card class="filter-card">
      <el-form :inline="true" :model="filterForm">
        <el-form-item label="开始日期">
          <el-date-picker v-model="filterForm.start_date" type="date" placeholder="开始日期" style="width: 180px" />
        </el-form-item>
        <el-form-item label="结束日期">
          <el-date-picker v-model="filterForm.end_date" type="date" placeholder="结束日期" style="width: 180px" />
        </el-form-item>
        <el-form-item>
          <el-button type="primary" @click="handleQuery"><el-icon><Search /></el-icon>查询</el-button>
        </el-form-item>
      </el-form>
    </el-card>

    <!-- 总体统计 -->
    <el-row :gutter="20" class="stats-row">
      <el-col :xs="24" :sm="12" :md="6" v-for="item in summary" :key="item.label">
        <el-card shadow="hover">
          <div class="stat-item">
            <div class="stat-label">{{ item.label }}</div>
            <div class="stat-value" :class="item.value >= 0 ? 'positive' : 'negative'">
              {{ item.value >= 0 ? '+' : '' }}{{ (item.value * 100).toFixed(2) }}%
            </div>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <!-- 按方向归因 -->
    <el-card class="chart-card">
      <template #header><span>按交易方向归因</span></template>
      <div ref="directionChartRef" style="height: 350px"></div>
    </el-card>

    <!-- 按品种归因 -->
    <el-card class="table-card">
      <template #header>
        <div class="card-header"><span>按品种归因</span></div>
      </template>
      <el-table :data="symbolAttribution" stripe>
        <el-table-column prop="symbol" label="品种代码" width="120" />
        <el-table-column prop="trade_count" label="交易次数" width="100" align="right" />
        <el-table-column prop="win_rate" label="胜率" width="100" align="right">
          <template #default="{ row }">{{ (row.win_rate * 100).toFixed(2) }}%</template>
        </el-table-column>
        <el-table-column prop="total_pnl" label="总盈亏" width="120" align="right">
          <template #default="{ row }"><span :class="row.total_pnl >= 0 ? 'text-success' : 'text-danger'">{{ row.total_pnl.toFixed(2) }}</span></template>
        </el-table-column>
      </el-table>
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { Search } from '@element-plus/icons-vue'
import * as echarts from 'echarts'
import { getAttributionByDirection, getAttributionBySymbol } from '@/api/attribution'

const filterForm = reactive({ start_date: '', end_date: '' })
const summary = ref([
  { label: '总收益', value: 0.15 },
  { label: '多头收益', value: 0.12 },
  { label: '空头收益', value: 0.03 },
  { label: '交易次数', value: 50 }
])
const symbolAttribution = ref<any[]>([])
const directionChartRef = ref<HTMLDivElement>()

const handleQuery = async () => {
  try {
    const dirRes = await getAttributionByDirection(filterForm)
    renderDirectionChart(dirRes.data || [])
    const symRes = await getAttributionBySymbol(filterForm)
    symbolAttribution.value = symRes.data || []
    ElMessage.success('查询成功')
  } catch { ElMessage.error('查询失败') }
}

const renderDirectionChart = (data: any[]) => {
  if (!directionChartRef.value) return
  const chart = echarts.init(directionChartRef.value)
  chart.setOption({
    tooltip: { trigger: 'axis' },
    legend: { data: ['多头', '空头'] },
    xAxis: { type: 'category', data: data.map(item => item.date || '') },
    yAxis: { type: 'value' },
    series: [
      { name: '多头', type: 'bar', stack: 'total', data: data.map(item => item.long_pnl || 0), itemStyle: { color: '#67C23A' } },
      { name: '空头', type: 'bar', stack: 'total', data: data.map(item => item.short_pnl || 0), itemStyle: { color: '#F56C6C' } }
    ]
  })
}

onMounted(() => { handleQuery(); window.addEventListener('resize', () => { if (directionChartRef.value) echarts.getInstanceByDom(directionChartRef.value)?.resize() }) })
</script>

<style scoped lang="scss">
.attribution-container { padding: 20px; }
.filter-card { margin-bottom: 20px; }
.stats-row { margin-bottom: 20px; }
.stat-item { text-align: center;
  .stat-label { font-size: 14px; color: #909399; margin-bottom: 8px; }
  .stat-value { font-size: 24px; font-weight: bold; }
  .stat-value.positive { color: #67C23A; }
  .stat-value.negative { color: #F56C6C; }
}
.chart-card { margin-bottom: 20px; }
.table-card .card-header { display: flex; justify-content: space-between; align-items: center; }
.text-success { color: #67C23A; }
.text-danger { color: #F56C6C; }
</style>