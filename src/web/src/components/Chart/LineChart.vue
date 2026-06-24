<!-- File: src/web/src/components/Chart/LineChart.vue -->
<!--
  通用折线图组件
  功能：基于 ECharts 封装，支持多系列、面积图、数据缩放
-->
<template>
  <div ref="chartRef" :style="{ height: height, width: '100%' }"></div>
</template>

<script setup lang="ts">
import { ref, onMounted, onUnmounted, watch, nextTick } from 'vue'
import * as echarts from 'echarts'

const props = withDefaults(defineProps<{
  data?: any[]
  xField?: string
  yField?: string
  seriesName?: string
  area?: boolean
  smooth?: boolean
  color?: string
  height?: string
  showLegend?: boolean
  showTooltip?: boolean
}>(), {
  data: () => [],
  xField: 'date',
  yField: 'value',
  seriesName: '数据',
  area: false,
  smooth: true,
  color: '#409EFF',
  height: '350px',
  showLegend: true,
  showTooltip: true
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
  const option = {
    tooltip: props.showTooltip ? { trigger: 'axis' } : undefined,
    legend: props.showLegend ? { data: [props.seriesName] } : undefined,
    grid: { left: '3%', right: '4%', bottom: '3%', top: '10%', containLabel: true },
    xAxis: { type: 'category', data: props.data.map(item => item[props.xField]) },
    yAxis: { type: 'value' },
    series: [{
      name: props.seriesName,
      type: 'line',
      smooth: props.smooth,
      data: props.data.map(item => item[props.yField]),
      itemStyle: { color: props.color },
      areaStyle: props.area ? { color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
        { offset: 0, color: props.color + '33' },
        { offset: 1, color: props.color + '05' }
      ])} : undefined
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