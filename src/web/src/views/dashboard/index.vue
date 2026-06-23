<!-- File: src/web/src/views/dashboard/index.vue -->

<template>
  <div class="dashboard-container">
    <!-- 统计卡片 -->
    <el-row :gutter="20" class="mb-4">
      <el-col :xs="12" :sm="6" v-for="item in statsCards" :key="item.title">
        <el-card shadow="hover" class="stat-card">
          <div class="stat-content">
            <div class="stat-icon" :style="{ backgroundColor: item.color }">
              <el-icon><component :is="item.icon" /></el-icon>
            </div>
            <div class="stat-info">
              <div class="stat-title">{{ item.title }}</div>
              <div class="stat-value">{{ item.value }}</div>
            </div>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <!-- 图表区域 -->
    <el-row :gutter="20" class="mb-4">
      <el-col :xs="24" :lg="16">
        <el-card shadow="hover">
          <template #header>
            <div class="card-header">
              <span>收益曲线</span>
              <el-radio-group v-model="returnPeriod" size="small">
                <el-radio-button label="7d">近7天</el-radio-button>
                <el-radio-button label="30d">近30天</el-radio-button>
                <el-radio-button label="90d">近90天</el-radio-button>
              </el-radio-group>
            </div>
          </template>
          <div ref="returnsChartRef" style="height: 350px"></div>
        </el-card>
      </el-col>
      
      <el-col :xs="24" :lg="8">
        <el-card shadow="hover">
          <template #header>
            <span>资产配置</span>
          </template>
          <div ref="allocationChartRef" style="height: 350px"></div>
        </el-card>
      </el-col>
    </el-row>

    <!-- K线图和策略列表 -->
    <el-row :gutter="20">
      <el-col :xs="24" :lg="16">
        <el-card shadow="hover">
          <template #header>
            <div class="card-header">
              <span>K线图</span>
              <el-select v-model="selectedSymbol" placeholder="选择品种" style="width: 150px">
                <el-option label="BTC/USDT" value="BTC_USDT" />
                <el-option label="ETH/USDT" value="ETH_USDT" />
                <el-option label="沪深300" value="CSI300" />
              </el-select>
            </div>
          </template>
          <div ref="klineChartRef" style="height: 450px"></div>
        </el-card>
      </el-col>
      
      <el-col :xs="24" :lg="8">
        <el-card shadow="hover">
          <template #header>
            <div class="card-header">
              <span>运行中策略</span>
              <el-button type="primary" size="small" @click="goToStrategy">管理</el-button>
            </div>
          </template>
          <el-table :data="runningStrategies" style="width: 100%" :max-height="400">
            <el-table-column prop="name" label="策略名称" />
            <el-table-column prop="status" label="状态" width="80">
              <template #default="{ row }">
                <el-tag :type="row.status === 'running' ? 'success' : 'info'" size="small">
                  {{ row.status === 'running' ? '运行中' : '已停止' }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="profit" label="收益" width="100">
              <template #default="{ row }">
                <span :class="row.profit >= 0 ? 'text-success' : 'text-danger'">
                  {{ row.profit >= 0 ? '+' : '' }}{{ row.profit }}%
                </span>
              </template>
            </el-table-column>
          </el-table>
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, watch } from 'vue'
import { useRouter } from 'vue-router'
import * as echarts from 'echarts'
import { init as initKline } from 'klinecharts'

const router = useRouter()

// 统计数据
const statsCards = ref([
  { title: '总资产', value: '¥1,234,567', icon: 'Money', color: '#409EFF' },
  { title: '今日收益', value: '+¥12,345', icon: 'TrendCharts', color: '#67C23A' },
  { title: '运行策略', value: '8', icon: 'Cpu', color: '#E6A23C' },
  { title: '持仓品种', value: '15', icon: 'DataBoard', color: '#F56C6C' }
])

// 收益周期
const returnPeriod = ref('30d')

// 选择的交易品种
const selectedSymbol = ref('BTC_USDT')

// 运行中的策略
const runningStrategies = ref([
  { name: '均线策略', status: 'running', profit: 12.5 },
  { name: '突破策略', status: 'running', profit: 8.3 },
  { name: '套利策略', status: 'stopped', profit: -2.1 },
  { name: '趋势跟踪', status: 'running', profit: 15.7 }
])

// 图表引用
const returnsChartRef = ref<HTMLDivElement>()
const allocationChartRef = ref<HTMLDivElement>()
const klineChartRef = ref<HTMLDivElement>()

let returnsChart: echarts.ECharts | null = null
let allocationChart: echarts.ECharts | null = null
let klineChart: any = null

// 初始化收益曲线图
const initReturnsChart = () => {
  if (!returnsChartRef.value) return
  
  returnsChart = echarts.init(returnsChartRef.value)
  
  const option = {
    tooltip: {
      trigger: 'axis'
    },
    grid: {
      left: '3%',
      right: '4%',
      bottom: '3%',
      containLabel: true
    },
    xAxis: {
      type: 'category',
      boundaryGap: false,
      data: ['01-01', '01-02', '01-03', '01-04', '01-05', '01-06', '01-07']
    },
    yAxis: {
      type: 'value',
      axisLabel: {
        formatter: '{value}%'
      }
    },
    series: [
      {
        name: '收益率',
        type: 'line',
        smooth: true,
        data: [5, 8, 12, 10, 15, 18, 20],
        areaStyle: {
          color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
            { offset: 0, color: 'rgba(64, 158, 255, 0.3)' },
            { offset: 1, color: 'rgba(64, 158, 255, 0.05)' }
          ])
        },
        itemStyle: {
          color: '#409EFF'
        }
      }
    ]
  }
  
  returnsChart.setOption(option)
}

// 初始化资产配置图
const initAllocationChart = () => {
  if (!allocationChartRef.value) return
  
  allocationChart = echarts.init(allocationChartRef.value)
  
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
        name: '资产配置',
        type: 'pie',
        radius: '60%',
        data: [
          { value: 40, name: '股票' },
          { value: 30, name: '期货' },
          { value: 20, name: '数字货币' },
          { value: 10, name: '现金' }
        ],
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
  
  allocationChart.setOption(option)
}

// 初始化K线图
const initKlineChart = () => {
  if (!klineChartRef.value) return
  
  klineChart = initKline(klineChartRef.value)
  
  // 模拟K线数据
  const dataList = []
  const basePrice = 50000
  for (let i = 0; i < 100; i++) {
    const open = basePrice + Math.random() * 1000 - 500
    const close = open + Math.random() * 1000 - 500
    const high = Math.max(open, close) + Math.random() * 500
    const low = Math.min(open, close) - Math.random() * 500
    dataList.push({
      timestamp: Date.now() - (100 - i) * 86400000,
      open,
      high,
      low,
      close,
      volume: Math.random() * 1000
    })
  }
  
  klineChart.applyNewData(dataList)
}

// 跳转到策略管理
const goToStrategy = () => {
  router.push('/strategy')
}

// 监听周期变化
watch(returnPeriod, () => {
  initReturnsChart()
})

// 监听品种变化
watch(selectedSymbol, () => {
  initKlineChart()
})

onMounted(() => {
  initReturnsChart()
  initAllocationChart()
  initKlineChart()
  
  // 响应式调整
  window.addEventListener('resize', () => {
    returnsChart?.resize()
    allocationChart?.resize()
  })
})
</script>

<style scoped lang="scss">
.dashboard-container {
  padding: 0;
}

.stat-card {
  margin-bottom: 20px;
  
  .stat-content {
    display: flex;
    align-items: center;
    gap: 15px;
    
    .stat-icon {
      width: 60px;
      height: 60px;
      border-radius: 8px;
      display: flex;
      align-items: center;
      justify-content: center;
      font-size: 28px;
      color: #fff;
    }
    
    .stat-info {
      flex: 1;
      
      .stat-title {
        font-size: 14px;
        color: #909399;
        margin-bottom: 8px;
      }
      
      .stat-value {
        font-size: 24px;
        font-weight: bold;
        color: #303133;
      }
    }
  }
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.text-success {
  color: #67C23A;
}

.text-danger {
  color: #F56C6C;
}

.mb-4 {
  margin-bottom: 20px;
}
</style>
