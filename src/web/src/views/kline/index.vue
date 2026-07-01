<!--
  文件名: index.vue
  相对路径: src/web/src/views/kline/index.vue
  功能: K线图表 — ECharts蜡烛图+多指标+AI解盘+绘图工具+搜索+LazyLoad
  开源协议: AGPL-3.0
  版权与作者: Copyright (c) 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
  创建日期: 2026-06-27
  更新日期: 2026-07-01
-->
<template>
  <div class="kline-page">
    <!-- 品种信息栏 + 搜索 + AI按钮 -->
    <el-card shadow="never" class="info-bar">
      <div class="info-main">
        <div class="info-left">
          <!-- 品种名称（名称在代码前面） -->
          <span v-if="infoName" class="info-name">{{ infoName }}</span>
          <span class="info-symbol">{{ displaySymbol }}</span>
          <el-tag v-if="infoMarket" size="small" :type="tagType(infoMarket)">{{ marketLabel(infoMarket) }}</el-tag>
          <!-- 行情数据 -->
          <span class="info-price" :class="info.change >= 0 ? 'price-up' : 'price-down'">
            {{ info.price?.toFixed(2) || '--' }}
          </span>
          <span class="info-change" :class="info.change >= 0 ? 'price-up' : 'price-down'">
            {{ info.change >= 0 ? '+' : '' }}{{ info.change?.toFixed(2) || '--' }}
            ({{ info.change_pct >= 0 ? '+' : '' }}{{ info.change_pct?.toFixed(2) || '--' }}%)
          </span>
          <span class="info-ohlc">开 {{ info.open?.toFixed(2) || '--' }}</span>
          <span class="info-ohlc">高 <span class="price-up">{{ info.high?.toFixed(2) || '--' }}</span></span>
          <span class="info-ohlc">低 <span class="price-down">{{ info.low?.toFixed(2) || '--' }}</span></span>
          <span class="info-ohlc">昨收 {{ info.prev_close?.toFixed(2) || '--' }}</span>
          <span class="info-ohlc">量 {{ fmtVol(info.volume) }}</span>
          <el-button link type="warning" size="small" @click="toggleStar">{{ isStarred ? '★ 已自选' : '☆ 加入自选' }}</el-button>
          <!-- AI解盘按钮 -->
          <el-button
            size="small"
            :type="aiPanelVisible ? 'primary' : ''"
            class="ai-btn"
            @click="aiPanelVisible = !aiPanelVisible"
          >
            🤖 AI解盘
          </el-button>
        </div>
        <div class="info-right">
          <!-- 搜索框 + 查询按钮 -->
          <el-autocomplete
            v-model="searchText"
            :fetch-suggestions="onSearchSuggest"
            :trigger-on-focus="false"
            placeholder="输入代码或名称搜索..."
            :debounce="300"
            size="default"
            class="search-input"
            @select="onSearchSelect"
            @keyup.enter="doSearch"
            clearable
            @clear="searchText = ''"
          >
            <template #default="{ item }">
              <div class="search-item">
                <span class="search-code">{{ item.displayCode || item.value }}</span>
                <el-tag size="small" :type="tagType(item.market)">{{ marketLabel(item.market) }}</el-tag>
                <span class="search-name">{{ item.name || '' }}</span>
              </div>
            </template>
          </el-autocomplete>
          <el-button size="default" type="primary" class="search-btn" @click="doSearch">查询</el-button>
        </div>
      </div>
    </el-card>

    <!-- K线图区域 -->
    <div class="chart-area-wrap">
      <div class="chart-section">
        <!-- 工具栏 -->
        <div class="chart-toolbar">
          <el-segmented v-model="period" :options="periodOptions" size="small" @change="() => loadKline()" />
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
        </div>

        <!-- K线图容器 (带指标叠加层) -->
        <div ref="chartWrap" class="chart-wrapper" v-loading="loading" @contextmenu.prevent>
          <div ref="chartDom" class="chart-container"></div>
          <!-- 主图指标数值叠加层 -->
          <div v-if="crossInfo.visible" class="cross-overlay cross-overlay-main">
            <span v-for="(v, k) in crossInfo.mainValues" :key="k" class="cross-label">{{ k }} {{ v }}</span>
          </div>
          <!-- 副图指标数值叠加层 -->
          <div v-if="crossInfo.subVisible" class="cross-overlay cross-overlay-sub">
            <span v-for="(v, k) in crossInfo.subValues" :key="k" class="cross-label">{{ k }} {{ v }}</span>
          </div>
        </div>

        <!-- 数据不足提示 -->
        <div v-if="allDataLoaded" class="no-more-tip">已加载全部数据</div>
      </div>

      <!-- AI解盘面板 (K线图下方) -->
      <div v-if="aiPanelVisible" class="ai-panel-bottom">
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
            <div class="ai-section">
              <div class="ai-section-title">趋势判断</div>
              <el-tag :type="trendTagType" size="small">{{ trendText }}</el-tag>
              <span class="ai-desc">{{ aiData.trend?.description }}</span>
            </div>
            <div class="ai-section" v-if="aiData.patterns?.length">
              <div class="ai-section-title">形态识别</div>
              <div v-for="p in aiData.patterns" :key="p.name" class="ai-pattern">
                <span>{{ p.name }}</span>
                <el-progress :percentage="Math.round(p.confidence * 100)" :stroke-width="6" style="width:120px" />
              </div>
            </div>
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
import { useRoute, useRouter } from 'vue-router'
import * as echarts from 'echarts'
import { getKlineData, getTickData, getKlineAIAnalysis, searchSymbols } from '../../api'

const route = useRoute()
const router = useRouter()
const symbol = ref(route.params.symbol || 'zs_000001')
const infoName = ref(route.query.name || '')
const infoMarket = ref('')
const period = ref('1d')
const mainIndicator = ref('MA')
const subIndicator = ref('VOL')
const loading = ref(false)
const info = ref({ price: 0, change: 0, change_pct: 0, open: 0, high: 0, low: 0, prev_close: 0, volume: 0 })
const chartDom = ref(null)
const chartWrap = ref(null)
let chart = null
const drawTool = ref('')
const allDataLoaded = ref(false)

// 搜索
const searchText = ref('')

// AI解盘
const aiPanelVisible = ref(false)
const aiLoading = ref(false)
const aiData = ref(null)
const aiCooldown = ref(0)
let aiCooldownTimer = null

// 十字光标叠加层信息
const crossInfo = ref({
  visible: false, subVisible: false,
  mainValues: {},
  subValues: {}
})

// 已加载的全部K线数据（用于懒加载合并）
let allKlineData = []
let isLoadingMore = false
let oldDataLen = 0
const INITIAL_LOAD = 200      // 首次加载条数
const INCREMENTAL_LOAD = 100 // 滑动加载增量
const INITIAL_VISIBLE = 200  // 首次默认显示条数

// 期货显示符号：移除交易所后缀（如 jm2609.DCE → jm2609）
const FUTURES_EXCHANGE_SUFFIXES = ['DCE', 'SHFE', 'CFFEX', 'INE', 'CZCE', 'GFEX']
const displaySymbol = computed(() => {
  const s = symbol.value
  const dotIdx = s.lastIndexOf('.')
  if (dotIdx > 0) {
    const suffix = s.substring(dotIdx + 1).toUpperCase()
    if (FUTURES_EXCHANGE_SUFFIXES.includes(suffix)) {
      return s.substring(0, dotIdx)
    }
  }
  return s
})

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
  { label: '5分', value: '5m' }, { label: '15分', value: '15m' },
  { label: '30分', value: '30m' }, { label: '1时', value: '1h' },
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
const fmtNum = (v) => { if (v == null || v === '--') return '--'; if (v >= 10000) return (v/10000).toFixed(1)+'万'; return v?.toLocaleString?.() || String(v) }
const marketLabel = (m) => { const map = { stock: '股票', fund: '基金', futures: '期货', index: '指数' }; return map[m] || m || '' }
const tagType = (m) => { const map = { stock: 'danger', fund: 'warning', futures: 'success', index: 'info' }; return map[m] || 'info' }

// 搜索联想
const onSearchSuggest = async (query, cb) => {
  if (!query || query.length < 1) { cb([]); return }
  try {
    const res = await searchSymbols({ q: query, limit: 15 })
    const items = (res?.items || []).map(item => {
      const isFutures = item.market === 'futures'
      return {
        value: item.full_symbol || item.code || '',
        displayCode: isFutures ? (item.contract_code || item.code || '') : (item.code || ''),
        name: item.name || '',
        market: item.market || '',
      }
    })
    cb(items)
  } catch { cb([]) }
}

// 搜索选中（仅记录，等点击"查询"按钮才触发查询）
const onSearchSelect = (item) => {
  if (item.value) {
    symbol.value = item.value
    infoName.value = item.name || ''
    infoMarket.value = item.market || ''
    searchText.value = item.value
  }
}

// 点击查询按钮或回车触发查询
const doSearch = () => {
  const text = searchText.value.trim()
  // 优先使用搜索框文本：用户可能直接输入代码/名称，未通过联想选中
  if (text) {
    symbol.value = text
    infoName.value = ''
    infoMarket.value = ''
  }
  if (!symbol.value) return
  searchText.value = ''
  allKlineData = []
  oldDataLen = 0
  allDataLoaded.value = false
  router.replace({ name: 'Kline', params: { symbol: symbol.value }, query: { name: infoName.value || '' } })
  nextTick(() => loadKline())
}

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

const onIndicatorChange = () => { renderChart() }
const resetView = () => {
  if (chart) chart.dispatchAction({ type: 'restore' })
  drawTool.value = ''
}

// 请求序号（防止切换周期/品种时旧请求响应覆盖新数据）
let klineRequestSeq = 0
const loadKline = async (loadMore = false) => {
  if (loadMore && isLoadingMore) return
  if (loadMore && allDataLoaded.value) return

  // 非懒加载场景：递增请求序号，清空旧数据
  const mySeq = loadMore ? klineRequestSeq : ++klineRequestSeq
  if (!loadMore) {
    allKlineData = []
    oldDataLen = 0
    allDataLoaded.value = false
  }

  loading.value = !loadMore
  if (loadMore) isLoadingMore = true

  try {
    const reqLimit = loadMore ? INCREMENTAL_LOAD : INITIAL_LOAD
    const params = { symbol: symbol.value, period: period.value, limit: reqLimit }
    if (loadMore && allKlineData.length > 0) {
      params.end_date = allKlineData[0].timestamp?.substring(0, 10) || ''
    }

    const [kRes, tRes] = await Promise.all([
      getKlineData(params),
      loadMore ? Promise.resolve(null) : getTickData(symbol.value).catch(() => null),
    ])

    // 响应回来时检查序号：如果已有更新的请求，丢弃本次结果
    if (!loadMore && mySeq !== klineRequestSeq) {
      loading.value = false
      return
    }

    if (!loadMore && tRes && !tRes.error) {
      info.value = tRes
      if (tRes.name) {
        infoName.value = tRes.name
        if (!route.query.name) {
          router.replace({ name: 'Kline', params: { symbol: symbol.value }, query: { name: tRes.name } }).catch(() => {})
        }
      }
      infoMarket.value = tRes.market || ''
    }

    const data = kRes?.data || []
    if (!data.length) {
      if (loadMore) allDataLoaded.value = true
      loading.value = false
      isLoadingMore = false
      return
    }

    if (loadMore) {
      const existingTs = new Set(allKlineData.map(d => d.timestamp))
      const newData = data.filter(d => !existingTs.has(d.timestamp))
      if (newData.length === 0) {
        allDataLoaded.value = true
        isLoadingMore = false
        loading.value = false
        return
      }
      oldDataLen = allKlineData.length
      allKlineData = [...newData, ...allKlineData]
    } else {
      allKlineData = data
    }

    // 如果数据少于请求的limit，标记为全部加载
    if (data.length < reqLimit) allDataLoaded.value = true

    renderChart(loadMore)
  } catch (e) { console.error(e); if (loadMore) allDataLoaded.value = true }
  loading.value = false
  isLoadingMore = false
}

// 渲染图表
const renderChart = (isLoadMore = false) => {
  if (!chartDom.value) return
  if (!allKlineData.length) return

  if (!chart) {
    chart = echarts.init(chartDom.value)
    chart.on('showTip', updateCrossOverlay)
    chart.on('updateAxisPointer', updateCrossOverlay)
    chart.on('hideTip', () => { crossInfo.value = { ...crossInfo.value, visible: false, subVisible: false } })
    chart.on('dataZoom', onDataZoom)
  }

  const data = allKlineData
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
    const maColors = { 5: '#f0c040', 10: '#5b9bd5', 20: '#c77dff', 30: '#2ecc71', 40: '#e74c3c', 60: '#ff9f43' }
    for (const [n, color] of Object.entries(maColors)) {
      const ma = calcMA(closes, +n)
      mainSeries.push({ name: `MA${n}`, type: 'line', data: ma, symbol: 'none', xAxisIndex: 0, yAxisIndex: 0, lineStyle: { width: 1, color } })
    }
  } else if (mainIndicator.value === 'EMA') {
    const emaColors = { 5: '#f0c040', 10: '#5b9bd5', 20: '#c77dff', 30: '#2ecc71', 40: '#e74c3c', 60: '#ff9f43' }
    for (const [n, color] of Object.entries(emaColors)) {
      mainSeries.push({ name: `EMA${n}`, type: 'line', data: calcEMA(closes, +n), symbol: 'none', xAxisIndex: 0, yAxisIndex: 0, lineStyle: { width: 1, color } })
    }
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
  const subLegendData = subSeries.map(s => s.name)

  // 首次加载：默认显示最后 INITIAL_VISIBLE 条
  const totalCount = data.length
  const dzStart = Math.max(0, totalCount > INITIAL_VISIBLE ? ((totalCount - INITIAL_VISIBLE) / totalCount * 100) : 0)

  // 加载更多时，保持用户当前视图位置
  let useStart = dzStart, useEnd = 100
  if (isLoadMore && oldDataLen > 0) {
    const existingZoom = chart?.getOption()?.dataZoom?.[0]
    if (existingZoom) {
      const prepended = data.length - oldDataLen
      // 调整百分比：因为前面插入了新数据，需向后偏移
      useStart = Math.min(100, (existingZoom.start * oldDataLen + prepended) / data.length * 100)
      useEnd = Math.min(100, (existingZoom.end * oldDataLen + prepended) / data.length * 100)
    }
  }
  oldDataLen = data.length
  const buildTooltip = (params) => {
    if (!params || !params.length) return ''
    const idx = params[0]?.dataIndex
    if (idx == null || idx >= data.length) return ''
    const d = data[idx]
    let html = `<div style="font-size:12px;font-weight:700;margin-bottom:4px;color:#f0c040">${d.timestamp?.substring(0, 16) || ''}</div>`
    html += `<div><span style="display:inline-block;width:10px;height:10px;background:#ef5350;border-radius:2px;margin-right:4px"></span>开盘 ${d.open?.toFixed(2)}</div>`
    html += `<div><span style="display:inline-block;width:10px;height:10px;background:#26a69a;border-radius:2px;margin-right:4px"></span>收盘 ${d.close?.toFixed(2)}</div>`
    html += `<div>最高 ${d.high?.toFixed(2)}</div>`
    html += `<div>最低 ${d.low?.toFixed(2)}</div>`
    const prevClose = idx > 0 ? data[idx-1].close : d.open
    const chg = d.close - (idx > 0 ? data[idx-1].close : d.open)
    const chgPct = prevClose ? (chg / prevClose * 100).toFixed(2) : '--'
    html += `<div style="color:${chg >= 0 ? '#f56c6c' : '#67c23a'}">涨跌幅 ${chg >= 0 ? '+' : ''}${chgPct}%</div>`
    html += `<div>成交量 ${fmtNum(d.volume)}</div>`
    if (d.turnover_rate != null && d.turnover_rate > 0) {
      html += `<div>换手率 ${(d.turnover_rate * 100).toFixed(2)}%</div>`
    }
    if (d.open_interest != null && d.open_interest > 0) {
      html += `<div>持仓量 ${fmtNum(d.open_interest)}</div>`
    }
    if (d.oi_change != null && d.oi_change !== 0) {
      html += `<div>仓差 ${fmtNum(d.oi_change)}</div>`
    }
    // 指标系列
    const indicatorParams = params.filter(p => p.seriesName !== 'K线' && !['成交量', 'MACD', 'DIF', 'DEA', 'K', 'D', 'J', 'WR', 'OBV', 'RSI6', 'RSI12', 'RSI24', 'BOLL上轨', 'BOLL中轨', 'BOLL下轨', 'MA5', 'MA10', 'MA20', 'MA60', 'EMA5', 'EMA10', 'EMA20', 'EMA60'].includes(p.seriesName))
    indicatorParams.forEach(p => {
      if (p.value != null) html += `<div>${p.marker} ${p.seriesName}: ${typeof p.value === 'object' ? (p.value[1] || p.value[0] || '--') : p.value}</div>`
    })
    return html
  }

  // 使用已有的 dataZoom 范围（懒加载时保持用户视角）
  chart.setOption({
    tooltip: {
      trigger: 'axis',
      formatter: buildTooltip,
      axisPointer: {
        type: 'cross',
        lineStyle: { color: '#ffd700', width: 2, type: 'solid' },
        crossStyle: { color: '#ffd700', width: 2, type: 'solid' },
        label: { show: false }
      },
      backgroundColor: 'rgba(50,50,50,0.95)',
      borderColor: '#ffd700',
      borderWidth: 1,
      textStyle: { color: '#fff', fontSize: 12 },
      extraCssText: 'max-width:260px;'
    },
    // 主副图光标联动
    axisPointer: {
      link: [{ xAxisIndex: [0, 1] }],
      lineStyle: { color: '#ffd700', width: 2, type: 'solid' },
      crossStyle: { color: '#ffd700', width: 2, type: 'solid' }
    },
    legend: {
      data: [...legendData, ...subLegendData],
      top: 0,
      icon: 'roundRect',
      itemWidth: 14,
      itemHeight: 3,
      textStyle: { color: '#999', fontSize: 10 }
    },
    grid: [
      { left: '5%', right: '3%', top: '6%', height: '56%' },
      { left: '5%', right: '3%', top: '70%', height: '18%' }
    ],
    xAxis: [
      { type: 'category', data: dates, boundaryGap: false, gridIndex: 0, axisLabel: { show: false }, axisTick: { show: false } },
      { type: 'category', data: dates, boundaryGap: false, gridIndex: 1, axisLabel: { fontSize: 10, color: '#999' }, axisTick: { show: false } },
    ],
    yAxis: [
      { type: 'value', gridIndex: 0, scale: true, splitLine: { lineStyle: { color: '#f0f0f0', type: 'dashed' } }, position: 'right' },
      { type: 'value', gridIndex: 1, scale: true, splitNumber: 3, splitLine: { lineStyle: { color: '#f0f0f0', type: 'dashed' } }, position: 'right', name: subYName, nameTextStyle: { fontSize: 10, color: '#999' } },
    ],
    dataZoom: [
      { type: 'inside', xAxisIndex: [0, 1], start: useStart, end: useEnd, zoomOnMouseWheel: true, moveOnMouseMove: true },
      { type: 'slider', xAxisIndex: [0, 1], bottom: '2%', height: 16, start: useStart, end: useEnd, fillerColor: 'rgba(64,158,255,0.15)', borderColor: '#e0e0e0' },
    ],
    series: [...mainSeries, ...subSeries],
  }, true)
  chart.resize()
}

// 十字光标叠层更新
const updateCrossOverlay = (event) => {
  const payload = event || {}
  const dataIndex = payload.dataIndex
  if (dataIndex == null || dataIndex >= allKlineData.length) {
    crossInfo.value = { ...crossInfo.value, visible: false, subVisible: false }
    return
  }
  const d = allKlineData[dataIndex]
  const closes = allKlineData.map(x => x.close)
  const highs = allKlineData.map(x => x.high)
  const lows = allKlineData.map(x => x.low)
  const volumes = allKlineData.map(x => x.volume)

  const info = {
    visible: true,
    subVisible: true,
    mainValues: {},
    subValues: {}
  }

  // 主图指标值
  if (mainIndicator.value === 'MA') {
    const mas = { 5: 'MA5', 10: 'MA10', 20: 'MA20', 30: 'MA30', 40: 'MA40', 60: 'MA60' }
    for (const [n, label] of Object.entries(mas)) {
      const ma = calcMA(closes, +n)
      info.mainValues[label] = ma[dataIndex] != null ? ma[dataIndex]?.toFixed(2) : '--'
    }
  } else if (mainIndicator.value === 'EMA') {
    const emas = { 5: 'EMA5', 10: 'EMA10', 20: 'EMA20', 30: 'EMA30', 40: 'EMA40', 60: 'EMA60' }
    for (const [n, label] of Object.entries(emas)) {
      const ema = calcEMA(closes, +n)
      info.mainValues[label] = ema[dataIndex] != null ? ema[dataIndex]?.toFixed(2) : '--'
    }
  } else if (mainIndicator.value === 'BOLL') {
    const boll = calcBOLL(closes)
    info.mainValues = {
      'BOLL上轨': boll[dataIndex]?.upper != null ? boll[dataIndex].upper.toFixed(2) : '--',
      'BOLL中轨': boll[dataIndex]?.mid != null ? boll[dataIndex].mid.toFixed(2) : '--',
      'BOLL下轨': boll[dataIndex]?.lower != null ? boll[dataIndex].lower.toFixed(2) : '--',
    }
  }

  // 副图指标值
  if (subIndicator.value === 'MACD') {
    const m = calcMACD(closes)
    info.subValues = { DIF: m.dif[dataIndex] != null ? m.dif[dataIndex]?.toFixed(4) : '--', DEA: m.dea[dataIndex] != null ? m.dea[dataIndex]?.toFixed(4) : '--', MACD: m.macd[dataIndex] != null ? m.macd[dataIndex]?.toFixed(4) : '--' }
  } else if (subIndicator.value === 'RSI') {
    const r6 = calcRSI(closes, 6), r12 = calcRSI(closes, 12), r24 = calcRSI(closes, 24)
    info.subValues = { RSI6: r6[dataIndex] ?? '--', RSI12: r12[dataIndex] ?? '--', RSI24: r24[dataIndex] ?? '--' }
  } else if (subIndicator.value === 'KDJ') {
    const kdj = calcKDJ(closes, highs, lows)
    info.subValues = { K: kdj.k[dataIndex] ?? '--', D: kdj.d[dataIndex] ?? '--', J: kdj.j[dataIndex] ?? '--' }
  } else if (subIndicator.value === 'WR') {
    const wr = calcWR(closes, highs, lows)
    info.subValues = { WR: wr[dataIndex] ?? '--' }
  } else if (subIndicator.value === 'OBV') {
    const obv = calcOBV(closes, volumes)
    info.subValues = { OBV: obv[dataIndex] ?? '--' }
  } else {
    info.subValues = { 成交量: fmtNum(d.volume) }
  }
  crossInfo.value = info
}

// dataZoom 事件 - 懒加载检测
let lastDataZoomTimer = null
const onDataZoom = (event) => {
  // 兼容 batch 和直接事件
  const dz = event.batch ? event.batch[0] : event
  if (!dz || isLoadingMore || allDataLoaded.value) return

  if (dz.start < 5 && dz.start >= 0) {
    if (lastDataZoomTimer) clearTimeout(lastDataZoomTimer)
    lastDataZoomTimer = setTimeout(() => {
      loadKline(true)
    }, 300)
  }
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
  window.addEventListener('resize', () => { chart?.resize() })
})

onUnmounted(() => { chart?.dispose(); if (aiCooldownTimer) clearInterval(aiCooldownTimer); if (lastDataZoomTimer) clearTimeout(lastDataZoomTimer) })

watch(() => route.params.symbol, (v) => {
  if (v) {
    allKlineData = []
    oldDataLen = 0
    allDataLoaded.value = false
    symbol.value = v
    infoName.value = route.query.name || ''
    infoMarket.value = ''
    nextTick(() => loadKline())
  }
})
</script>

<style scoped>
.kline-page { padding: 4px; display: flex; flex-direction: column; gap: 12px; }
.info-bar { }
.info-main { display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 12px; font-size: 13px; }
.info-left { display: flex; align-items: center; gap: 10px; flex: 1; min-width: 0; }
.search-input { width: 210px; }
.search-item { display: flex; align-items: center; gap: 8px; }
.search-code { font-weight: 600; font-size: 13px; min-width: 90px; }
.search-name { color: #606266; font-size: 13px; }
.info-symbol { font-size: 16px; font-weight: 700; color: #303133; }
.info-name { font-size: 18px; font-weight: 700; color: #303133; }
.info-price { font-size: 20px; font-weight: 700; }
.info-change { font-size: 15px; font-weight: 500; }
.info-ohlc { color: #606266; font-size: 13px; white-space: nowrap; }
.info-right { display: flex; align-items: center; gap: 8px; flex-shrink: 0; }
.search-btn { flex-shrink: 0; }
.ai-btn { margin-left: 4px; }

.chart-area-wrap { display: flex; flex-direction: column; gap: 12px; }
.chart-section { }
.chart-toolbar { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; margin-bottom: 8px; }
.toolbar-label { font-size: 12px; color: #909399; }
.draw-tools { }

.chart-wrapper { position: relative; }
.chart-container { height: 580px; }

/* 十字光标指标叠加层 */
.cross-overlay {
  position: absolute;
  pointer-events: none;
  z-index: 10;
  display: flex;
  flex-wrap: wrap;
  gap: 4px 12px;
  padding: 4px 8px;
  background: rgba(0, 0, 0, 0.7);
  border-radius: 4px;
  font-size: 11px;
  line-height: 1.5;
}
.cross-overlay-main { top: 8px; left: 8px; }
.cross-overlay-sub { top: 73%; left: 8px; }
.cross-label { color: #e0e0e0; white-space: nowrap; }

.no-more-tip { text-align: center; color: #909399; font-size: 12px; padding: 4px; }

/* AI面板 - 下方 */
.ai-panel-bottom { }
.ai-card { }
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
