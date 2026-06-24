<!-- File: src/web/src/views/market/index.vue -->

<!--
  行情中心
  功能：
  1. 市场分类Tab（期货/股票/基金/指数）
  2. 品种搜索（代码/名称）
  3. 行情列表（含实时更新）
  4. 自选股管理
  5. 点击跳转K线
-->
<template>
  <div class="market-container">
    <!-- 搜索和Tab -->
    <el-card class="search-card">
      <el-form :inline="true" :model="searchForm">
        <el-form-item label="品种搜索">
          <el-input
            v-model="searchForm.keyword"
            placeholder="输入品种代码或名称"
            clearable
            @keyup.enter="handleSearch"
          >
            <template #prefix><el-icon><Search /></el-icon></template>
          </el-input>
        </el-form-item>
        <el-form-item label="市场类型">
          <el-select v-model="searchForm.market_type" placeholder="全部" clearable style="width: 150px">
            <el-option label="期货" value="futures" />
            <el-option label="股票" value="stock" />
            <el-option label="基金" value="fund" />
            <el-option label="指数" value="index" />
          </el-select>
        </el-form-item>
        <el-form-item>
          <el-button type="primary" @click="handleSearch"><el-icon><Search /></el-icon>搜索</el-button>
          <el-button @click="handleReset">重置</el-button>
          <el-button type="success" @click="handleRefresh"><el-icon><Refresh /></el-icon>刷新数据</el-button>
        </el-form-item>
      </el-form>
    </el-card>

    <!-- 统计卡片 -->
    <el-row :gutter="20" class="stats-row">
      <el-col :xs="24" :sm="12" :md="6" v-for="(stat, key) in stats" :key="key">
        <el-card shadow="hover">
          <div class="stat-item">
            <div class="stat-label">{{ stat.label }}</div>
            <div class="stat-value">{{ stat.value }}</div>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <!-- 品种列表 -->
    <el-card class="table-card">
      <template #header>
        <div class="card-header">
          <span>品种列表</span>
          <el-tag type="info">共 {{ total }} 个品种</el-tag>
        </div>
      </template>

      <el-table v-loading="loading" :data="symbolList" stripe @row-click="handleRowClick">
        <el-table-column prop="symbol" label="品种代码" width="120" fixed />
        <el-table-column prop="name" label="品种名称" min-width="150" />
        <el-table-column prop="type" label="类型" width="100">
          <template #default="{ row }"><el-tag :type="getTypeColor(row.type)" size="small">{{ getTypeName(row.type) }}</el-tag></template>
        </el-table-column>
        <el-table-column prop="exchange" label="交易所" width="120" />
        <el-table-column label="最新价" width="120" align="right">
          <template #default="{ row }">{{ row.last_price || '-' }}</template>
        </el-table-column>
        <el-table-column label="涨跌幅" width="100" align="right">
          <template #default="{ row }">
            <span :class="(row.change_pct || 0) >= 0 ? 'text-success' : 'text-danger'">
              {{ row.change_pct ? (row.change_pct >= 0 ? '+' : '') + row.change_pct + '%' : '-' }}
            </span>
          </template>
        </el-table-column>
        <el-table-column prop="volume" label="成交量" width="120" align="right" />
        <el-table-column label="操作" width="200" fixed="right">
          <template #default="{ row }">
            <el-button link type="primary" size="small" @click.stop="handleViewKline(row)">K线</el-button>
            <el-button link type="success" size="small" @click.stop="handleAddWatchlist(row)">自选</el-button>
          </template>
        </el-table-column>
      </el-table>

      <el-pagination
        v-model:current-page="currentPage"
        v-model:page-size="pageSize"
        :total="total"
        :page-sizes="[10, 20, 50, 100]"
        layout="total, sizes, prev, pager, next, jumper"
        @size-change="loadSymbolList"
        @current-change="loadSymbolList"
        class="pagination"
      />
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { Search, Refresh } from '@element-plus/icons-vue'
import { getSymbolList, getSymbolStats } from '@/api/symbol'
import { useMarketStore } from '@/store/modules/market'

const router = useRouter()
const marketStore = useMarketStore()

const searchForm = reactive({ keyword: '', market_type: '' })
const loading = ref(false)
const symbolList = ref<any[]>([])
const total = ref(0)
const currentPage = ref(1)
const pageSize = ref(20)

const stats = computed(() => ({
  total: { label: '品种总数', value: total.value },
  stock: { label: '股票', value: symbolList.value.filter(s => s.type === 'stock').length },
  futures: { label: '期货', value: symbolList.value.filter(s => s.type === 'futures').length },
  fund: { label: '基金', value: symbolList.value.filter(s => s.type === 'fund').length }
}))

const loadSymbolList = async () => {
  loading.value = true
  try {
    const res = await getSymbolList({
      page: currentPage.value,
      page_size: pageSize.value,
      keyword: searchForm.keyword || undefined,
      market: searchForm.market_type || undefined
    })
    symbolList.value = res.items || []
    total.value = res.total || 0
  } catch (error) {
    ElMessage.error('加载品种列表失败')
  } finally {
    loading.value = false
  }
}

const handleSearch = () => { currentPage.value = 1; loadSymbolList() }
const handleReset = () => { searchForm.keyword = ''; searchForm.market_type = ''; handleSearch() }
const handleRefresh = async () => { await loadSymbolList(); ElMessage.success('刷新成功') }
const handleViewKline = (row: any) => router.push({ name: 'Kline', params: { symbol: row.symbol } })
const handleAddWatchlist = (row: any) => { marketStore.addWatchlist(row.symbol); ElMessage.success('已添加到自选') }
const handleRowClick = (row: any) => handleViewKline(row)

const getTypeColor = (type: string) => ({ stock: '', futures: 'warning', fund: 'success', index: 'danger' }[type] || '')
const getTypeName = (type: string) => ({ stock: '股票', futures: '期货', fund: '基金', index: '指数' }[type] || type)

onMounted(() => { loadSymbolList(); marketStore.loadWatchlist() })
</script>

<style scoped lang="scss">
.market-container { padding: 20px; }
.search-card { margin-bottom: 20px; }
.stats-row { margin-bottom: 20px; }
.stat-item { text-align: center;
  .stat-label { font-size: 14px; color: #909399; margin-bottom: 8px; }
  .stat-value { font-size: 28px; font-weight: bold; color: #409EFF; }
}
.table-card .card-header { display: flex; justify-content: space-between; align-items: center; }
.pagination { margin-top: 20px; display: flex; justify-content: flex-end; }
.text-success { color: #67C23A; }
.text-danger { color: #F56C6C; }
</style>