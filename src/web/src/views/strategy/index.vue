<!-- File: src/web/src/views/strategy/index.vue -->

<!--
  策略管理
  功能：
  1. 20个江恩策略列表
  2. 策略分类/状态筛选
  3. 策略启动/停止
  4. 策略详情查看
  5. 策略统计卡片
-->
<template>
  <div class="strategy-container">
    <!-- 统计卡片 -->
    <el-row :gutter="20" class="stats-row">
      <el-col :xs="24" :sm="12" :md="6" v-for="item in strategyStats" :key="item.title">
        <el-card shadow="hover">
          <div class="stat-item">
            <div class="stat-label">{{ item.title }}</div>
            <div class="stat-value" :class="item.class">{{ item.value }}</div>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <!-- 筛选 -->
    <el-card class="filter-card">
      <el-form :inline="true" :model="filterForm">
        <el-form-item label="策略类型">
          <el-select v-model="filterForm.category" placeholder="全部类型" clearable style="width: 150px">
            <el-option label="趋势类" value="trend" />
            <el-option label="形态类" value="pattern" />
            <el-option label="反转类" value="reversal" />
            <el-option label="江恩类" value="gann" />
            <el-option label="综合类" value="composite" />
          </el-select>
        </el-form-item>
        <el-form-item label="状态">
          <el-select v-model="filterForm.status" placeholder="全部状态" clearable style="width: 120px">
            <el-option label="运行中" value="running" />
            <el-option label="已停止" value="stopped" />
            <el-option label="暂停" value="paused" />
          </el-select>
        </el-form-item>
        <el-form-item>
          <el-button type="primary" @click="handleSearch"><el-icon><Search /></el-icon>搜索</el-button>
          <el-button @click="handleReset">重置</el-button>
          <el-button type="success" @click="handleRefresh"><el-icon><Refresh /></el-icon>刷新</el-button>
        </el-form-item>
      </el-form>
    </el-card>

    <!-- 策略列表 -->
    <el-card class="table-card">
      <template #header>
        <div class="card-header">
          <span>江恩策略列表（20个）</span>
          <el-tag type="info">基于交易规则白皮书</el-tag>
        </div>
      </template>

      <el-table v-loading="loading" :data="strategyList" stripe @row-click="handleRowClick">
        <el-table-column prop="id" label="ID" width="80" />
        <el-table-column prop="name" label="策略名称" min-width="200" fixed>
          <template #default="{ row }">
            <div class="strategy-name">
              <el-tag :type="getCategoryColor(row.category)" size="small">{{ getCategoryName(row.category) }}</el-tag>
              <span>{{ row.name }}</span>
            </div>
          </template>
        </el-table-column>
        <el-table-column prop="description" label="策略描述" min-width="250" show-overflow-tooltip />
        <el-table-column prop="status" label="状态" width="100">
          <template #default="{ row }"><el-tag :type="getStatusType(row.status)">{{ getStatusText(row.status) }}</el-tag></template>
        </el-table-column>
        <el-table-column prop="signal_count" label="今日信号" width="100" align="right" />
        <el-table-column prop="win_rate" label="胜率" width="100" align="right">
          <template #default="{ row }">{{ row.win_rate ? (row.win_rate * 100).toFixed(1) + '%' : '-' }}</template>
        </el-table-column>
        <el-table-column label="操作" width="280" fixed="right">
          <template #default="{ row }">
            <el-button v-if="row.status !== 'running'" link type="success" size="small" @click.stop="handleStart(row)">启动</el-button>
            <el-button v-if="row.status === 'running'" link type="warning" size="small" @click.stop="handleStop(row)">停止</el-button>
            <el-button link type="primary" size="small" @click.stop="handleBacktest(row)">回测</el-button>
            <el-button link type="info" size="small" @click.stop="handleViewDetail(row)">详情</el-button>
          </template>
        </el-table-column>
      </el-table>

      <el-pagination
        v-model:current-page="currentPage"
        v-model:page-size="pageSize"
        :total="total"
        :page-sizes="[10, 20, 50]"
        layout="total, sizes, prev, pager, next, jumper"
        @size-change="loadStrategies"
        @current-change="loadStrategies"
        class="pagination"
      />
    </el-card>

    <!-- 详情对话框 -->
    <el-dialog v-model="detailDialogVisible" title="策略详情" width="800px">
      <el-descriptions :column="2" border v-if="currentStrategy">
        <el-descriptions-item label="策略ID">{{ currentStrategy.id }}</el-descriptions-item>
        <el-descriptions-item label="策略名称">{{ currentStrategy.name }}</el-descriptions-item>
        <el-descriptions-item label="策略类型">{{ getCategoryName(currentStrategy.category) }}</el-descriptions-item>
        <el-descriptions-item label="运行状态">{{ getStatusText(currentStrategy.status) }}</el-descriptions-item>
        <el-descriptions-item label="创建时间">{{ currentStrategy.created_at }}</el-descriptions-item>
        <el-descriptions-item label="总信号数">{{ currentStrategy.signal_count }}</el-descriptions-item>
        <el-descriptions-item label="胜率">{{ currentStrategy.win_rate ? (currentStrategy.win_rate * 100).toFixed(2) + '%' : '-' }}</el-descriptions-item>
        <el-descriptions-item label="总收益">
          <span :class="currentStrategy.total_return >= 0 ? 'text-success' : 'text-danger'">
            {{ currentStrategy.total_return ? (currentStrategy.total_return * 100).toFixed(2) + '%' : '-' }}
          </span>
        </el-descriptions-item>
        <el-descriptions-item label="策略描述" :span="2">{{ currentStrategy.description }}</el-descriptions-item>
      </el-descriptions>
      <template #footer>
        <el-button @click="detailDialogVisible = false">关闭</el-button>
        <el-button type="primary" @click="handleBacktest(currentStrategy)">执行回测</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Search, Refresh } from '@element-plus/icons-vue'
import { getStrategies, startStrategy, stopStrategy } from '@/api/strategy'

const filterForm = reactive({ category: '', status: '' })
const loading = ref(false)
const strategyList = ref<any[]>([])
const total = ref(0)
const currentPage = ref(1)
const pageSize = ref(20)
const detailDialogVisible = ref(false)
const currentStrategy = ref<any>(null)

const strategyStats = ref([
  { title: '策略总数', value: 20, class: '' },
  { title: '运行中', value: 0, class: 'success' },
  { title: '已停止', value: 0, class: 'danger' },
  { title: '今日信号', value: 0, class: 'primary' }
])

const gannStrategies = [
  { id: 1, name: 'TrendFollowStrategy', category: 'trend', description: '趋势跟随策略' },
  { id: 2, name: 'TrendReversalStrategy', category: 'trend', description: '趋势反转策略' },
  { id: 3, name: 'SingleBottomStrategy', category: 'pattern', description: '单底买入策略' },
  { id: 4, name: 'DoubleBottomStrategy', category: 'pattern', description: '双底交易策略' },
  { id: 5, name: 'TripleBottomStrategy', category: 'pattern', description: '三底买入策略' },
  { id: 6, name: 'BreakoutStrategy', category: 'pattern', description: '突破策略' },
  { id: 7, name: 'RDPTopStrategy', category: 'reversal', description: '顶部反转策略' },
  { id: 8, name: 'RDPBottomStrategy', category: 'reversal', description: '底部反转策略' },
  { id: 9, name: 'ExhaustionGapStrategy', category: 'reversal', description: '衰竭缺口策略' },
  { id: 10, name: 'FiftyPercentRetracementStrategy', category: 'gann', description: '50%回调策略' },
  { id: 11, name: 'VolumeConfirmationStrategy', category: 'composite', description: '成交量确认策略' },
  { id: 12, name: 'GannTimeCycleStrategy', category: 'gann', description: '江恩时间周期策略' },
  { id: 13, name: 'GannAnglesStrategy', category: 'gann', description: '江恩角度线策略' },
  { id: 14, name: 'PercentageRetracementStrategy', category: 'gann', description: '百分比买卖策略' },
  { id: 15, name: 'ThreeWeekRuleStrategy', category: 'gann', description: '三星期规则策略' },
  { id: 16, name: 'FiveSevenPointStrategy', category: 'gann', description: '5/7点规则策略' },
  { id: 17, name: 'NewHighLowStrategy', category: 'composite', description: '新高/新低追市策略' },
  { id: 18, name: 'SafestEntryStrategy', category: 'composite', description: '最安全买卖点策略' },
  { id: 19, name: 'FastMarketStrategy', category: 'composite', description: '快速市场价位策略' },
  { id: 20, name: 'ResonanceStrategy', category: 'composite', description: '共振策略' }
]

const loadStrategies = async () => {
  loading.value = true
  try {
    const res = await getStrategies({ page: currentPage.value, page_size: pageSize.value, ...filterForm })
    if (!res.items || res.items.length === 0) {
      strategyList.value = gannStrategies.map(s => ({ ...s, status: 'stopped', signal_count: 0, win_rate: null, total_return: null }))
    } else {
      strategyList.value = res.items
    }
    total.value = res.total || 20
    updateStats()
  } catch (error) {
    strategyList.value = gannStrategies.map(s => ({ ...s, status: 'stopped', signal_count: 0, win_rate: null, total_return: null }))
    total.value = 20
  } finally { loading.value = false }
}

const updateStats = () => {
  strategyStats.value[1].value = strategyList.value.filter(s => s.status === 'running').length
  strategyStats.value[2].value = strategyList.value.filter(s => s.status === 'stopped').length
  strategyStats.value[3].value = strategyList.value.reduce((sum, s) => sum + (s.signal_count || 0), 0)
}

const handleSearch = () => { currentPage.value = 1; loadStrategies() }
const handleReset = () => { filterForm.category = ''; filterForm.status = ''; handleSearch() }
const handleRefresh = () => { loadStrategies(); ElMessage.success('刷新成功') }

const handleStart = async (row: any) => {
  try { await ElMessageBox.confirm(`确定要启动策略 "${row.name}" 吗？`, '提示') } catch { return }
  try { await startStrategy(row.id); ElMessage.success('策略启动成功'); loadStrategies() } catch { ElMessage.error('策略启动失败') }
}

const handleStop = async (row: any) => {
  try { await ElMessageBox.confirm(`确定要停止策略 "${row.name}" 吗？`, '提示') } catch { return }
  try { await stopStrategy(row.id); ElMessage.success('策略已停止'); loadStrategies() } catch { ElMessage.error('策略停止失败') }
}

const handleBacktest = (row: any) => ElMessage.info(`准备对 ${row.name} 进行回测`)
const handleViewDetail = (row: any) => { currentStrategy.value = row; detailDialogVisible.value = true }
const handleRowClick = (row: any) => handleViewDetail(row)

const getCategoryColor = (category: string) => ({ trend: '', pattern: 'success', reversal: 'warning', gann: 'danger', composite: 'info' }[category] || '')
const getCategoryName = (category: string) => ({ trend: '趋势类', pattern: '形态类', reversal: '反转类', gann: '江恩类', composite: '综合类' }[category] || category)
const getStatusType = (status: string) => ({ running: 'success', stopped: 'info', paused: 'warning' }[status] || '')
const getStatusText = (status: string) => ({ running: '运行中', stopped: '已停止', paused: '暂停' }[status] || status)

onMounted(() => loadStrategies())
</script>

<style scoped lang="scss">
.strategy-container { padding: 20px; }
.stats-row { margin-bottom: 20px; }
.stat-item { text-align: center;
  .stat-label { font-size: 14px; color: #909399; margin-bottom: 8px; }
  .stat-value { font-size: 28px; font-weight: bold; }
  .stat-value.success { color: #67C23A; }
  .stat-value.danger { color: #F56C6C; }
  .stat-value.primary { color: #409EFF; }
}
.filter-card { margin-bottom: 20px; }
.table-card .card-header { display: flex; justify-content: space-between; align-items: center; }
.strategy-name { display: flex; align-items: center; gap: 8px; }
.pagination { margin-top: 20px; display: flex; justify-content: flex-end; }
.text-success { color: #67C23A; }
.text-danger { color: #F56C6C; }
</style>