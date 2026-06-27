<!--
  文件名: index.vue
  相对路径: src/web/src/views/portfolio/index.vue
  功能: 投资组合，资产概览+权益曲线
  开源协议: AGPL-3.0
  版权与作者: Copyright (c) 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
  创建日期: 2026-06-27
-->
<template>
  <el-card header="投资组合">
    <el-row :gutter="16" style="margin-bottom: 16px">
      <el-col :span="6" v-for="s in summaryItems" :key="s.label">
        <el-statistic :title="s.label" :value="s.value" />
      </el-col>
    </el-row>
    <el-card header="权益曲线"><div ref="chartDom" style="height: 350px"></div></el-card>
  </el-card>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import * as echarts from 'echarts'
import { getPortfolioSummary, getEquityCurve } from '../../api'

const summaryItems = ref([])
const chartDom = ref()

onMounted(async () => {
  try {
    const [sRes, eRes] = await Promise.all([getPortfolioSummary().catch(() => null), getEquityCurve(30).catch(() => null)])
    if (sRes?.data) {
      const d = sRes.data
      summaryItems.value = [
        { label: '总资产', value: d.total_equity || 0 }, { label: '现金', value: d.cash || 0 },
        { label: '持仓市值', value: d.market_value || 0 }, { label: '总盈亏', value: d.total_pnl || 0 },
      ]
    }
    if (eRes?.data && chartDom.value) {
      const chart = echarts.init(chartDom.value)
      chart.setOption({
        tooltip: { trigger: 'axis' }, grid: { left: '3%', right: '4%', bottom: '3%', containLabel: true },
        xAxis: { type: 'category', data: eRes.data.dates || [] },
        yAxis: { type: 'value' },
        series: [{ name: '权益', type: 'line', smooth: true, data: eRes.data.values || [], areaStyle: { color: 'rgba(64,158,255,0.1)' } }]
      })
      window.addEventListener('resize', () => chart.resize())
    }
  } catch (e) { console.error(e) }
})
</script>
