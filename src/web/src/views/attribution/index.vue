<!-- File: src/web/src/views/attribution/index.vue -->

<template>
  <div class="attribution-container">
    <!-- 筛选条件 -->
    <el-card class="filter-card">
      <el-form :inline="true" :model="filterForm">
        <el-form-item label="开始日期">
          <el-date-picker
            v-model="filterForm.start_date"
            type="date"
            placeholder="选择开始日期"
            style="width: 180px"
          />
        </el-form-item>
        <el-form-item label="结束日期">
          <el-date-picker
            v-model="filterForm.end_date"
            type="date"
            placeholder="选择结束日期"
            style="width: 180px"
          />
        </el-form-item>
        <el-form-item label="策略">
          <el-select v-model="filterForm.strategy_id" placeholder="全部策略" clearable style="width: 200px">
            <el-option
              v-for="strategy in strategyList"
              :key="strategy.id"
              :label="strategy.name"
              :value="strategy.id"
            />
          </el-select>
        </el-form-item>
        <el-form-item>
          <el-button type="primary" @click="handleQuery">
            <el-icon><Search /></el-icon>
            查询
          </el-button>
          <el-button @click="handleReset">重置</el-button>
        </el-form-item>
      </el-form>
    </el-card>

    <!-- 总体统计 -->
    <el-row :gutter="20" class="stats-row">
      <el-col :xs="24" :sm="12" :md="6">
        <el-card shadow="hover">
          <div class="stat-item">
            <div class="stat-label">总收益</div>
            <div class="stat-value" :class="summary.total_return >= 0 ? 'positive' : 'negative'">
              {{ (summary.total_return * 100).toFixed(2) }}%
            </div>
          </div>
        </el-card>
      </el-col>
      <el-col :xs="24" :sm="12" :md="6">
        <el-card shadow="hover">
          <div class="stat-item">
            <div class="stat-label">多头收益</div>
            <div class="stat-value" :class="summary.long_return >= 0 ? 'positive' : 'negative'">
              {{ (summary.long_return * 100).toFixed(2) }}%
            </div>
          </div>
        </el-card>
      </el-col>
      <el-col :xs="24" :sm="12" :md="6">
        <el-card shadow="hover">
          <div class="stat-item">
            <div class="stat-label">空头收益</div>
            <div class="stat-value" :class="summary.short_return >= 0 ? 'positive' : 'negative'">
              {{ (summary.short_return * 100).toFixed(2) }}%
            </div>
          </div>
        </el-card>
      </el-col>
      <el-col :xs="24" :sm="12" :md="6">
        <el-card shadow="hover">
          <div class="stat-item">
            <div class="stat-label">交易次数</div>
            <div class="stat-value">{{ summary.trade_count || 0 }}</div>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <!-- 按方向归因 -->
    <el-card class="chart-card">
      <template #header>
        <div class="card-header">
          <span>按交易方向归因</span>
        </div>
      </template>
      <div ref="directionChartRef" style="height: 350px"></div>
    </el-card>

    <!-- 按信号类型归因 -->
    <el-card class="chart-card">
      <template #header>
        <div class="card-header">
          <span>按信号类型归因</span>
        </div>
      </template>
      <div ref="signalChartRef" style="height: 350px"></div>
    </el-card>

    <!-- 按品种归因表格 -->
    <el-card class="table-card">
      <template #header>
        <div class="card-header">
          <span>按品种归因</span>
          <el-button type="primary" size="small" @click="handleExport">
            <el-icon><Download /></el-icon>
            导出
          </el-button>
        </div>
      </template>

      <el-table
        v-loading="loading"
        :data="symbolAttribution"
        stripe
        style="width: 100%"
      >
        <el-table-column prop="symbol" label="品种代码" width="120" fixed />
        <el-table-column prop="name" label="品种名称" min-width="150" />
        <el-table-column prop="trade_count" label="交易次数" width="100" align="right" />
        <el-table-column prop="win_rate" label="胜率" width="100" align="right">
          <template #default="{ row }">
            {{ (row.win_rate * 100).toFixed(2) }}%
          </template>
        </el-table-column>
        <el-table-column prop="total_pnl" label="总盈亏" width="120" align="right">
          <template #default="{ row }">
            <span :class="row.total_pnl >= 0 ? 'text-success' : 'text-danger'">
              {{ row.total_pnl.toFixed(2) }}
            </span>
          </template>
        </el-table-column>
        <el-table-column prop="avg_pnl" label="平均盈亏" width="120" align="right">
          <template #default="{ row }">
            <span :class="row.avg_pnl >= 0 ? 'text-success' : 'text-danger'">
              {{ row.avg_pnl.toFixed(2) }}
            </span>
          </template>
        </el-table-column>
        <el-table-column prop="max_profit" label="最大盈利" width="120" align="right">
          <template #default="{ row }">
            <span class="text-success">{{ row.max_profit.toFixed(2) }}</span>
          </template>
        </el-table-column>
        <el-table-column prop="max_loss" label="最大亏损" width="120" align="right">
          <template #default="{ row }">
            <span class="text-danger">{{ row.max_loss.toFixed(2) }}</span>
          </template>
        </el-table-column>
      </el-table>
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted, nextTick } from 'vue'
import { ElMessage } from 'element-plus'
import { Search, Download } from '@element-plus/icons-vue'
import * as echarts from 'echarts'
import { getAttributionReport, getAttributionByDirection, getAttributionBySignalType, getAttributionBySymbol } from '@/api/attribution'
import { getStrategies } from '@/api/strategy'

// 筛选表单
const filterForm = reactive({
  start_date: '',
  end_date: '',
  strategy_id: ''
})

// 策略列表
const strategyList = ref<any[]>([])

// 总体统计
const summary = ref<any>({
  total_return: 0,
  long_return: 0,
  short_return: 0,
  trade_count: 0
})

// 图表引用
const directionChartRef = ref<HTMLElement>()
const signalChartRef = ref<HTMLElement>()

// 表格数据
const loading = ref(false)
const symbolAttribution = ref<any[]>([])

// 加载策略列表
const loadStrategies = async () => {
  try {
    const res = await getStrategies()
    strategyList.value = res.data?.items || []
  } catch (error) {
    console.error('加载策略列表失败', error)
  }
}

// 查询归因分析
const handleQuery = async () => {
  loading.value = true
  try {
    // 获取总体报告
    const reportRes = await getAttributionReport(filterForm)
    summary.value = reportRes.data?.summary || {}

    // 获取按方向归因
    const directionRes = await getAttributionByDirection(filterForm)
    renderDirectionChart(directionRes.data || [])

    // 获取按信号类型归因
    const signalRes = await getAttributionBySignalType(filterForm)
    renderSignalChart(signalRes.data || [])

    // 获取按品种归因
    const symbolRes = await getAttributionBySymbol(filterForm)
    symbolAttribution.value = symbolRes.data || []

    ElMessage.success('查询成功')
  } catch (error) {
    ElMessage.error('查询失败')
  } finally {
    loading.value = false
  }
}

// 重置
const handleReset = () => {
  filterForm.start_date = ''
  filterForm.end_date = ''
  filterForm.strategy_id = ''
  handleQuery()
}

// 渲染方向图表
const renderDirectionChart = (data: any[]) => {
  if (!directionChartRef.value) return
  
  const chart = echarts.init(directionChartRef.value)
  const option = {
    tooltip: {
      trigger: 'axis',
      axisPointer: { type: 'shadow' }
    },
    legend: {
      data: ['多头', '空头']
    },
    xAxis: {
      type: 'category',
      data: data.map(item => item.date)
    },
    yAxis: {
      type: 'value'
    },
    series: [
      {
        name: '多头',
        type: 'bar',
        stack: 'total',
        data: data.map(item => item.long_pnl),
        itemStyle: { color: '#67C23A' }
      },
      {
        name: '空头',
        type: 'bar',
        stack: 'total',
        data: data.map(item => item.short_pnl),
        itemStyle: { color: '#F56C6C' }
      }
    ]
  }
  chart.setOption(option)
}

// 渲染信号图表
const renderSignalChart = (data: any[]) => {
  if (!signalChartRef.value) return
  
  const chart = echarts.init(signalChartRef.value)
  const option = {
    tooltip: {
      trigger: 'item'
    },
    legend: {
      orient: 'vertical',
      left: 'left'
    },
    series: [
      {
        name: '信号类型',
        type: 'pie',
        radius: '60%',
        data: data.map(item => ({
          name: item.signal_type,
          value: item.pnl
        })),
        emphasis: {
          itemStyle: {
            shadowBlur: 10,
            shadowOffsetX: 0,
            shadowColor: 'rgba(0, 0, 0, 0.5)'
          }
        }
      }
    ]
  }
  chart.setOption(option)
}

// 导出
const handleExport = () => {
  ElMessage.info('导出功能开发中')
  // TODO: 实现Excel导出
}

onMounted(() => {
  loadStrategies()
  handleQuery()
  
  // 监听窗口大小变化
  window.addEventListener('resize', () => {
    nextTick(() => {
      if (directionChartRef.value) {
        const chart = echarts.getInstanceByDom(directionChartRef.value)
        chart?.resize()
      }
      if (signalChartRef.value) {
        const chart = echarts.getInstanceByDom(signalChartRef.value)
        chart?.resize()
      }
    })
  })
})
</script>

<style scoped lang="scss">
.attribution-container {
  padding: 20px;
}

.filter-card {
  margin-bottom: 20px;
}

.stats-row {
  margin-bottom: 20px;
}

.stat-item {
  text-align: center;
  
  .stat-label {
    font-size: 14px;
    color: #909399;
    margin-bottom: 8px;
  }
  
  .stat-value {
    font-size: 24px;
    font-weight: bold;
    
    &.positive {
      color: #67C23A;
    }
    
    &.negative {
      color: #F56C6C;
    }
  }
}

.chart-card {
  margin-bottom: 20px;
  
  .card-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
  }
}

.table-card {
  .card-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
  }
}

.text-success {
  color: #67C23A;
}

.text-danger {
  color: #F56C6C;
}
</style>
