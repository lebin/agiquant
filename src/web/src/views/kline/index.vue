<!--
  文件名: index.vue
  相对路径: src/web/src/views/kline/index.vue
  功能: K线图表 — ECharts蜡烛图+多指标+AI解盘面板+绘图工具
  开源协议: AGPL-3.0
  版权与作者: Copyright (c) 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
  创建日期: 2026-06-27
  更新日期: 2026-06-28
-->
<template>
  <div class="kline-page">
    <!-- 品种信息栏 -->
    <el-card shadow="never" class="info-bar" v-if="info">
      <div class="info-main">
        <div class="info-left">
          <span class="info-symbol">{{ symbol }}</span>
          <span v-if="infoName" class="info-name">{{ infoName }}</span>
          <span class="info-price" :class="info.change >= 0 ? 'price-up' : 'price-down'">
            {{ info.price?.toFixed(2) || '--' }}
          </span>
          <span class="info-change" :class="info.change >= 0 ? 'price-up' : 'price-down'">
            {{ info.change >= 0 ? '+' : '' }}{{ info.change?.toFixed(2) || '--' }}
            ({{ info.change_pct >= 0 ? '+' : '' }}{{ info.change_pct?.toFixed(2) || '--' }}%)
          </span>
        </div>
        <div class="info-right">
          <span>开 {{ info.open?.toFixed(2) || '--' }}</span>
          <span>高 <span class="price-up">{{ info.high?.toFixed(2) || '--' }}</span></span>
          <span>低 <span class="price-down">{{ info.low?.toFixed(2) || '--' }}</span></span>
          <span>昨收 {{ info.prev_close?.toFixed(2) || '--' }}</span>
          <span>量 {{ fmtVol(info.volume) }}</span>
          <el-button link type="warning" size="small" @click="toggleStar">{{ isStarred ? '★ 已自选' : '☆ 加入自选' }}</el-button>
        </div>
      </div>
    </el-card>

    <div class="kline-content">
      <!-- K线图区域 -->
      <div class="chart-area" :class="{ 'with-panel': aiPanelVisible }">
        <!-- 工具栏 -->
        <div class="chart-toolbar">
          <el-segmented v-model="period" :options="periodOptions" size="small" @change="loadKline" />
          <el-divider direction="vertical" />
          <el-segmented v-model="mainIndicator" :options="mainIndicators" size="small" @change="onIndicatorChange" />
          <el-divider direction="vertical" />
          <span class="toolbar-label">副图:</span>
          <el-segmented v-model="subIndicator" :options="subIndicators" size="small" @change="onIndicatorChange" />
          <div style="flex:1"></div>
          <el-button-group size="small" class="draw-tools">
            <el-button :type="drawTool === 'cross' ? 'primary' : ''" @click="drawTool = drawTool === 'cross' ? '' : 'cross'" title="十字光标">✚</el-button>
            <el-button :type="drawTool === 'line' ? 'primary' : ''" @click="drawTool = 'line'" title="线段">╱</el-button>
            <el-button :type="drawTool === 'rect' ? 'primary' : ''" @click="drawTool = 'rect'" title="矩形">▭</el-button>
            <el-button :type="drawTool === 'fib' ? 'primary' : ''" @click="drawTool = 'fib'" title="斐波那契">F</el-button>
            <el-button :type="drawTool === 'gann' ? 'primary' : ''" @click="drawTool = 'gann'" title="江恩角度线">G</el-button>
          </el-button-group>
          <el-button size="small" @click="resetView">重置视图</el-button>
          <el-button
            size="small"
            :type="aiPanelVisible ? 'primary' : ''"
            @click="aiPanelVisible = !aiPanelVisible"
          >
            🤖 AI解盘
          </el-button>
        </div>

        <!-- K线图 -->
        <div ref="chartDom" class="chart-container" v-loading="loading" @contextmenu.prevent></div>
      </div>

      <!-- AI解盘面板 -->
      <div v-if="aiPanelVisible" class="ai-panel">
        <el-card shadow="never" class="ai-card">
          <template #header>
            <div class="ai-header">
              <span>🤖 AI解盘</span>
              <el-button link type="primary" size="small" @click="loadAIAnalysis" :loading="aiLoading" :disabled="aiCooldown > 0">
                {{ aiCooldown > 0 ? `${aiCooldown}s后刷新` : '刷新分析' }}
              </el-button>
            </div>
          </template>
          <div v-if="aiData" class="ai-body">
            <!-- 趋势判断 -->
            <div class="ai-section">
              <div class="ai-section-title">趋势判断</div>
              <el-tag :type="trendTagType" size="small">{{ trendText }}</el-tag>
              <span class="ai-desc">{{ aiData.trend?.description }}</span>
            </div>

            <!-- 形态识别 -->
            <div class="ai-section" v-if="aiData.patterns?.length">
              <div class="ai-section-title">形态识别</div>
              <div v-for="p in aiData.patterns" :key="p.name" class="ai-pattern">
                <span>{{ p.name }}</span>
                <el-progress :percentage="Math.round(p.confidence * 100)" :stroke-width="6" style="width:120px" />
              </div>
            </div>

            <!-- 支撑/压力位 -->
            <div class="ai-section" v-if="aiData.support_resistance">
              <div class="ai-section-title">支撑/压力位</div>
              <div class="ai-sr">
                <el-tag type="danger" size="small">压力</el-tag>
                <span v-for="r in aiData.support_resistance.resistance" :key="'r'+r" class="sr-value price-up">{{ r }}</span>
              </div>
              <div class="ai-sr">
                <el-tag type="success" size="small">支撑</el-tag>
                <span v-for="s in aiData.support_resistance.support" :key="'s'+s" class="sr-value price-down">{{ s }}</span>
              </div>
            </div>

            <!-- 技术指标 -->
            <div class="ai-section" v-if="aiData.indicators">
              <div class="ai-section-title">技术指标</div>
              <div class="ai-indicators-grid">
                <div class="ai-ind-item">
                  <span class="ind-label">MA5</span>
                  <span :class="aiData.indicators.ma5 > aiData.indicators.ma10 ? 'price-up' : 'price-down'">{{ aiData.indicators.ma5 }}</span>
                </div>
                <div class="ai-ind-item">
                  <span class="ind-label">MA10</span>
                  <span>{{ aiData.indicators.ma10 }}</span>
                </div>
                <div class="ai-ind-item">
                  <span class="ind-label">MA20</span>
                  <span>{{ aiData.indicators.ma20 }}</span>
                </div>
                <div class="ai-ind-item">
                  <span class="ind-label">MACD</span>
                  <span :class="aiData.indicators.macd_dif > 0 ? 'price-up' : 'price-down'">{{ aiData.indicators.macd_dif }}</span>
                </div>
                <div class="ai-ind-item">
                  <span class="ind-label">RSI14</span>
                  <span :class="aiData.indicators.rsi14 > 70 ? 'price-up' : aiData.indicators.rsi14 < 30 ? 'price-down' : ''">{{ aiData.indicators.rsi14 }}</span>
                </div>
                <div class="ai-ind-item">
                  <span class="ind-label">KDJ-K</span>
                  <span>{{ aiData.indicators.kdj_k }}</span>
                </div>
              </div>
            </div>

            <!-- AI综合解读 -->
            <div class="ai-section">
              <div class="ai-section-title">AI综合解读</div>
              <div class="ai-interpretation">{{ aiData.ai_interpretation }}</div>
            </div>

            <div class="ai-disclaimer">
              ⚠️ {{ aiData.disclaimer || '以上分析由AI生成，仅供参考，不构成投资建议。' }}
            </div>
          </div>
          <el-empty v-else description='点击"刷新分析"获取AI解盘' :image-size="60" />
        </el-card>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted, watch, nextTick } from 'vue'
import { useRoute } from 'vue-router'
import * as echarts from 'echarts'
import { getKlineData, getTickData, getKlineAIAnalysis } from '../../api'

const route = useRoute()
const symbol = ref(route.params.symbol || 'zs_000001')
const infoName = ref(route.query.name || '')
const period = ref('1d')
const mainIndicator = ref('MA')
const subIndicator = ref('VOL')
const loading = ref(false)
const info = ref(null)
const chartDom = ref(null)
let chart = null
const drawTool = ref('')

// AI解盘
const aiPanelVisible = ref(false)
const aiLoading = ref(false)
const aiData = ref(null)
const aiCooldown = ref(0)
let aiCooldownTimer = null

const isStarred = computed(() => {
  const stars = JSON.parse(localStorage.getItem('agiquant_stars') || '[]')
  return stars.includes(symbol.value)
})
const toggleStar = () => {
  const stars = JSON.parse(localStorage.getItem('agiquant_stars') || '[]')
  const idx = stars.indexOf(symbol.value)
  idx === -1 ? stars.push(symbol.value) : stars.splice(idx, 1)
  localStorage.setItem('agiquant_stars', JSON.stringify(stars))
}

const trendTagType = computed(() => {
  const d = aiData.value?.trend?.direction
  return d === 'up' ? 'danger' : d === 'down' ? 'success' : 'warning'
})
const trendText = computed(() => {
  const d = aiData.value?.trend?.direction
  return d === 'up' ? '上升趋势' : d === 'down' ? '下降趋势' : '横盘震荡'
})

const periodOptions = [
  { label: '1分', value: '1m' }, { label: '5分', value: '5m' }, { label: '15分', value: '15m' },
  { label: '30分', value: '30m' }, { label: '1时', value: '1h' }, { label: '4时', value: '4h' },
  { label: '日线', value: '1d' }, { label: '周线', value: '1w' }, { label: '月线', value: '1M' },
]
const mainIndicators = [
  { label: 'MA', value: 'MA' }, { label: 'EMA', value: 'EMA' }, { label: 'BOLL', value: 'BOLL' },
]
const subIndicators = [
  { label: 'VOL', value: 'VOL' }, { label: 'MACD', value: 'MACD' },
  { label: 'RSI', value: 'RSI' }, { label: 'KDJ', value: 'KDJ' },
  { label: 'WR', value: 'WR' }, { label: 'OBV', value: 'OBV' },
]

const fmtVol = (v) => { if (!v) return '--'; return v >= 10000 ? (v/10000).toFixed(1)+'万' : v?.toLocaleString?.() || v }

// 技术指标计算
const calcMA = (data, n) => data.map((_, i) => i < n-1 ? null : +(data.slice(i-n+1, i+1).reduce((a,b) => a+b,0)/n).toFixed(2))
const calcEMA = (data, n) => { const k = 2/(n+1); return data.reduce((a, v) => [...a, +(v*k + (a.length?a[a.length-1]:v)*(1-k)).toFixed(4)], []) }
const calcMACD = (c) => {
  const ef = calcEMA(c, 12), es = calcEMA(c, 26)
  const dif = ef.map((v,i) => +(v-es[i]).toFixed(4))
  const dea = calcEMA(dif, 9)
  return { dif, dea: dea.map(v => +v.toFixed(4)), macd: dif.map((v,i) => +((v-dea[i])*2).toFixed(4)) }
}
const calcRSI = (c, n=14) => c.map((_, i) => {
  if (i < n) return null
  let g=0, l=0
  for (let j=i-n+1; j<=i; j++) { const d=c[j]-c[j-1]; d>0?g+=d:l-=d }
  return l===0?100:+(100-100/(1+g/l)).toFixed(2)
})
const calcBOLL = (c, n=20, m=2) => {
  const mid = calcMA(c, n)
  return mid.map((v, i) => {
    if (v == null) return { mid: null, upper: null, lower: null }
    const slice = c.slice(i-n+1, i+1)
    const mean = slice.reduce((a,b) => a+b,0)/n
    const std = Math.sqrt(slice.reduce((a,b) => a+(b-mean)*(b-mean),0)/n)
    return { mid: +v.toFixed(2), upper: +(mean+m*std).toFixed(2), lower: +(mean-m*std).toFixed(2) }
  })
}
const calcKDJ = (c, h, l, n=9) => {
  const k=[], d=[], j=[]
  for (let i=0; i<c.length; i++) {
    if (i < n-1) { k.push(null); d.push(null); j.push(null); continue }
    const hn = Math.max(...h.slice(i-n+1, i+1)), ln = Math.min(...l.slice(i-n+1, i+1))
    const rsv = hn===ln ? 50 : (c[i]-ln)/(hn-ln)*100
    const pk = k.length>0&&k[k.length-1]!=null?k[k.length-1]:50
    const pd = d.length>0&&d[d.length-1]!=null?d[d.length-1]:50
    const nk = pk*2/3+rsv/3
    k.push(+nk.toFixed(2)); d.push(+(pd*2/3+nk/3).toFixed(2)); j.push(+(3*nk-2*(pd*2/3+nk/3)).toFixed(2))
  }
  return { k, d, j }
}
const calcWR = (c, h, l, n=14) => c.map((_, i) => {
  if (i < n-1) return null
  const hn = Math.max(...h.slice(i-n+1, i+1)), ln = Math.min(...l.slice(i-n+1, i+1))
  return hn===ln ? 50 : +((hn-c[i])/(hn-ln)*-100).toFixed(2)
})
const calcOBV = (c, v) => {
  const obv = [v[0]]
  for (let i=1; i<c.length; i++) {
    obv.push(obv[i-1] + (c[i]>c[i-1]?v[i]:c[i]<c[i-1]?-v[i]:0))
  }
  return obv
}

const onIndicatorChange = () => { loadKline() }
const resetView = () => {
  if (chart) chart.dispatchAction({ type: 'restore' })
  drawTool.value = ''
}

const loadKline = async () => {
  loading.value = true
  try {
    const [kRes, tRes] = await Promise.all([
      getKlineData({ symbol: symbol.value, period: period.value, limit: 400 }),
      getTickData(symbol.value).catch(() => null),
    ])
    if (tRes && !tRes.error) {
      info.value = tRes
      if (!infoName.value && tRes.name) infoName.value = tRes.name
    }
    const data = kRes?.data || []
    if (!data.length || !chartDom.value) { loading.value = false; return }
    if (!chart) chart = echarts.init(chartDom.value)

    const dates = data.map(d => d.timestamp?.substring(0, 16) || '')
    const ohlc = data.map(d => [d.open, d.close, d.low, d.high])
    const closes = data.map(d => d.close)
    const highs = data.map(d => d.high)
    const lows = data.map(d => d.low)
    const volumes = data.map(d => d.volume)
    const volColors = data.map(d => d.close >= d.open ? '#ef5350' : '#26a69a')

    // 主图指标
    const mainSeries = [{ name: 'K线', type: 'candlestick', data: ohlc, xAxisIndex: 0, yAxisIndex: 0, itemStyle: { color: '#ef5350', color0: '#26a69a', borderColor: '#ef5350', borderColor0: '#26a69a' } }]
    if (mainIndicator.value === 'MA') {
      const ma5 = calcMA(closes, 5), ma10 = calcMA(closes, 10), ma20 = calcMA(closes, 20), ma60 = calcMA(closes, 60)
      mainSeries.push({ name: 'MA5', type: 'line', data: ma5, symbol: 'none', xAxisIndex: 0, yAxisIndex: 0, lineStyle: { width: 1, color: '#f0c040' } })
      mainSeries.push({ name: 'MA10', type: 'line', data: ma10, symbol: 'none', xAxisIndex: 0, yAxisIndex: 0, lineStyle: { width: 1, color: '#5b9bd5' } })
      mainSeries.push({ name: 'MA20', type: 'line', data: ma20, symbol: 'none', xAxisIndex: 0, yAxisIndex: 0, lineStyle: { width: 1, color: '#c77dff' } })
      mainSeries.push({ name: 'MA60', type: 'line', data: ma60, symbol: 'none', xAxisIndex: 0, yAxisIndex: 0, lineStyle: { width: 1, color: '#ff9f43' } })
    } else if (mainIndicator.value === 'EMA') {
      [5, 10, 20, 60].forEach((n, idx) => {
        const color = ['#f0c040', '#5b9bd5', '#c77dff', '#ff9f43'][idx]
        mainSeries.push({ name: `EMA${n}`, type: 'line', data: calcEMA(closes, n), symbol: 'none', xAxisIndex: 0, yAxisIndex: 0, lineStyle: { width: 1, color } })
      })
    } else if (mainIndicator.value === 'BOLL') {
      const boll = calcBOLL(closes)
      mainSeries.push({ name: 'BOLL上轨', type: 'line', data: boll.map(b => b.upper), symbol: 'none', xAxisIndex: 0, yAxisIndex: 0, lineStyle: { width: 1, color: '#909399', type: 'dashed' } })
      mainSeries.push({ name: 'BOLL中轨', type: 'line', data: boll.map(b => b.mid), symbol: 'none', xAxisIndex: 0, yAxisIndex: 0, lineStyle: { width: 1, color: '#f0c040' } })
      mainSeries.push({ name: 'BOLL下轨', type: 'line', data: boll.map(b => b.lower), symbol: 'none', xAxisIndex: 0, yAxisIndex: 0, lineStyle: { width: 1, color: '#909399', type: 'dashed' } })
    }

    // 副图指标
    let subSeries = []
    let subYName = ''
    if (subIndicator.value === 'MACD') {
      const m = calcMACD(closes)
      subSeries = [
        { name: 'MACD', type: 'bar', xAxisIndex: 1, yAxisIndex: 1, data: m.macd.map(v => ({ value: v, itemStyle: { color: v >= 0 ? '#ef5350' : '#26a69a' } })) },
        { name: 'DIF', type: 'line', xAxisIndex: 1, yAxisIndex: 1, data: m.dif, symbol: 'none', lineStyle: { width: 1, color: '#f0c040' } },
        { name: 'DEA', type: 'line', xAxisIndex: 1, yAxisIndex: 1, data: m.dea, symbol: 'none', lineStyle: { width: 1, color: '#5b9bd5' } },
      ]
      subYName = 'MACD'
    } else if (subIndicator.value === 'RSI') {
      subSeries = [
        { name: 'RSI6', type: 'line', xAxisIndex: 1, yAxisIndex: 1, data: calcRSI(closes, 6), symbol: 'none', lineStyle: { width: 1, color: '#f0c040' } },
        { name: 'RSI12', type: 'line', xAxisIndex: 1, yAxisIndex: 1, data: calcRSI(closes, 12), symbol: 'none', lineStyle: { width: 1, color: '#5b9bd5' } },
        { name: 'RSI24', type: 'line', xAxisIndex: 1, yAxisIndex: 1, data: calcRSI(closes, 24), symbol: 'none', lineStyle: { width: 1, color: '#c77dff' } },
      ]
      subYName = 'RSI'
    } else if (subIndicator.value === 'KDJ') {
      const kdj = calcKDJ(closes, highs, lows)
      subSeries = [
        { name: 'K', type: 'line', xAxisIndex: 1, yAxisIndex: 1, data: kdj.k, symbol: 'none', lineStyle: { width: 1, color: '#f0c040' } },
        { name: 'D', type: 'line', xAxisIndex: 1, yAxisIndex: 1, data: kdj.d, symbol: 'none', lineStyle: { width: 1, color: '#5b9bd5' } },
        { name: 'J', type: 'line', xAxisIndex: 1, yAxisIndex: 1, data: kdj.j, symbol: 'none', lineStyle: { width: 1, color: '#c77dff' } },
      ]
      subYName = 'KDJ'
    } else if (subIndicator.value === 'WR') {
      subSeries = [{ name: 'WR', type: 'line', xAxisIndex: 1, yAxisIndex: 1, data: calcWR(closes, highs, lows), symbol: 'none', lineStyle: { width: 1, color: '#5b9bd5' }, areaStyle: { color: 'rgba(91,155,213,0.15)' } }]
      subYName = 'WR'
    } else if (subIndicator.value === 'OBV') {
      subSeries = [{ name: 'OBV', type: 'line', xAxisIndex: 1, yAxisIndex: 1, data: calcOBV(closes, volumes), symbol: 'none', lineStyle: { width: 1, color: '#5b9bd5' }, areaStyle: { color: 'rgba(91,155,213,0.15)' } }]
      subYName = 'OBV'
    } else {
      subSeries = [{ name: '成交量', type: 'bar', xAxisIndex: 1, yAxisIndex: 1, data: volumes.map((v, i) => ({ value: v, itemStyle: { color: volColors[i] } })) }]
      subYName = '成交量'
    }

    const legendData = mainSeries.filter(s => s.name !== 'K线').map(s => s.name)
    chart.setOption({
      tooltip: { trigger: 'axis', axisPointer: { type: drawTool.value === 'cross' ? 'cross' : 'shadow', crossStyle: { color: '#999' } }, backgroundColor: 'rgba(50,50,50,0.95)', textStyle: { color: '#fff', fontSize: 12 } },
      legend: { data: legendData, top: 0, icon: 'roundRect', itemWidth: 14, itemHeight: 3 },
      grid: [{ left: '5%', right: '3%', top: '6%', height: '56%' }, { left: '5%', right: '3%', top: '70%', height: '18%' }],
      xAxis: [
        { type: 'category', data: dates, boundaryGap: false, gridIndex: 0, axisLabel: { show: false }, axisTick: { show: false } },
        { type: 'category', data: dates, boundaryGap: false, gridIndex: 1, axisLabel: { fontSize: 10, color: '#999' }, axisTick: { show: false } },
      ],
      yAxis: [
        { type: 'value', gridIndex: 0, scale: true, splitLine: { lineStyle: { color: '#f0f0f0', type: 'dashed' } }, position: 'right' },
        { type: 'value', gridIndex: 1, scale: true, splitNumber: 3, splitLine: { lineStyle: { color: '#f0f0f0', type: 'dashed' } }, position: 'right', name: subYName, nameTextStyle: { fontSize: 10, color: '#999' } },
      ],
      dataZoom: [
        { type: 'inside', xAxisIndex: [0, 1], start: 50, end: 100, zoomOnMouseWheel: true, moveOnMouseMove: true },
        { type: 'slider', xAxisIndex: [0, 1], bottom: '2%', height: 16, start: 50, end: 100, fillerColor: 'rgba(64,158,255,0.15)', borderColor: '#e0e0e0' },
      ],
      series: [...mainSeries, ...subSeries],
    }, true)
    chart.resize()
  } catch (e) { console.error(e) }
  loading.value = false
}

// AI解盘
const loadAIAnalysis = async () => {
  if (aiCooldown.value > 0) return
  aiLoading.value = true
  try {
    const res = await getKlineAIAnalysis(symbol.value, period.value)
    aiData.value = res.data || res
    aiCooldown.value = 300
    aiCooldownTimer = setInterval(() => { aiCooldown.value--; if (aiCooldown.value <= 0) clearInterval(aiCooldownTimer) }, 1000)
  } catch (e) { console.error(e) }
  aiLoading.value = false
}

onMounted(() => {
  loadKline()
  window.addEventListener('resize', () => chart?.resize())
})
onUnmounted(() => { chart?.dispose(); if (aiCooldownTimer) clearInterval(aiCooldownTimer) })
watch(() => route.params.symbol, (v) => { if (v) { symbol.value = v; loadKline() } })
</script>

<style scoped>
.kline-page { padding: 4px; display: flex; flex-direction: column; gap: 12px; }
.info-bar { }
.info-main { display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 12px; font-size: 13px; }
.info-left { display: flex; align-items: center; gap: 12px; }
.info-symbol { font-size: 18px; font-weight: 700; color: #303133; }
.info-name { color: #909399; font-size: 14px; }
.info-price { font-size: 20px; font-weight: 700; }
.info-change { font-size: 15px; font-weight: 500; }
.info-right { display: flex; align-items: center; gap: 16px; color: #606266; }

.kline-content { display: flex; gap: 12px; }
.chart-area { flex: 1; min-width: 0; }
.chart-area.with-panel { max-width: calc(100% - 340px); }
.chart-toolbar { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; margin-bottom: 8px; }
.toolbar-label { font-size: 12px; color: #909399; }
.chart-container { height: 620px; }
.draw-tools { }

.ai-panel { width: 328px; flex-shrink: 0; }
.ai-card { height: 100%; }
.ai-header { display: flex; justify-content: space-between; align-items: center; font-weight: 600; }
.ai-body { display: flex; flex-direction: column; gap: 12px; }
.ai-section { }
.ai-section-title { font-size: 13px; font-weight: 600; color: #303133; margin-bottom: 6px; border-left: 3px solid #409EFF; padding-left: 8px; }
.ai-desc { font-size: 13px; color: #606266; margin-left: 8px; }
.ai-pattern { display: flex; align-items: center; gap: 8px; font-size: 13px; margin-bottom: 4px; }
.ai-sr { display: flex; align-items: center; gap: 8px; margin-bottom: 4px; font-size: 13px; }
.sr-value { font-weight: 500; }
.ai-indicators-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 6px; }
.ai-ind-item { display: flex; justify-content: space-between; font-size: 12px; padding: 4px 8px; background: #f5f7fa; border-radius: 4px; }
.ind-label { color: #909399; }
.ai-interpretation { font-size: 13px; color: #303133; line-height: 1.8; padding: 8px; background: #fafafa; border-radius: 6px; border: 1px solid #ebeef5; }
.ai-disclaimer { font-size: 12px; color: #e6a23c; text-align: center; border-top: 1px solid #ebeef5; padding-top: 8px; }

.price-up { color: #f56c6c; }
.price-down { color: #67c23a; }
</style>
