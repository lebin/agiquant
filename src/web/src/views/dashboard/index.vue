<!--
  文件名: index.vue
  相对路径: src/web/src/views/dashboard/index.vue
  功能: 仪表盘，统计卡片+收益曲线+资产配置
  开源协议: AGPL-3.0
  版权与作者: Copyright (c) 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
  创建日期: 2026-06-27
-->
<template>
  <div>
    <el-row :gutter="16" style="margin-bottom: 16px">
      <el-col :span="6" v-for="s in stats" :key="s.label">
        <el-card shadow="hover">
          <div style="font-size: 13px; color: #909399">{{ s.label }}</div>
          <div style="font-size: 28px; font-weight: 700; margin-top: 4px" :style="{ color: s.color }">{{ s.value }}</div>
        </el-card>
      </el-col>
    </el-row>
    <el-row :gutter="16">
      <el-col :span="16">
        <el-card header="收益曲线"><div ref="returnsChart" style="height: 350px"></div></el-card>
      </el-col>
      <el-col :span="8">
        <el-card header="资产配置"><div ref="allocChart" style="height: 350px"></div></el-card>
      </el-col>
    </el-row>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import * as echarts from 'echarts'
import { getDashboardStats, getDashboardReturns, getDashboardAllocation } from '../../api'

const stats = ref([
  { label: '策略总数', value: '--', color: '#409EFF' },
  { label: '运行策略', value: '--', color: '#67c23a' },
  { label: '今日信号', value: '--', color: '#e6a23c' },
  { label: '持仓品种', value: '--', color: '#f56c6c' },
])
const returnsChart = ref()
const allocChart = ref()

onMounted(async () => {
  try {
    const [statsRes, returnsRes, allocRes] = await Promise.all([
      getDashboardStats().catch(() => null),
      getDashboardReturns().catch(() => null),
      getDashboardAllocation().catch(() => null),
    ])
    if (statsRes?.data) {
      const d = statsRes.data
      stats.value[0].value = d.total_strategies ?? 20
      stats.value[1].value = d.running_strategies ?? 8
      stats.value[2].value = d.today_signals ?? 15
      stats.value[3].value = d.positions_count ?? 12
    }
    if (returnsRes?.data && returnsChart.value) {
      const chart = echarts.init(returnsChart.value)
      const d = returnsRes.data
      chart.setOption({
        tooltip: { trigger: 'axis' },
        grid: { left: '3%', right: '4%', bottom: '3%', containLabel: true },
        xAxis: { type: 'category', data: d.dates || [] },
        yAxis: { type: 'value' },
        series: [{ name: '组合收益', type: 'line', smooth: true, data: d.values || [], areaStyle: { color: 'rgba(64,158,255,0.1)' } }]
      })
      window.addEventListener('resize', () => chart.resize())
    }
    if (allocRes?.data && allocChart.value) {
      const chart = echarts.init(allocChart.value)
      chart.setOption({
        tooltip: { trigger: 'item' },
        series: [{ type: 'pie', radius: ['40%', '70%'], data: (allocRes.data || []).map(i => ({ name: i.name, value: i.value })) }]
      })
      window.addEventListener('resize', () => chart.resize())
    }
  } catch (e) { console.error(e) }
})
</script>
