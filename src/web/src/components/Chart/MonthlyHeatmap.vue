<!-- File: src/web/src/components/Chart/MonthlyHeatmap.vue -->
<!--
  月度收益热力图组件
  功能：基于 ECharts 封装，展示月度收益分布
-->
<template>
  <div ref="chartRef" :style="{ height: height, width: '100%' }"></div>
</template>

<script setup lang="ts">
import { ref, onMounted, onUnmounted, watch, nextTick } from 'vue'
import * as echarts from 'echarts'

const props = withDefaults(defineProps<{
  data?: { years: number[]; months: string[]; data: number[][] }
  height?: string
}>(), {
  data: () => ({ years: [], months: [], data: [] }),
  height: '300px'
})

const chartRef = ref<HTMLDivElement>()
let chart: echarts.ECharts | null = null

const initChart = () => {
  if (!chartRef.value) return
  chart = echarts.init(chartRef.value)
  renderChart()
}

const renderChart = () => {
  if (!chart) return
  const { years, months, data } = props.data
  if (!years.length || !months.length || !data.length) {
    chart.setOption({ title: { text: '暂无数据', left: 'center', top: 'center' } })
    return
  }
  // 构建热力图数据
  const seriesData: any[] = []
  data.forEach((row, rowIdx) => {
    row.forEach((val, colIdx) => {
      if (val !== null && val !== undefined) {
        seriesData.push([colIdx, rowIdx, val])
      }
    })
  })
  const option = {
    tooltip: { position: 'top', formatter: (params: any) => {
      return `${years[params.value[1]]}年${months[params.value[0]]}<br/>收益: ${params.value[2]}%`
    }},
    grid: { left: '10%', right: '5%', bottom: '10%', top: '5%' },
    xAxis: { type: 'category', data: months, splitArea: { show: true } },
    yAxis: { type: 'category', data: years, splitArea: { show: true } },
    visualMap: {
      min: -5, max: 5,
      calculable: true,
      inRange: { color: ['#313695', '#4575b4', '#74add1', '#abd9e9', '#e0f3f8', '#ffffbf', '#fee090', '#fdae61', '#f46d43', '#d73027'] }
    },
    series: [{
      name: '月度收益',
      type: 'heatmap',
      data: seriesData,
      label: { show: true, formatter: (p: any) => p.value[2] + '%' },
      emphasis: { itemStyle: { shadowBlur: 10, shadowColor: 'rgba(0,0,0,0.5)' } }
    }]
  }
  chart.setOption(option)
}

const resize = () => { chart?.resize() }

watch(() => props.data, () => { nextTick(renderChart) }, { deep: true })

onMounted(() => {
  initChart()
  window.addEventListener('resize', resize)
})

onUnmounted(() => {
  window.removeEventListener('resize', resize)
  chart?.dispose()
})

defineExpose({ resize, getInstance: () => chart })
</script>