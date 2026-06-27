<!--
  文件名: index.vue
  相对路径: src/web/src/views/dashboard/index.vue
  功能: 仪表盘，统计卡片+收益曲线+资产配置（美化版）
  开源协议: AGPL-3.0
  版权与作者: Copyright (c) 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
  创建日期: 2026-06-27
-->
<template>
  <div class="dashboard-page">
    <!-- 统计卡片 -->
    <div class="stat-grid">
      <div class="stat-card" v-for="(s, i) in stats" :key="i" :class="s.type">
        <div class="stat-label">{{ s.label }}</div>
        <div class="stat-value">{{ s.value }}</div>
      </div>
    </div>

    <!-- 图表区域 -->
    <el-row :gutter="16">
      <el-col :span="16">
        <div class="page-card">
          <div class="page-card-header">
            <span class="page-card-title">📈 收益曲线</span>
            <el-radio-group v-model="returnsDays" size="small" @change="loadReturnsChart">
              <el-radio-button :value="7">7天</el-radio-button>
              <el-radio-button :value="30">30天</el-radio-button>
              <el-radio-button :value="90">90天</el-radio-button>
            </el-radio-group>
          </div>
          <div ref="returnsChartDom" style="height: 350px"></div>
        </div>
      </el-col>
      <el-col :span="8">
        <div class="page-card">
          <div class="page-card-header">
            <span class="page-card-title">🥧 资产配置</span>
          </div>
          <div ref="allocationChartDom" style="height: 350px"></div>
        </div>
      </el-col>
    </el-row>

    <!-- 快捷操作 -->
    <div class="page-card" style="margin-top: 16px">
      <div class="page-card-header">
        <span class="page-card-title">🚀 快捷操作</span>
      </div>
      <div class="quick-actions">
        <router-link to="/market" class="quick-action-btn">
          <span class="action-icon">📈</span>
          <span>行情中心</span>
        </router-link>
        <router-link to="/kline" class="quick-action-btn">
          <span class="action-icon">📊</span>
          <span>K线图表</span>
        </router-link>
        <router-link to="/strategy" class="quick-action-btn">
          <span class="action-icon">🎯</span>
          <span>策略管理</span>
        </router-link>
        <router-link to="/backtest" class="quick-action-btn">
          <span class="action-icon">🔬</span>
          <span>回测分析</span>
        </router-link>
        <router-link to="/risk" class="quick-action-btn">
          <span class="action-icon">🛡️</span>
          <span>风险控制</span>
        </router-link>
        <router-link to="/report" class="quick-action-btn">
          <span class="action-icon">📋</span>
          <span>报告中心</span>
        </router-link>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import * as echarts from 'echarts'
import { getDashboardStats, getDashboardReturns, getDashboardAllocation } from '../../api'

const stats = ref([
  { label: '策略总数', value: '--', type: 'info' },
  { label: '运行策略', value: '--', type: 'success' },
  { label: '今日信号', value: '--', type: 'warning' },
  { label: '持仓品种', value: '--', type: 'danger' },
])

const returnsDays = ref(30)
const returnsChartDom = ref()
const allocationChartDom = ref()
let returnsChart = null
let allocationChart = null

const loadStats = async () => {
  try {
    const res = await getDashboardStats()
    const d = res.data || {}
    stats.value[0].value = d.total_strategies ?? 20
    stats.value[1].value = d.running_strategies ?? 8
    stats.value[2].value = d.today_signals ?? 15
    stats.value[3].value = d.positions_count ?? 12
  } catch (e) { console.error(e) }
}

const loadReturnsChart = async () => {
  try {
    const res = await getDashboardReturns(returnsDays.value)
    const d = res.data || {}
    if (!returnsChartDom.value) return

    if (!returnsChart) {
      returnsChart = echarts.init(returnsChartDom.value)
    }

    returnsChart.setOption({
      tooltip: { trigger: 'axis', backgroundColor: 'rgba(50,50,50,0.9)', textStyle: { color: '#fff' } },
      grid: { left: '3%', right: '4%', bottom: '3%', top: '10%', containLabel: true },
      xAxis: {
        type: 'category',
        data: d.dates || [],
        boundaryGap: false,
        axisLabel: { color: '#999', fontSize: 11 },
        axisLine: { lineStyle: { color: '#e4e7ed' } }
      },
      yAxis: {
        type: 'value',
        axisLabel: { color: '#999', fontSize: 11 },
        splitLine: { lineStyle: { color: '#f5f5f5' } }
      },
      series: [{
        name: '组合收益',
        type: 'line',
        smooth: true,
        data: d.values || [],
        symbol: 'none',
        lineStyle: { color: '#409EFF', width: 2 },
        areaStyle: {
          color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
            { offset: 0, color: 'rgba(64,158,255,0.3)' },
            { offset: 1, color: 'rgba(64,158,255,0.02)' }
          ])
        }
      }],
      animation: true
    })
  } catch (e) { console.error(e) }
}

const loadAllocationChart = async () => {
  try {
    const res = await getDashboardAllocation()
    const d = res.data || []
    if (!allocationChartDom.value || !d.length) return

    if (!allocationChart) {
      allocationChart = echarts.init(allocationChartDom.value)
    }

    const colors = ['#409EFF', '#67c23a', '#e6a23c', '#f56c6c', '#909399', '#b37feb']
    allocationChart.setOption({
      tooltip: {
        trigger: 'item',
        formatter: '{b}: {d}%'
      },
      legend: {
        orient: 'vertical',
        right: '5%',
        top: 'center',
        icon: 'circle',
        itemWidth: 10,
        itemHeight: 10,
        textStyle: { fontSize: 12, color: '#606266' }
      },
      series: [{
        type: 'pie',
        radius: ['45%', '72%'],
        center: ['35%', '50%'],
        avoidLabelOverlap: false,
        itemStyle: {
          borderRadius: 6,
          borderColor: '#fff',
          borderWidth: 3
        },
        label: {
          show: false
        },
        emphasis: {
          label: { show: true, fontSize: 14, fontWeight: 'bold' },
          itemStyle: { shadowBlur: 10, shadowOffsetX: 0, shadowColor: 'rgba(0,0,0,0.2)' }
        },
        data: d.map((item, i) => ({
          name: item.name,
          value: item.value,
          itemStyle: { color: colors[i % colors.length] }
        }))
      }]
    })
  } catch (e) { console.error(e) }
}

onMounted(() => {
  loadStats()
  loadReturnsChart()
  loadAllocationChart()
  window.addEventListener('resize', () => {
    returnsChart?.resize()
    allocationChart?.resize()
  })
})
</script>

<style scoped>
.dashboard-page {
  animation: fadeIn 0.3s ease;
}
@keyframes fadeIn { from { opacity: 0; transform: translateY(10px); } to { opacity: 1; transform: translateY(0); } }

.quick-actions {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(140px, 1fr));
  gap: 12px;
}
.quick-action-btn {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 8px;
  padding: 20px 16px;
  background: #f5f7fa;
  border-radius: 10px;
  text-decoration: none;
  color: #606266;
  transition: all 0.2s;
  border: 1px solid transparent;
}
.quick-action-btn:hover {
  background: #ecf5ff;
  color: #409EFF;
  border-color: #b3d8ff;
  transform: translateY(-2px);
  box-shadow: 0 4px 12px rgba(64,158,255,0.15);
}
.action-icon {
  font-size: 28px;
}
</style>
