<!--
  文件名: index.vue
  相对路径: src/web/src/views/market/index.vue
  功能: 行情中心，交易所Tab切换+实时行情+分页+自选
  开源协议: AGPL-3.0
  版权与作者: Copyright (c) 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
  创建日期: 2026-06-27
-->
<template>
  <div>
    <el-card>
      <template #header>
        <div style="display: flex; align-items: center; gap: 12px; flex-wrap: wrap">
          <el-input v-model="keyword" placeholder="搜索品种代码/名称" style="width: 260px" clearable @keyup.enter="loadData" @clear="loadData" />
          <el-button type="primary" @click="loadData">搜索</el-button>
          <el-button @click="loadData">刷新</el-button>
          <el-segmented v-model="activeTab" :options="tabs" @change="onTabChange" />
        </div>
      </template>

      <div style="display: flex; gap: 24px; margin-bottom: 12px; font-size: 13px; color: #606266">
        <span>品种 <b>{{ total }}</b></span>
        <span style="color: #f56c6c">上涨 <b>{{ upCount }}</b></span>
        <span style="color: #67c23a">下跌 <b>{{ downCount }}</b></span>
        <span style="color: #909399">平盘 <b>{{ flatCount }}</b></span>
      </div>

      <el-table :data="items" v-loading="loading" stripe highlight-current-row @row-click="goKline" style="cursor: pointer">
        <el-table-column label="" width="40">
          <template #default="{ row }">
            <span @click.stop="toggleStar(row)" style="cursor: pointer; font-size: 16px">{{ isStarred(row.symbol) ? '★' : '☆' }}</span>
          </template>
        </el-table-column>
        <el-table-column prop="symbol" label="代码" width="140" />
        <el-table-column prop="name" label="名称" width="120" />
        <el-table-column prop="exchange" label="交易所" width="100" />
        <el-table-column label="最新价" width="110" align="right">
          <template #default="{ row }">
            <span :class="priceClass(row)">{{ formatPrice(row) }}</span>
          </template>
        </el-table-column>
        <el-table-column label="涨跌额" width="100" align="right">
          <template #default="{ row }"><span :class="priceClass(row)">{{ formatChange(row) }}</span></template>
        </el-table-column>
        <el-table-column label="涨跌幅" width="100" align="right">
          <template #default="{ row }"><span :class="priceClass(row)">{{ formatPct(row) }}</span></template>
        </el-table-column>
        <el-table-column label="成交量" width="100" align="right">
          <template #default="{ row }">{{ formatVol(row) }}</template>
        </el-table-column>
        <el-table-column label="操作" width="80" align="center">
          <template #default="{ row }">
            <el-button link type="primary" @click.stop="goKline(row)">K线</el-button>
          </template>
        </el-table-column>
      </el-table>

      <div style="display: flex; justify-content: flex-end; margin-top: 12px">
        <el-pagination v-model:current-page="page" :page-size="pageSize" :total="total" layout="prev, pager, next, total" @current-change="loadData" />
      </div>
    </el-card>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { getMarketData, getMarketIndices, batchTick } from '../../api'

const router = useRouter()
const loading = ref(false)
const items = ref([])
const total = ref(0)
const page = ref(1)
const pageSize = 50
const keyword = ref('')
const activeTab = ref('INDEX')
const tabs = [
  { label: '⭐ 自选', value: 'STAR' },
  { label: '上证', value: 'SSE' }, { label: '深证', value: 'SZSE' },
  { label: '北交所', value: 'BSE' }, { label: '基金', value: 'FUND' },
  { label: '郑商所', value: 'CZCE' }, { label: '大商所', value: 'DCE' },
  { label: '上期所', value: 'SHFE' }, { label: '能源中心', value: 'INE' },
  { label: '中金所', value: 'CFFEX' }, { label: '广期所', value: 'GFEX' },
  { label: '指数', value: 'INDEX' },
]

const stars = ref(JSON.parse(localStorage.getItem('agiquant_stars') || '[]'))
const isStarred = (s) => stars.value.includes(s)
const toggleStar = (row) => {
  const idx = stars.value.indexOf(row.symbol)
  idx === -1 ? stars.value.push(row.symbol) : stars.value.splice(idx, 1)
  localStorage.setItem('agiquant_stars', JSON.stringify(stars.value))
}

const upCount = computed(() => items.value.filter(i => (i._realtime?.change_pct || 0) > 0).length)
const downCount = computed(() => items.value.filter(i => (i._realtime?.change_pct || 0) < 0).length)
const flatCount = computed(() => items.value.length - upCount.value - downCount.value)

const priceClass = (row) => {
  const chg = row._realtime?.change || 0
  return chg > 0 ? 'price-up' : chg < 0 ? 'price-down' : 'price-flat'
}
const formatPrice = (row) => row._realtime?.price?.toFixed(2) || '--'
const formatChange = (row) => { const c = row._realtime?.change; return c != null ? (c >= 0 ? '+' : '') + c.toFixed(2) : '--' }
const formatPct = (row) => { const c = row._realtime?.change_pct; return c != null ? (c >= 0 ? '+' : '') + c.toFixed(2) + '%' : '--' }
const formatVol = (row) => { const v = row._realtime?.volume; if (!v) return '--'; return v >= 10000 ? (v/10000).toFixed(1)+'万' : v.toLocaleString() }

const onTabChange = () => { page.value = 1; keyword.value = ''; loadData() }
const goKline = (row) => router.push(`/kline/${row.symbol}`)

const loadData = async () => {
  loading.value = true
  try {
    if (activeTab.value === 'STAR') {
      if (stars.value.length === 0) {
        const res = await getMarketIndices()
        items.value = res.data?.items || []
        total.value = items.value.length
      } else {
        const res = await batchTick(stars.value.slice(0, 50))
        const q = res.data || {}
        items.value = stars.value.filter(s => q[s]).map(s => ({ symbol: s, name: '', exchange: '', _realtime: q[s] }))
        total.value = items.value.length
      }
    } else {
      const res = await getMarketData({ keyword: keyword.value || undefined, exchange: activeTab.value, page: page.value, page_size: pageSize })
      items.value = res.data?.items || []
      total.value = res.data?.total || 0
      if (items.value.length > 0) {
        const syms = items.value.map(i => i.symbol || i.full_symbol).filter(Boolean)
        const tickRes = await batchTick(syms)
        const q = tickRes.data || {}
        items.value.forEach(i => { if (q[i.symbol]) i._realtime = q[i.symbol] })
      }
    }
  } catch (e) { console.error(e) }
  loading.value = false
}

onMounted(loadData)
</script>
