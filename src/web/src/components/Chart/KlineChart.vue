<!-- File: src/web/src/components/Chart/KlineChart.vue -->
<!--
  K线图组件
  功能：基于 klinecharts 封装，支持技术指标
-->
<template>
  <div ref="chartRef" :style="{ height: height, width: '100%' }"></div>
</template>

<script setup lang="ts">
import { ref, onMounted, onUnmounted, watch, nextTick } from 'vue'
import * as klinecharts from 'klinecharts'

interface KLineData {
  timestamp: number
  open: number
  high: number
  low: number
  close: number
  volume: number
  turnover?: number
}

const props = withDefaults(defineProps<{
  data?: KLineData[]
  symbol?: string
  indicators?: string[]
  height?: string
  showTooltip?: boolean
  colors?: { up: string; down: string }
}>(), {
  data: () => [],
  symbol: '',
  indicators: () => ['MA', 'VOL'],
  height: '450px',
  showTooltip: true,
  colors: () => ({ up: '#ef5350', down: '#26a69a' })
})

const chartRef = ref<HTMLDivElement>()
let chart: any = null

const initChart = () => {
  if (!chartRef.value) return
  chart = klinecharts.init(chartRef.value, {
    styles: {
      grid: {
        horizontal: { show: true, color: '#EDEDED' },
        vertical: { show: true, color: '#EDEDED' }
      }
    }
  })
  renderChart()
}

const renderChart = () => {
  if (!chart || !props.data.length) return
  chart.applyNewData(props.data)
  // 添加技术指标
  props.indicators.forEach(ind => {
    chart.createIndicator(ind, false)
  })
}

const resize = () => { chart?.resize() }

watch(() => props.data, () => { nextTick(renderChart) }, { deep: true })
watch(() => props.indicators, () => { renderChart() })

onMounted(() => {
  initChart()
  window.addEventListener('resize', resize)
})

onUnmounted(() => {
  window.removeEventListener('resize', resize)
  chart?.dispose()
})

defineExpose({ resize, getInstance: () => chart, addIndicator: (ind: string) => chart?.createIndicator(ind, false) })
</script>