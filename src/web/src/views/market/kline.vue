<!-- File: src/web/src/views/market/kline.vue -->

<!--
  K线图页面
  功能：
  1. 17种K线周期切换
  2. 技术指标叠加（MA/VOL/RSI/MACD）
  3. 异常值过滤（3σ原则）
  4. 品种信息展示
-->
<template>
  <div class="kline-container">
    <el-card shadow="hover">
      <template #header>
        <div class="card-header">
          <span>K线图 - {{ symbol }}</span>
          <el-space>
            <el-select v-model="period" @change="loadKlineData" style="width: 120px">
              <el-option-group label="分笔"><el-option label="Tick" value="tick" /></el-option-group>
              <el-option-group label="分钟">
                <el-option label="1分钟" value="1m" />
                <el-option label="3分钟" value="3m" />
                <el-option label="5分钟" value="5m" />
                <el-option label="15分钟" value="15m" />
                <el-option label="30分钟" value="30m" />
                <el-option label="45分钟" value="45m" />
              </el-option-group>
              <el-option-group label="小时">
                <el-option label="1小时" value="1h" />
                <el-option label="2小时" value="2h" />
                <el-option label="4小时" value="4h" />
                <el-option label="6小时" value="6h" />
                <el-option label="12小时" value="12h" />
              </el-option-group>
              <el-option-group label="日/周/月">
                <el-option label="日线" value="1d" />
                <el-option label="周线" value="1w" />
                <el-option label="月线" value="1M" />
                <el-option label="季线" value="3M" />
                <el-option label="年线" value="1Y" />
              </el-option-group>
            </el-select>
            <el-date-picker
              v-model="dateRange"
              type="daterange"
              range-separator="至"
              start-placeholder="开始日期"
              end-placeholder="结束日期"
              @change="loadKlineData"
              style="width: 240px"
            />
            <el-button @click="goBack">返回</el-button>
          </el-space>
        </div>
      </template>

      <div v-loading="loading" class="kline-chart-wrapper">
        <div ref="chartRef" class="kline-chart"></div>
      </div>

      <el-divider />
      <div class="symbol-info">
        <el-descriptions :column="4" border>
          <el-descriptions-item label="代码">{{ symbolInfo.code || symbol }}</el-descriptions-item>
          <el-descriptions-item label="名称">{{ symbolInfo.name || '-' }}</el-descriptions-item>
          <el-descriptions-item label="类型">{{ symbolInfo.type || '-' }}</el-descriptions-item>
          <el-descriptions-item label="市场">{{ symbolInfo.market || '-' }}</el-descriptions-item>
        </el-descriptions>
      </div>
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, onUnmounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import * as klinecharts from 'klinecharts'
import { getSymbolDetail, getKlineData } from '@/api/symbol'

const route = useRoute()
const router = useRouter()
const symbol = ref(route.params.symbol as string)
const period = ref('1d')
const dateRange = ref<[Date, Date] | null>(null)
const loading = ref(false)
const chartRef = ref<HTMLElement | null>(null)
let chartInstance: any = null

const symbolInfo = ref({ code: '', name: '', type: '', market: '' })

const filterOutliers = (data: any[]): any[] => {
  if (data.length < 3) return data
  const allPrices: number[] = []
  data.forEach(item => allPrices.push(item.open, item.high, item.low, item.close))
  const mean = allPrices.reduce((sum, val) => sum + val, 0) / allPrices.length
  const variance = allPrices.reduce((sum, val) => sum + Math.pow(val - mean, 2), 0) / allPrices.length
  const stdDev = Math.sqrt(variance)
  const lowerBound = mean - 3 * stdDev
  const upperBound = mean + 3 * stdDev
  return data.filter(item => {
    return item.open >= lowerBound && item.open <= upperBound &&
           item.high >= lowerBound && item.high <= upperBound &&
           item.low >= lowerBound && item.low <= upperBound &&
           item.close >= lowerBound && item.close <= upperBound
  })
}

const loadSymbolInfo = async () => {
  try {
    const res = await getSymbolDetail(symbol.value)
    symbolInfo.value = { code: res.code || symbol.value, name: res.name || '-', type: res.type || '-', market: res.market || '-' }
  } catch (error) { console.error('加载品种信息失败:', error) }
}

const loadKlineData = async () => {
  if (!chartInstance) return
  loading.value = true
  try {
    const params: any = { period: period.value }
    if (dateRange.value && dateRange.value.length === 2) {
      params.start_date = dateRange.value[0].toISOString().split('T')[0]
      params.end_date = dateRange.value[1].toISOString().split('T')[0]
    }
    const data = await getKlineData(symbol.value, params)
    const filteredData = filterOutliers(data.data || [])
    const klineData = filteredData.map((item: any) => ({
      timestamp: new Date(item.timestamp).getTime(),
      open: item.open, high: item.high, low: item.low, close: item.close,
      volume: item.volume || 0, turnover: item.amount || 0
    }))
    chartInstance.applyNewData(klineData)
  } catch (error) { console.error('加载K线数据失败:', error) }
  finally { loading.value = false }
}

const initChart = () => {
  if (!chartRef.value) return
  chartInstance = klinecharts.init(chartRef.value, {
    styles: { grid: { horizontal: { show: true, color: '#EDEDED' }, vertical: { show: true, color: '#EDEDED' } } }
  })
  chartInstance.createIndicator('MA', false, { id: 'candle_pane' })
  chartInstance.createIndicator('VOL', false, { id: 'volume_pane' })
  loadKlineData()
}

const goBack = () => router.back()

onMounted(() => { loadSymbolInfo(); initChart() })
onUnmounted(() => { if (chartInstance) chartInstance.dispose() })
</script>

<style scoped lang="scss">
.kline-container { padding: 20px; }
.card-header { display: flex; justify-content: space-between; align-items: center; }
.kline-chart-wrapper { height: 600px; }
.kline-chart { width: 100%; height: 100%; }
.symbol-info { margin-top: 20px; }
</style>