<!-- File: src/web/src/views/market/index.vue -->

<template>
  <div class="market-container">
    <el-card class="search-card">
      <el-form :inline="true" :model="searchForm">
        <el-form-item label="品种搜索">
          <el-input
            v-model="searchForm.keyword"
            placeholder="输入品种代码或名称"
            clearable
            @keyup.enter="handleSearch"
          >
            <template #prefix>
              <el-icon><Search /></el-icon>
            </template>
          </el-input>
        </el-form-item>
        <el-form-item label="市场类型">
          <el-select v-model="searchForm.market_type" placeholder="全部" clearable style="width: 150px">
            <el-option label="股票" value="stock" />
            <el-option label="期货" value="futures" />
            <el-option label="基金" value="fund" />
            <el-option label="指数" value="index" />
          </el-select>
        </el-form-item>
        <el-form-item>
          <el-button type="primary" @click="handleSearch">
            <el-icon><Search /></el-icon>
            搜索
          </el-button>
          <el-button @click="handleReset">重置</el-button>
          <el-button type="success" @click="handleRefresh">
            <el-icon><Refresh /></el-icon>
            刷新数据
          </el-button>
        </el-form-item>
      </el-form>
    </el-card>

    <!-- 统计卡片 -->
    <el-row :gutter="20" class="stats-row">
      <el-col :xs="24" :sm="12" :md="6">
        <el-card shadow="hover">
          <div class="stat-item">
            <div class="stat-label">股票总数</div>
            <div class="stat-value">{{ stats.stock_count || 0 }}</div>
          </div>
        </el-card>
      </el-col>
      <el-col :xs="24" :sm="12" :md="6">
        <el-card shadow="hover">
          <div class="stat-item">
            <div class="stat-label">期货总数</div>
            <div class="stat-value">{{ stats.futures_count || 0 }}</div>
          </div>
        </el-card>
      </el-col>
      <el-col :xs="24" :sm="12" :md="6">
        <el-card shadow="hover">
          <div class="stat-item">
            <div class="stat-label">基金总数</div>
            <div class="stat-value">{{ stats.fund_count || 0 }}</div>
          </div>
        </el-card>
      </el-col>
      <el-col :xs="24" :sm="12" :md="6">
        <el-card shadow="hover">
          <div class="stat-item">
            <div class="stat-label">指数总数</div>
            <div class="stat-value">{{ stats.index_count || 0 }}</div>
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

      <el-table
        v-loading="loading"
        :data="symbolList"
        stripe
        style="width: 100%"
        @row-click="handleRowClick"
      >
        <el-table-column prop="symbol" label="品种代码" width="120" fixed />
        <el-table-column prop="name" label="品种名称" min-width="150" />
        <el-table-column prop="type" label="类型" width="100">
          <template #default="{ row }">
            <el-tag :type="getTypeColor(row.type)" size="small">
              {{ getTypeName(row.type) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="exchange" label="交易所" width="120" />
        <el-table-column prop="multiplier" label="合约乘数" width="120" />
        <el-table-column prop="pricetick" label="最小变动价位" width="130" />
        <el-table-column label="操作" width="200" fixed="right">
          <template #default="{ row }">
            <el-button link type="primary" size="small" @click.stop="handleViewDetail(row)">
              详情
            </el-button>
            <el-button link type="success" size="small" @click.stop="handleViewKline(row)">
              K线
            </el-button>
            <el-button link type="warning" size="small" @click.stop="handleCalculateFee(row)">
              费用
            </el-button>
          </template>
        </el-table-column>
      </el-table>

      <el-pagination
        v-model:current-page="currentPage"
        v-model:page-size="pageSize"
        :total="total"
        :page-sizes="[10, 20, 50, 100]"
        layout="total, sizes, prev, pager, next, jumper"
        @size-change="handleSizeChange"
        @current-change="handleCurrentChange"
        class="pagination"
      />
    </el-card>

    <!-- 品种详情对话框 -->
    <el-dialog v-model="detailDialogVisible" title="品种详情" width="600px">
      <el-descriptions :column="2" border v-if="currentSymbol">
        <el-descriptions-item label="品种代码">{{ currentSymbol.symbol }}</el-descriptions-item>
        <el-descriptions-item label="品种名称">{{ currentSymbol.name }}</el-descriptions-item>
        <el-descriptions-item label="类型">{{ getTypeName(currentSymbol.type) }}</el-descriptions-item>
        <el-descriptions-item label="交易所">{{ currentSymbol.exchange }}</el-descriptions-item>
        <el-descriptions-item label="合约乘数">{{ currentSymbol.multiplier }}</el-descriptions-item>
        <el-descriptions-item label="最小变动价位">{{ currentSymbol.pricetick }}</el-descriptions-item>
        <el-descriptions-item label="交易时间">{{ currentSymbol.trading_hours }}</el-descriptions-item>
        <el-descriptions-item label="最后交易日">{{ currentSymbol.last_trading_day }}</el-descriptions-item>
      </el-descriptions>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { Search, Refresh } from '@element-plus/icons-vue'
import { getSymbolList, getSymbolStats, parseSymbol } from '@/api/symbol'

const router = useRouter()

// 搜索表单
const searchForm = reactive({
  keyword: '',
  market_type: ''
})

// 统计数据
const stats = ref<any>({})

// 表格数据
const loading = ref(false)
const symbolList = ref<any[]>([])
const total = ref(0)
const currentPage = ref(1)
const pageSize = ref(20)

// 详情对话框
const detailDialogVisible = ref(false)
const currentSymbol = ref<any>(null)

// 加载品种列表
const loadSymbolList = async () => {
  loading.value = true
  try {
    const res = await getSymbolList({
      page: currentPage.value,
      page_size: pageSize.value,
      ...searchForm
    })
    symbolList.value = res.data?.items || []
    total.value = res.data?.total || 0
  } catch (error) {
    ElMessage.error('加载品种列表失败')
  } finally {
    loading.value = false
  }
}

// 加载统计数据
const loadStats = async () => {
  try {
    const res = await getSymbolStats()
    stats.value = res.data || {}
  } catch (error) {
    console.error('加载统计数据失败', error)
  }
}

// 搜索
const handleSearch = () => {
  currentPage.value = 1
  loadSymbolList()
}

// 重置
const handleReset = () => {
  searchForm.keyword = ''
  searchForm.market_type = ''
  handleSearch()
}

// 刷新数据
const handleRefresh = async () => {
  try {
    ElMessage.info('正在刷新品种数据...')
    // TODO: 调用刷新API
    await loadSymbolList()
    await loadStats()
    ElMessage.success('刷新成功')
  } catch (error) {
    ElMessage.error('刷新失败')
  }
}

// 查看详情
const handleViewDetail = async (row: any) => {
  try {
    const res = await parseSymbol(row.symbol)
    currentSymbol.value = res.data
    detailDialogVisible.value = true
  } catch (error) {
    ElMessage.error('获取详情失败')
  }
}

// 查看K线
const handleViewKline = (row: any) => {
  router.push({
    name: 'Kline',
    params: { symbol: row.symbol }
  })
}

// 计算费用
const handleCalculateFee = (row: any) => {
  ElMessage.info(`计算 ${row.symbol} 交易费用功能开发中`)
  // TODO: 打开费用计算器
}

// 行点击
const handleRowClick = (row: any) => {
  handleViewDetail(row)
}

// 分页大小变化
const handleSizeChange = () => {
  loadSymbolList()
}

// 页码变化
const handleCurrentChange = () => {
  loadSymbolList()
}

// 获取类型颜色
const getTypeColor = (type: string) => {
  const colorMap: Record<string, string> = {
    stock: '',
    futures: 'warning',
    fund: 'success',
    index: 'danger'
  }
  return colorMap[type] || ''
}

// 获取类型名称
const getTypeName = (type: string) => {
  const nameMap: Record<string, string> = {
    stock: '股票',
    futures: '期货',
    fund: '基金',
    index: '指数'
  }
  return nameMap[type] || type
}

onMounted(() => {
  loadSymbolList()
  loadStats()
})
</script>

<style scoped lang="scss">
.market-container {
  padding: 20px;
}

.search-card {
  margin-bottom: 20px;
}

.stats-row {
  margin-bottom: 20px;
}

.stat-item {
  text-align: center;
  
  .stat-label {
    font-size: 14px;
    color: #909399;
    margin-bottom: 8px;
  }
  
  .stat-value {
    font-size: 28px;
    font-weight: bold;
    color: #409EFF;
  }
}

.table-card {
  .card-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
  }
}

.pagination {
  margin-top: 20px;
  display: flex;
  justify-content: flex-end;
}
</style>
