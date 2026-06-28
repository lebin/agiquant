<!--
  文件名: index.vue
  相对路径: src/web/src/views/kline/index.vue
  功能: K线图表，ECharts蜡烛图+MA均线+MACD/RSI指标
  开源协议: AGPL-3.0
  版权与作者: Copyright (c) 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
  创建日期: 2026-06-27
-->
<template>
  <div>
    <el-card>
      <template #header>
        <div style="display: flex; align-items: center; gap: 12px; flex-wrap: wrap">
          <el-input v-model="symbol" placeholder="品种代码" style="width: 200px" @keyup.enter="loadKline" />
          <el-segmented v-model="period" :options="periods" @change="loadKline" />
          <el-segmented v-model="indicator" :options="indicators" @change="loadKline" />
          <el-button @click="loadKline">刷新</el-button>
        </div>
      </template>

      <div v-if="info" style="display: flex; gap: 24px; margin-bottom: 12px; font-size: 13px; color: #606266; flex-wrap: wrap">
        <span><b style="font-size: 16px">{{ symbol }}</b></span>
        <span>最新价 <b :class="info.change >= 0 ? 'price-up' : 'price-down'">{{ info.price?.toFixed(2) }}</b></span>
        <span>涨跌幅 <b :class="info.change >= 0 ? 'price-up' : 'price-down'">{{ info.change_pct >= 0 ? '+' : '' }}{{ info.change_pct?.toFixed(2) }}%</b></span>
        <span>开 {{ info.open?.toFixed(2) }}</span>
        <span>高 <span class="price-up">{{ info.high?.toFixed(2) }}</span></span>
        <span>低 <span class="price-down">{{ info.low?.toFixed(2) }}</span></span>
        <span>昨收 {{ info.prev_close?.toFixed(2) }}</span>
      </div>

      <div ref="chartDom" style="height: 600px" v-loading="loading"></div>
    </el-card>
  </div>
</template>

<script setup>
import { ref, onMounted, watch } from 'vue'
import { useRoute } from 'vue-router'
import * as echarts from 'echarts'
import { getKlineData, getTickData } from '../../api'

const route = useRoute()
const symbol = ref(route.params.symbol || 'zs_000001')
const period = ref('1d')
const indicator = ref('VOL')
const loading = ref(false)
const info = ref(null)
const chartDom = ref()
let chart = null

const periods = [
  { label: '1分', value: '1m' }, { label: '5分', value: '5m' },
  { label: '15分', value: '15m' }, { label: '30分', value: '30m' },
  { label: '1时', value: '1h' }, { label: '4时', value: '4h' },
  { label: '日线', value: '1d' }, { label: '周线', value: '1w' }, { label: '月线', value: '1M' },
]
const indicators = [{ label: 'VOL', value: 'VOL' }, { label: 'MACD', value: 'MACD' }, { label: 'RSI', value: 'RSI' }]

const calcMA = (data, n) => data.map((_, i) => i < n - 1 ? null : +(data.slice(i - n + 1, i + 1).reduce((a, b) => a + b, 0) / n).toFixed(2))
const calcEMA = (data, n) => { const k = 2 / (n + 1); return data.reduce((a, v) => [...a, +(v * k + (a.length ? a[a.length - 1] : v) * (1 - k)).toFixed(4)], []) }
const calcMACD = (c) => { const ef = calcEMA(c, 12), es = calcEMA(c, 26), dif = ef.map((v, i) => +(v - es[i]).toFixed(4)); const dea = calcEMA(dif, 9); return { dif, dea: dea.map(v => +v.toFixed(4)), macd: dif.map((v, i) => +((v - dea[i]) * 2).toFixed(4)) } }
const calcRSI = (c, n = 14) => c.map((_, i) => { if (i < n) return null; let g = 0, l = 0; for (let j = i - n + 1; j <= i; j++) { const d = c[j] - c[j - 1]; d > 0 ? g += d : l -= d; } return l === 0 ? 100 : +(100 - 100 / (1 + g / l)).toFixed(2) })

const loadKline = async () => {
  loading.value = true
  try {
    const [kRes, tRes] = await Promise.all([
      getKlineData({ symbol: symbol.value, period: period.value, limit: 300 }),
      getTickData(symbol.value).catch(() => null)
    ])
    if (tRes?.data && !tRes.data.error) info.value = tRes.data

    const data = kRes?.data?.data || []
    if (!data.length || !chartDom.value) { loading.value = false; return }
    if (!chart) chart = echarts.init(chartDom.value)

    const dates = data.map(d => d.timestamp?.substring(0, 16) || '')
    const ohlc = data.map(d => [d.open, d.close, d.low, d.high])
    const closes = data.map(d => d.close)
    const volumes = data.map(d => d.volume)
    const volColors = data.map(d => d.close >= d.open ? '#ef5350' : '#26a69a')
    const ma5 = calcMA(closes, 5), ma10 = calcMA(closes, 10), ma20 = calcMA(closes, 20)

    let subSeries = []
    if (indicator.value === 'MACD') {
      const m = calcMACD(closes)
      subSeries = [
        { name: 'MACD', type: 'bar', data: m.macd.map(v => ({ value: v, itemStyle: { color: v >= 0 ? '#ef5350' : '#26a69a' } })) },
        { name: 'DIF', type: 'line', data: m.dif, symbol: 'none', lineStyle: { width: 1, color: '#f0c040' } },
        { name: 'DEA', type: 'line', data: m.dea, symbol: 'none', lineStyle: { width: 1, color: '#5b9bd5' } },
      ]
    } else if (indicator.value === 'RSI') {
      subSeries = [
        { name: 'RSI6', type: 'line', data: calcRSI(closes, 6), symbol: 'none', lineStyle: { width: 1, color: '#f0c040' } },
        { name: 'RSI12', type: 'line', data: calcRSI(closes, 12), symbol: 'none', lineStyle: { width: 1, color: '#5b9bd5' } },
      ]
    } else {
      subSeries = [{ name: '成交量', type: 'bar', data: volumes.map((v, i) => ({ value: v, itemStyle: { color: volColors[i] } })) }]
    }

    chart.setOption({
      tooltip: { trigger: 'axis', axisPointer: { type: 'cross' }, backgroundColor: 'rgba(50,50,50,0.95)', textStyle: { color: '#fff', fontSize: 12 } },
      legend: { data: ['MA5', 'MA10', 'MA20'], top: 0, icon: 'roundRect', itemWidth: 14, itemHeight: 3 },
      grid: [{ left: '6%', right: '3%', top: '6%', height: '58%' }, { left: '6%', right: '3%', top: '72%', height: '18%' }],
      xAxis: [
        { type: 'category', data: dates, boundaryGap: false, gridIndex: 0, axisLabel: { show: false } },
        { type: 'category', data: dates, boundaryGap: false, gridIndex: 1, axisLabel: { fontSize: 10, color: '#999' } },
      ],
      yAxis: [
        { type: 'value', gridIndex: 0, scale: true, splitLine: { lineStyle: { color: '#f5f5f5' } } },
        { type: 'value', gridIndex: 1, scale: true, splitNumber: 2, splitLine: { lineStyle: { color: '#f5f5f5' } } },
      ],
      dataZoom: [
        { type: 'inside', xAxisIndex: [0, 1], start: 50, end: 100 },
        { type: 'slider', xAxisIndex: [0, 1], bottom: '2%', height: 16, start: 50, end: 100, fillerColor: 'rgba(64,158,255,0.15)' },
      ],
      series: [
        { name: 'K线', type: 'candlestick', data: ohlc, itemStyle: { color: '#ef5350', color0: '#26a69a', borderColor: '#ef5350', borderColor0: '#26a69a' } },
        { name: 'MA5', type: 'line', data: ma5, symbol: 'none', lineStyle: { width: 1, color: '#f0c040' } },
        { name: 'MA10', type: 'line', data: ma10, symbol: 'none', lineStyle: { width: 1, color: '#5b9bd5' } },
        { name: 'MA20', type: 'line', data: ma20, symbol: 'none', lineStyle: { width: 1, color: '#c77dff' } },
        ...subSeries,
      ],
    }, true)
    chart.resize()
  } catch (e) { console.error(e) }
  loading.value = false
}

onMounted(() => { loadKline(); window.addEventListener('resize', () => chart?.resize()) })
watch(() => route.params.symbol, (v) => { if (v) { symbol.value = v; loadKline() } })
</script>
