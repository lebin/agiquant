<!-- File: src/web/src/components/Chart/PieChart.vue -->
<!--
  通用饼图组件
  功能：基于 ECharts 封装，支持饼图和环形图
-->
<template>
  <div ref="chartRef" :style="{ height: height, width: '100%' }"></div>
</template>

<script setup lang="ts">
import { ref, onMounted, onUnmounted, watch, nextTick } from 'vue'
import * as echarts from 'echarts'

const props = withDefaults(defineProps<{
  data?: Array<{ name: string; value: number }>
  radius?: [string, string]
  showLabel?: boolean
  colorPalette?: string[]
  height?: string
}>(), {
  data: () => [],
  radius: () => ['40%', '70%'],
  showLabel: true,
  colorPalette: () => ['#409EFF', '#67C23A', '#E6A23C', '#F56C6C', '#909399', '#A8D8EA'],
  height: '350px'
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
    tooltip: { trigger: 'item', formatter: '{a} <br/>{b}: {c} ({d}%)' },
    legend: { orient: 'vertical', left: 'left' },
    color: props.colorPalette,
    series: [{
      name: '数据',
      type: 'pie',
      radius: props.radius,
      label: { show: props.showLabel, formatter: '{b}: {d}%' },
      emphasis: { itemStyle: { shadowBlur: 10, shadowOffsetX: 0, shadowColor: 'rgba(0,0,0,0.5)' } },
      data: props.data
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