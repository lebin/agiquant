<!--
  文件名: index.vue
  相对路径: src/web/src/views/market/index.vue
  功能: 行情中心 — 左侧市场树+右侧行情表格+异动高亮+自选管理
  开源协议: AGPL-3.0
  版权与作者: Copyright (c) 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
  创建日期: 2026-06-27
  更新日期: 2026-06-28
-->
<template>
  <div class="market-center">
    <div class="mc-layout">
      <!-- 左侧市场树 -->
      <div class="mc-left">
        <el-card shadow="never" class="tree-card">
          <div class="market-tree">
            <div
              v-for="node in marketNodes"
              :key="node.id"
              class="tree-node"
              :class="{ active: activeMarket === node.id }"
              @click="selectMarket(node.id)"
              @contextmenu.prevent="onNodeContext(node, $event)"
            >
              <span class="node-icon">{{ node.icon }}</span>
              <span class="node-label">{{ node.label }}</span>
              <span class="node-arrow" v-if="node.children">▶</span>
            </div>
          </div>
          <!-- 子节点（当前选中市场的二级节点） -->
          <div v-if="activeMarketChildren.length > 0" class="sub-tree">
            <div
              v-for="child in activeMarketChildren"
              :key="child.id"
              class="sub-node"
              :class="{ active: activeExchange === child.id }"
              @click="selectExchange(child.id)"
            >
              <span class="sub-node-label">{{ child.label }}</span>
              <span class="sub-node-count">{{ child.count }}</span>
            </div>
          </div>
        </el-card>
      </div>

      <!-- 右侧行情表格 -->
      <div class="mc-right">
        <!-- 工具栏 -->
        <div class="mc-toolbar">
          <el-input v-model="searchKeyword" placeholder="搜索代码/名称/拼音" style="width: 260px" clearable @keyup.enter="doSearch" prefix-icon="Search" />
          <el-select v-model="marketFilter" placeholder="市场筛选" style="width: 130px" clearable @change="doSearch">
            <el-option v-for="f in marketFilters" :key="f.value" :label="f.label" :value="f.value" />
          </el-select>
          <el-switch v-model="starOnly" active-text="仅自选" @change="doSearch" />
          <div style="flex:1"></div>
          <span class="mc-stats">
            品种 <b>{{ total }}</b>&nbsp;
            <span class="up">涨 <b>{{ upCount }}</b></span>&nbsp;
            <span class="down">跌 <b>{{ downCount }}</b></span>&nbsp;
            <span class="flat">平 <b>{{ flatCount }}</b></span>
          </span>
          <el-button @click="loadData" :loading="loading" size="small">刷新</el-button>
          <el-popover placement="bottom-end" :width="180" trigger="click">
            <template #reference>
              <el-button size="small">列设置</el-button>
            </template>
            <el-checkbox-group v-model="visibleColumns">
              <el-checkbox v-for="col in allColumns" :key="col.key" :label="col.key" :value="col.key" style="display:block;margin:4px 0">{{ col.label }}</el-checkbox>
            </el-checkbox-group>
          </el-popover>
        </div>

        <!-- 行情表格 -->
        <el-table
          :data="items"
          v-loading="loading"
          stripe
          highlight-current-row
          @row-dblclick="openKline"
          @row-contextmenu="onRowContext"
          style="cursor: pointer; width: 100%"
          :default-sort="{ prop: 'pct', order: 'descending' }"
        >
          <el-table-column label="" width="40" fixed="left">
            <template #default="{ row }">
              <span @click.stop="toggleStar(row)" class="star-btn" :class="{ starred: isStarred(row) }">
                {{ isStarred(row) ? '★' : '☆' }}
              </span>
            </template>
          </el-table-column>
          <el-table-column v-if="visCol('symbol')" prop="symbol" label="代码" width="130" fixed="left" sortable="custom" />
          <el-table-column v-if="visCol('name')" prop="name" label="名称" width="110" />
          <el-table-column v-if="visCol('exchange')" prop="exchange" label="交易所" width="90" />
          <el-table-column v-if="visCol('price')" label="最新价" width="100" align="right" sortable="custom" sort-by="price">
            <template #default="{ row }">
              <span :class="priceClass(row)" class="highlight-cell" :data-pct="Math.abs(row._realtime?.change_pct || 0)">
                {{ fmtPrice(row) }}
              </span>
            </template>
          </el-table-column>
          <el-table-column v-if="visCol('change')" label="涨跌额" width="90" align="right" sortable="custom">
            <template #default="{ row }">
              <span :class="priceClass(row)">{{ fmtChange(row) }}</span>
            </template>
          </el-table-column>
          <el-table-column v-if="visCol('pct')" label="涨跌幅" width="90" align="right" sortable="custom" sort-by="pct">
            <template #default="{ row }">
              <span :class="priceClass(row)" class="highlight-cell" :data-pct="Math.abs(row._realtime?.change_pct || 0)">
                {{ fmtPct(row) }}
              </span>
            </template>
          </el-table-column>
          <el-table-column v-if="visCol('volume')" label="成交量" width="100" align="right" sortable="custom">
            <template #default="{ row }">
              <span :class="{ 'volume-spike': isVolumeSpike(row) }">
                {{ fmtVol(row) }}
                <span v-if="isVolumeSpike(row)" class="spike-badge">🔥</span>
              </span>
            </template>
          </el-table-column>
          <el-table-column v-if="visCol('amount')" label="成交额" width="100" align="right" sortable="custom">
            <template #default="{ row }">
              {{ fmtAmount(row) }}
            </template>
          </el-table-column>
          <el-table-column v-if="visCol('open')" label="开盘" width="80" align="right">
            <template #default="{ row }">{{ row._realtime?.open?.toFixed(2) || '--' }}</template>
          </el-table-column>
          <el-table-column v-if="visCol('high')" label="最高" width="80" align="right">
            <template #default="{ row }"><span class="price-up">{{ row._realtime?.high?.toFixed(2) || '--' }}</span></template>
          </el-table-column>
          <el-table-column v-if="visCol('low')" label="最低" width="80" align="right">
            <template #default="{ row }"><span class="price-down">{{ row._realtime?.low?.toFixed(2) || '--' }}</span></template>
          </el-table-column>
          <el-table-column v-if="visCol('prev_close')" label="昨收" width="80" align="right">
            <template #default="{ row }">{{ row._realtime?.prev_close?.toFixed(2) || '--' }}</template>
          </el-table-column>
          <el-table-column label="操作" width="80" align="center" fixed="right">
            <template #default="{ row }">
              <el-button link type="primary" size="small" @click.stop="openKline(row)">K线</el-button>
            </template>
          </el-table-column>
        </el-table>

        <div class="mc-pagination">
          <el-pagination v-model:current-page="page" :page-size="pageSize" :total="total" layout="prev, pager, next, total" @current-change="loadData" small />
        </div>
      </div>
    </div>

    <!-- 右键菜单 -->
    <div
      v-show="ctxMenu.visible"
      class="ctx-menu"
      :style="{ left: ctxMenu.x + 'px', top: ctxMenu.y + 'px' }"
    >
      <div class="ctx-item" @click="ctxAddStar">添加到自选</div>
      <div class="ctx-item" @click="ctxOpenKline">打开K线图表</div>
    </div>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted, onUnmounted } from 'vue'
import { useRouter } from 'vue-router'
import { getMarketData, getMarketIndices, batchTick, getMarketSectors } from '../../api'
import { Search } from '@element-plus/icons-vue'

const router = useRouter()
const loading = ref(false)
const items = ref([])
const total = ref(0)
const page = ref(1)
const pageSize = 50
const searchKeyword = ref('')
const marketFilter = ref('')
const starOnly = ref(false)
const activeMarket = ref('star')
const activeExchange = ref('')

// 市场树
const marketNodes = [
  { id: 'star', label: '自选', icon: '⭐' },
  { id: 'stock', label: 'A股', icon: '📊' },
  { id: 'fund', label: '基金', icon: '💰' },
  { id: 'index', label: '股指', icon: '📈' },
  { id: 'futures', label: '期货', icon: '🛢️' },
  { id: 'hk_stock', label: '港股', icon: '🇭🇰' },
  { id: 'us_stock', label: '美股', icon: '🇺🇸' },
  { id: 'other', label: '其他', icon: '📦' },
]

const marketChildren = {
  stock: [
    { id: 'SSE', label: '上证主板', count: 0 },
    { id: 'SZSE', label: '深证主板', count: 0 },
    { id: 'GEM', label: '创业板', count: 0 },
    { id: 'STAR', label: '科创板', count: 0 },
    { id: 'BSE', label: '北交所', count: 0 },
  ],
  futures: [
    { id: 'SHFE', label: '上期所', count: 0 },
    { id: 'DCE', label: '大商所', count: 0 },
    { id: 'CZCE', label: '郑商所', count: 0 },
    { id: 'CFFEX', label: '中金所', count: 0 },
    { id: 'INE', label: '能源中心', count: 0 },
    { id: 'GFEX', label: '广期所', count: 0 },
  ],
}
const activeMarketChildren = computed(() => marketChildren[activeMarket.value] || [])
const marketFilters = computed(() => {
  const children = marketChildren[activeMarket.value]
  if (children) return children.map(c => ({ label: c.label, value: c.id }))
  const mktMap = {
    star: [], stock: [], fund: [{ label: '基金', value: 'FUND' }],
    index: [{ label: '指数', value: 'INDEX' }],
    hk_stock: [{ label: '港股', value: 'HK' }],
    us_stock: [{ label: '美股', value: 'US' }],
    other: [],
  }
  return mktMap[activeMarket.value] || []
})

// 列设置
const allColumns = [
  { key: 'symbol', label: '代码' }, { key: 'name', label: '名称' }, { key: 'exchange', label: '交易所' },
  { key: 'price', label: '最新价' }, { key: 'change', label: '涨跌额' }, { key: 'pct', label: '涨跌幅' },
  { key: 'volume', label: '成交量' }, { key: 'amount', label: '成交额' },
  { key: 'open', label: '开盘' }, { key: 'high', label: '最高' }, { key: 'low', label: '最低' }, { key: 'prev_close', label: '昨收' },
]
const visibleColumns = ref(allColumns.map(c => c.key))
const visCol = (key) => visibleColumns.value.includes(key)

// 自选（期货用 full_symbol 品种代码存，换月不丢）
const stars = ref(JSON.parse(localStorage.getItem('agiquant_stars') || '[]'))
const _starKey = (row) => row.full_symbol || row.symbol
const isStarred = (row) => stars.value.includes(_starKey(row))
const toggleStar = (row) => {
  const key = _starKey(row)
  const idx = stars.value.indexOf(key)
  idx === -1 ? stars.value.push(key) : stars.value.splice(idx, 1)
  localStorage.setItem('agiquant_stars', JSON.stringify(stars.value))
}

// 右键菜单
const ctxMenu = reactive({ visible: false, x: 0, y: 0, symbol: '', full_symbol: '', name: '' })
const onNodeContext = (node, e) => {
  ctxMenu.x = e.clientX; ctxMenu.y = e.clientY; ctxMenu.symbol = ''; ctxMenu.full_symbol = ''; ctxMenu.name = ''; ctxMenu.visible = true
}
const onRowContext = (row, column, e) => {
  e.preventDefault()
  ctxMenu.x = e.clientX; ctxMenu.y = e.clientY
  ctxMenu.symbol = row.symbol || ''; ctxMenu.full_symbol = row.full_symbol || ''; ctxMenu.name = row.name || ''
  ctxMenu.visible = true
}
const ctxAddStar = () => {
  const key = ctxMenu.full_symbol || ctxMenu.symbol
  if (key) {
    const idx = stars.value.indexOf(key)
    if (idx === -1) { stars.value.push(key) }
    else { stars.value.splice(idx, 1) }
    localStorage.setItem('agiquant_stars', JSON.stringify(stars.value))
  }
  ctxMenu.visible = false
}
const ctxOpenKline = () => {
  if (ctxMenu.symbol) {
    window.open(`/kline/${ctxMenu.symbol}${ctxMenu.name ? '?name=' + encodeURIComponent(ctxMenu.name) : ''}`, '_blank')
  }
  ctxMenu.visible = false
}
const closeCtxMenu = () => { ctxMenu.visible = false }

// 统计
const upCount = computed(() => items.value.filter(i => (i._realtime?.change_pct || 0) > 0).length)
const downCount = computed(() => items.value.filter(i => (i._realtime?.change_pct || 0) < 0).length)
const flatCount = computed(() => items.value.length - upCount.value - downCount.value)

// 格式化
const priceClass = (row) => {
  const chg = row._realtime?.change || 0
  return chg > 0 ? 'price-up' : chg < 0 ? 'price-down' : 'price-flat'
}
const fmtPrice = (row) => row._realtime?.price?.toFixed(2) || '--'
const fmtChange = (row) => { const c = row._realtime?.change; return c != null ? (c >= 0 ? '+' : '') + c.toFixed(2) : '--' }
const fmtPct = (row) => { const c = row._realtime?.change_pct; return c != null ? (c >= 0 ? '+' : '') + c.toFixed(2) + '%' : '--' }
const fmtVol = (row) => { const v = row._realtime?.volume; if (!v) return '--'; return v >= 10000 ? (v/10000).toFixed(1)+'万' : v.toLocaleString() }
const fmtAmount = (row) => { const v = row._realtime?.amount; if (!v) return '--'; return v >= 100000000 ? (v/100000000).toFixed(1)+'亿' : v >= 10000 ? (v/10000).toFixed(1)+'万' : v.toLocaleString() }
const isVolumeSpike = (row) => {
  // 标记成交量异常放大
  const v = row._realtime?.volume || 0
  const avgV = row._realtime?.avg_volume_5 || 0
  return avgV > 0 && v > avgV * 2
}

const selectMarket = (id) => {
  activeMarket.value = id
  activeExchange.value = ''
  page.value = 1
  searchKeyword.value = ''
  marketFilter.value = ''
  loadData()
}
const selectExchange = (id) => {
  activeExchange.value = id
  page.value = 1
  marketFilter.value = id
  loadData()
}
const doSearch = () => { page.value = 1; loadData() }
const openKline = (row) => {
  if (row.symbol) {
    const nameParam = row.name ? `?name=${encodeURIComponent(row.name)}` : ''
    window.open(`/kline/${row.symbol}${nameParam}`, '_blank')
  }
}

const loadData = async () => {
  loading.value = true
  try {
    if (activeMarket.value === 'star' || starOnly.value) {
      const list = starOnly.value ? stars.value : (activeMarket.value === 'star' ? stars.value : [])
      if (list.length === 0) {
        // 无自选时显示指数
        const res = await getMarketIndices()
        items.value = res.data?.items || []
        total.value = items.value.length
      } else {
        const pageList = list.slice((page.value - 1) * pageSize, page.value * pageSize)
        const res = await batchTick(pageList)
        const q = res.data || {}
        items.value = pageList.filter(s => q[s]).map(s => ({ symbol: s, name: '', exchange: '', _realtime: q[s] }))
        total.value = list.length
      }
    } else {
      const params = {
        keyword: searchKeyword.value || undefined,
        exchange: marketFilter.value || activeExchange.value || undefined,
        market: activeMarket.value,
        page: page.value,
        page_size: pageSize,
      }
      const res = await getMarketData(params)
      items.value = res.data?.items || []
      total.value = res.data?.total || 0
      // 批量获取实时行情
      if (items.value.length > 0) {
        const syms = items.value.map(i => i.symbol || i.full_symbol).filter(Boolean)
        if (syms.length > 0) {
          const tickRes = await batchTick(syms)
          const q = tickRes.data || {}
          items.value.forEach(i => { if (q[i.symbol]) i._realtime = q[i.symbol] })
        }
      }
    }
  } catch (e) { console.error(e) }
  loading.value = false
}

onMounted(loadData)
onMounted(() => { document.addEventListener('click', closeCtxMenu) })
onUnmounted(() => { document.removeEventListener('click', closeCtxMenu) })
</script>

<style scoped>
.market-center { padding: 4px; }
.mc-layout { display: flex; gap: 16px; }
.mc-left { width: 180px; flex-shrink: 0; }
.tree-card { }
.market-tree { }
.tree-node {
  display: flex; align-items: center; padding: 10px 12px; border-radius: 6px;
  cursor: pointer; font-size: 14px; transition: background 0.2s; user-select: none;
}
.tree-node:hover { background: #f0f2f5; }
.tree-node.active { background: #ecf5ff; color: #409EFF; font-weight: 600; }
.node-icon { margin-right: 8px; font-size: 16px; }
.node-label { flex: 1; }
.node-arrow { font-size: 10px; color: #c0c4cc; }
.sub-tree { padding-left: 16px; margin-top: 4px; }
.sub-node {
  display: flex; align-items: center; justify-content: space-between; padding: 6px 12px;
  border-radius: 4px; cursor: pointer; font-size: 13px; transition: background 0.2s;
}
.sub-node:hover { background: #f0f2f5; }
.sub-node.active { background: #ecf5ff; color: #409EFF; }
.sub-node-label { }
.sub-node-count { font-size: 11px; color: #c0c4cc; }
.mc-right { flex: 1; min-width: 0; }
.mc-toolbar { display: flex; gap: 8px; align-items: center; margin-bottom: 12px; flex-wrap: wrap; }
.mc-stats { font-size: 13px; color: #606266; }
.mc-stats .up { color: #f56c6c; }
.mc-stats .down { color: #67c23a; }
.mc-stats .flat { color: #909399; }

.star-btn { cursor: pointer; font-size: 16px; color: #c0c4cc; }
.star-btn.starred { color: #f0c040; }

.highlight-cell { transition: background-color 0.1s; }
/* 异动高亮：±3%浅色闪烁，±5%深色闪烁 */
.highlight-cell[data-pct] { }
.price-up { color: #f56c6c; font-weight: 500; }
.price-down { color: #67c23a; font-weight: 500; }
.price-flat { color: #909399; }
.volume-spike { color: #e6a23c; font-weight: 500; }
.spike-badge { margin-left: 4px; font-size: 12px; }

.mc-pagination { display: flex; justify-content: flex-end; margin-top: 12px; }

.ctx-menu {
  position: fixed; z-index: 9999; background: #fff; border: 1px solid #ebeef5;
  border-radius: 6px; box-shadow: 0 2px 12px rgba(0,0,0,0.12); min-width: 140px; padding: 4px 0;
}
.ctx-item { padding: 8px 16px; cursor: pointer; font-size: 13px; color: #606266; transition: background 0.2s; }
.ctx-item:hover { background: #f5f7fa; color: #409EFF; }
</style>
