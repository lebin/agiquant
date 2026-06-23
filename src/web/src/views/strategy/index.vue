<!-- File: src/web/src/views/strategy/index.vue -->

<template>
  <div class="strategy-container">
    <!-- 策略统计卡片 -->
    <el-row :gutter="20" class="stats-row">
      <el-col :xs="24" :sm="12" :md="6">
        <el-card shadow="hover">
          <div class="stat-item">
            <div class="stat-label">策略总数</div>
            <div class="stat-value">{{ strategyStats.total }}</div>
          </div>
        </el-card>
      </el-col>
      <el-col :xs="24" :sm="12" :md="6">
        <el-card shadow="hover">
          <div class="stat-item">
            <div class="stat-label">运行中</div>
            <div class="stat-value success">{{ strategyStats.running }}</div>
          </div>
        </el-card>
      </el-col>
      <el-col :xs="24" :sm="12" :md="6">
        <el-card shadow="hover">
          <div class="stat-item">
            <div class="stat-label">已停止</div>
            <div class="stat-value danger">{{ strategyStats.stopped }}</div>
          </div>
        </el-card>
      </el-col>
      <el-col :xs="24" :sm="12" :md="6">
        <el-card shadow="hover">
          <div class="stat-item">
            <div class="stat-label">今日信号</div>
            <div class="stat-value primary">{{ strategyStats.today_signals }}</div>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <!-- 筛选和操作栏 -->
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
          <el-button type="primary" @click="handleSearch">
            <el-icon><Search /></el-icon>
            搜索
          </el-button>
          <el-button @click="handleReset">重置</el-button>
          <el-button type="success" @click="handleRefresh">
            <el-icon><Refresh /></el-icon>
            刷新
          </el-button>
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

      <el-table
        v-loading="loading"
        :data="strategyList"
        stripe
        style="width: 100%"
        @row-click="handleRowClick"
      >
        <el-table-column prop="id" label="ID" width="80" />
        <el-table-column prop="name" label="策略名称" min-width="200" fixed>
          <template #default="{ row }">
            <div class="strategy-name">
              <el-tag :type="getCategoryColor(row.category)" size="small">
                {{ getCategoryName(row.category) }}
              </el-tag>
              <span>{{ row.name }}</span>
            </div>
          </template>
        </el-table-column>
        <el-table-column prop="description" label="策略描述" min-width="250" show-overflow-tooltip />
        <el-table-column prop="status" label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="getStatusType(row.status)">
              {{ getStatusText(row.status) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="mode" label="模式" width="100">
          <template #default="{ row }">
            <el-tag size="small">{{ row.mode === 'live' ? '实盘' : '模拟' }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="signal_count" label="今日信号" width="100" align="right" />
        <el-table-column prop="win_rate" label="胜率" width="100" align="right">
          <template #default="{ row }">
            {{ row.win_rate ? (row.win_rate * 100).toFixed(1) + '%' : '-' }}
          </template>
        </el-table-column>
        <el-table-column prop="total_return" label="总收益" width="120" align="right">
          <template #default="{ row }">
            <span v-if="row.total_return" :class="row.total_return >= 0 ? 'text-success' : 'text-danger'">
              {{ (row.total_return * 100).toFixed(2) }}%
            </span>
            <span v-else>-</span>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="280" fixed="right">
          <template #default="{ row }">
            <el-button 
              v-if="row.status !== 'running'" 
              link 
              type="success" 
              size="small" 
              @click.stop="handleStart(row)"
            >
              启动
            </el-button>
            <el-button 
              v-if="row.status === 'running'" 
              link 
              type="warning" 
              size="small" 
              @click.stop="handleStop(row)"
            >
              停止
            </el-button>
            <el-button link type="primary" size="small" @click.stop="handleBacktest(row)">
              回测
            </el-button>
            <el-button link type="info" size="small" @click.stop="handleViewDetail(row)">
              详情
            </el-button>
          </template>
        </el-table-column>
      </el-table>

      <el-pagination
        v-model:current-page="currentPage"
        v-model:page-size="pageSize"
        :total="total"
        :page-sizes="[10, 20, 50]"
        layout="total, sizes, prev, pager, next, jumper"
        @size-change="handleSizeChange"
        @current-change="handleCurrentChange"
        class="pagination"
      />
    </el-card>

    <!-- 策略详情对话框 -->
    <el-dialog v-model="detailDialogVisible" title="策略详情" width="800px">
      <el-descriptions :column="2" border v-if="currentStrategy">
        <el-descriptions-item label="策略ID">{{ currentStrategy.id }}</el-descriptions-item>
        <el-descriptions-item label="策略名称">{{ currentStrategy.name }}</el-descriptions-item>
        <el-descriptions-item label="策略类型">{{ getCategoryName(currentStrategy.category) }}</el-descriptions-item>
        <el-descriptions-item label="运行状态">{{ getStatusText(currentStrategy.status) }}</el-descriptions-item>
        <el-descriptions-item label="运行模式">{{ currentStrategy.mode === 'live' ? '实盘' : '模拟' }}</el-descriptions-item>
        <el-descriptions-item label="创建时间">{{ currentStrategy.created_at }}</el-descriptions-item>
        <el-descriptions-item label="最后更新">{{ currentStrategy.updated_at }}</el-descriptions-item>
        <el-descriptions-item label="总信号数">{{ currentStrategy.signal_count }}</el-descriptions-item>
        <el-descriptions-item label="胜率">{{ currentStrategy.win_rate ? (currentStrategy.win_rate * 100).toFixed(2) + '%' : '-' }}</el-descriptions-item>
        <el-descriptions-item label="总收益">
          <span :class="currentStrategy.total_return >= 0 ? 'text-success' : 'text-danger'">
            {{ currentStrategy.total_return ? (currentStrategy.total_return * 100).toFixed(2) + '%' : '-' }}
          </span>
        </el-descriptions-item>
        <el-descriptions-item label="最大回撤">{{ currentStrategy.max_drawdown ? (currentStrategy.max_drawdown * 100).toFixed(2) + '%' : '-' }}</el-descriptions-item>
        <el-descriptions-item label="夏普比率">{{ currentStrategy.sharpe_ratio || '-' }}</el-descriptions-item>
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

// 筛选表单
const filterForm = reactive({
  category: '',
  status: ''
})

// 策略统计
const strategyStats = ref({
  total: 20,
  running: 0,
  stopped: 0,
  today_signals: 0
})

// 表格数据
const loading = ref(false)
const strategyList = ref<any[]>([])
const total = ref(0)
const currentPage = ref(1)
const pageSize = ref(20)

// 详情对话框
const detailDialogVisible = ref(false)
const currentStrategy = ref<any>(null)

// 20个江恩策略定义
const gannStrategies = [
  { id: 1, name: 'TrendFollowStrategy', category: 'trend', description: '趋势跟随策略 - 当20日均线>50日均线且ADX>25时入场' },
  { id: 2, name: 'TrendReversalStrategy', category: 'trend', description: '趋势反转策略 - 均线交叉时平多反手做空' },
  { id: 3, name: 'SingleBottomStrategy', category: 'pattern', description: '单底买入策略 - 检测V形反转形成的单底形态' },
  { id: 4, name: 'DoubleBottomStrategy', category: 'pattern', description: '双底交易策略 - 检测双底形态突破颈线' },
  { id: 5, name: 'TripleBottomStrategy', category: 'pattern', description: '三底买入策略 - 检测三重底形态确认' },
  { id: 6, name: 'BreakoutStrategy', category: 'pattern', description: '突破策略 - 突破50根K线最高点或跌破最低点' },
  { id: 7, name: 'RDPTopStrategy', category: 'reversal', description: '顶部反转策略 - 检测顶部反转信号日' },
  { id: 8, name: 'RDPBottomStrategy', category: 'reversal', description: '底部反转策略 - 检测底部反转信号日' },
  { id: 9, name: 'ExhaustionGapStrategy', category: 'reversal', description: '衰竭缺口策略 - 检测衰竭缺口回补' },
  { id: 10, name: 'FiftyPercentRetracementStrategy', category: 'gann', description: '50%回调策略 - 价格回调到前一波动50%位置' },
  { id: 11, name: 'VolumeConfirmationStrategy', category: 'composite', description: '成交量确认策略 - 作为入场信号过滤条件' },
  { id: 12, name: 'GannTimeCycleStrategy', category: 'gann', description: '江恩时间周期策略 - 检测江恩时间周期节点' },
  { id: 13, name: 'GannAnglesStrategy', category: 'gann', description: '江恩角度线策略 - 检测价格触及江恩角度线' },
  { id: 14, name: 'PercentageRetracementStrategy', category: 'gann', description: '百分比买卖策略 - 50%/63%/100%回撤位' },
  { id: 15, name: 'ThreeWeekRuleStrategy', category: 'gann', description: '三星期规则策略 - 连续上涨/下跌3周' },
  { id: 16, name: 'FiveSevenPointStrategy', category: 'gann', description: '5/7点波动策略 - 回调/反弹5点或7点' },
  { id: 17, name: 'NewHighLowStrategy', category: 'composite', description: '新高/新低追市策略 - 创历史新高/新低' },
  { id: 18, name: 'SafestEntryStrategy', category: 'composite', description: '最安全买卖点策略 - 综合多维度确认' },
  { id: 19, name: 'FastMarketStrategy', category: 'composite', description: '快速市场价位策略 - 快速市场调整仓位' },
  { id: 20, name: 'ResonanceStrategy', category: 'composite', description: '共振策略 - 价格/时间/成交量/形态共振' }
]

// 加载策略列表
const loadStrategies = async () => {
  loading.value = true
  try {
    const res = await getStrategies({
      page: currentPage.value,
      page_size: pageSize.value,
      ...filterForm
    })
    
    // 如果后端没有返回数据，使用预定义的20个策略
    if (!res.data?.items || res.data.items.length === 0) {
      strategyList.value = gannStrategies.map(s => ({
        ...s,
        status: 'stopped',
        mode: 'simulation',
        signal_count: 0,
        win_rate: null,
        total_return: null,
        max_drawdown: null,
        sharpe_ratio: null,
        created_at: '-',
        updated_at: '-'
      }))
    } else {
      strategyList.value = res.data.items
    }
    
    total.value = res.data?.total || 20
    
    // 更新统计
    updateStats()
  } catch (error) {
    console.error('加载策略列表失败', error)
    // 使用预定义策略
    strategyList.value = gannStrategies.map(s => ({
      ...s,
      status: 'stopped',
      mode: 'simulation',
      signal_count: 0,
      win_rate: null,
      total_return: null
    }))
    total.value = 20
  } finally {
    loading.value = false
  }
}

// 更新统计数据
const updateStats = () => {
  strategyStats.value.running = strategyList.value.filter(s => s.status === 'running').length
  strategyStats.value.stopped = strategyList.value.filter(s => s.status === 'stopped').length
  strategyStats.value.today_signals = strategyList.value.reduce((sum, s) => sum + (s.signal_count || 0), 0)
}

// 搜索
const handleSearch = () => {
  currentPage.value = 1
  loadStrategies()
}

// 重置
const handleReset = () => {
  filterForm.category = ''
  filterForm.status = ''
  handleSearch()
}

// 刷新
const handleRefresh = () => {
  loadStrategies()
  ElMessage.success('刷新成功')
}

// 启动策略
const handleStart = async (row: any) => {
  try {
    await ElMessageBox.confirm(`确定要启动策略 "${row.name}" 吗？`, '提示', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning'
    })
    
    await startStrategy(row.id)
    ElMessage.success('策略启动成功')
    loadStrategies()
  } catch (error) {
    ElMessage.error('策略启动失败')
  }
}

// 停止策略
const handleStop = async (row: any) => {
  try {
    await ElMessageBox.confirm(`确定要停止策略 "${row.name}" 吗？`, '提示', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning'
    })
    
    await stopStrategy(row.id)
    ElMessage.success('策略已停止')
    loadStrategies()
  } catch (error) {
    ElMessage.error('策略停止失败')
  }
}

// 回测
const handleBacktest = (row: any) => {
  ElMessage.info(`准备对 ${row.name} 进行回测`)
  // TODO: 跳转到回测页面并预填策略信息
}

// 查看详情
const handleViewDetail = (row: any) => {
  currentStrategy.value = row
  detailDialogVisible.value = true
}

// 行点击
const handleRowClick = (row: any) => {
  handleViewDetail(row)
}

// 分页大小变化
const handleSizeChange = () => {
  loadStrategies()
}

// 页码变化
const handleCurrentChange = () => {
  loadStrategies()
}

// 获取分类颜色
const getCategoryColor = (category: string) => {
  const colorMap: Record<string, string> = {
    trend: '',
    pattern: 'success',
    reversal: 'warning',
    gann: 'danger',
    composite: 'info'
  }
  return colorMap[category] || ''
}

// 获取分类名称
const getCategoryName = (category: string) => {
  const nameMap: Record<string, string> = {
    trend: '趋势类',
    pattern: '形态类',
    reversal: '反转类',
    gann: '江恩类',
    composite: '综合类'
  }
  return nameMap[category] || category
}

// 获取状态类型
const getStatusType = (status: string) => {
  const typeMap: Record<string, string> = {
    running: 'success',
    stopped: 'info',
    paused: 'warning'
  }
  return typeMap[status] || ''
}

// 获取状态文本
const getStatusText = (status: string) => {
  const textMap: Record<string, string> = {
    running: '运行中',
    stopped: '已停止',
    paused: '暂停'
  }
  return textMap[status] || status
}

onMounted(() => {
  loadStrategies()
})
</script>

<style scoped lang="scss">
.strategy-container {
  padding: 20px;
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
    
    &.success {
      color: #67C23A;
    }
    
    &.danger {
      color: #F56C6C;
    }
    
    &.primary {
      color: #409EFF;
    }
  }
}

.filter-card {
  margin-bottom: 20px;
}

.table-card {
  .card-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
  }
}

.strategy-name {
  display: flex;
  align-items: center;
  gap: 8px;
}

.pagination {
  margin-top: 20px;
  display: flex;
  justify-content: flex-end;
}

.text-success {
  color: #67C23A;
}

.text-danger {
  color: #F56C6C;
}
</style>
