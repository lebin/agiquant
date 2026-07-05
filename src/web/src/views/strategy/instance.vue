<!--
  文件名: instance.vue
  相对路径: src/web/src/views/strategy/instance.vue
  功能: V9.5策略实例管理页面 - 创建向导(选择V9.5策略/配置计划参数)、编辑、启动/暂停
  开源协议: AGPL-3.0
  版权与作者: Copyright (c) 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
  创建日期: 2026-06-27
-->
<template>
  <div class="instance-page">
    <!-- 统计 -->
    <div class="stat-grid">
      <div class="stat-card success">
        <div class="stat-label">运行中</div>
        <div class="stat-value">{{ countByStatus.active }}</div>
      </div>
      <div class="stat-card info">
        <div class="stat-label">就绪</div>
        <div class="stat-value">{{ countByStatus.ready }}</div>
      </div>
      <div class="stat-card warning">
        <div class="stat-label">已暂停</div>
        <div class="stat-value">{{ countByStatus.paused }}</div>
      </div>
      <div class="stat-card">
        <div class="stat-label">总计</div>
        <div class="stat-value">{{ instances.length }}</div>
      </div>
    </div>

    <!-- 列表 -->
    <div class="page-card">
      <div class="page-card-header">
        <span class="page-card-title">策略实例</span>
        <div class="btn-group">
          <el-button type="primary" size="small" @click="openCreateWizard">创建实例</el-button>
          <el-button size="small" @click="loadInstances">
            <el-icon><Refresh /></el-icon> 刷新
          </el-button>
        </div>
      </div>

      <el-table :data="instances" v-loading="loading" stripe style="width: 100%">
        <el-table-column prop="name" label="名称" min-width="160">
          <template #default="{ row }">
            <span style="font-weight: 600; cursor: pointer; color: #409EFF" @click="viewDetail(row)">{{ row.name }}</span>
          </template>
        </el-table-column>
        <el-table-column label="类型" width="100">
          <template #default="{ row }">
            <el-tag size="small" effect="plain">{{ getScopeLabel(row.scope_mode) }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="strategy_name" label="关联策略" min-width="140" />
        <el-table-column label="执行模式" width="100">
          <template #default="{ row }">
            <el-tag :type="getModeTag(row.mode)" size="small" effect="plain">{{ getModeLabel(row.mode) }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="状态" width="90">
          <template #default="{ row }">
            <el-tag :type="getStatusTag(row.status)" size="small" effect="dark">
              {{ getStatusLabel(row.status) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="last_signal" label="最近信号" width="170">
          <template #default="{ row }">
            {{ row.last_signal || '--' }}
          </template>
        </el-table-column>
        <el-table-column label="权益" width="120">
          <template #default="{ row }">
            <span v-if="row.current_equity" :class="(row.pnl || 0) >= 0 ? 'price-up' : 'price-down'">
              {{ formatMoney(row.current_equity) }}
            </span>
            <span v-else style="color: #c0c4cc">--</span>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="280" fixed="right">
          <template #default="{ row }">
            <el-button v-if="row.status === 'active'" type="warning" size="small" @click="handleAction(row, 'pause')">暂停</el-button>
            <el-button v-if="row.status === 'paused'" type="success" size="small" @click="handleAction(row, 'start')">启动</el-button>
            <el-button v-if="row.status === 'ready'" type="success" size="small" @click="handleAction(row, 'start')">启动</el-button>
            <el-button size="small" @click="editInstance(row)">编辑</el-button>
            <el-button size="small" @click="quickBacktest(row)">快速回测</el-button>
            <el-button
              v-if="row.status !== 'active'"
              size="small"
              type="danger"
              @click="deleteInstance(row)"
            >删除</el-button>
          </template>
        </el-table-column>
      </el-table>
    </div>

    <!-- 创建向导对话框 -->
    <el-dialog v-model="wizardVisible" title="创建V9.5策略实例" width="650px" :close-on-click-modal="false">
      <el-steps :active="wizardStep" align-center finish-status="success" style="margin-bottom: 24px">
        <el-step title="基本信息" />
        <el-step title="投资范围" />
        <el-step title="确认创建" />
      </el-steps>

      <!-- Step 1: 基本信息 -->
      <el-form v-if="wizardStep === 0" :model="wizardForm" label-width="100px">
        <el-form-item label="实例名称" required>
          <el-input v-model="wizardForm.name" placeholder="输入实例名称" />
        </el-form-item>
        <el-form-item label="关联策略" required>
          <el-select v-model="wizardForm.strategy_id" placeholder="选择V9.5策略" style="width: 100%" filterable>
            <el-option-group label="做多规则">
              <el-option v-for="s in longStrategies" :key="s.id" :label="`${s.name}`" :value="s.id" />
            </el-option-group>
            <el-option-group label="做空规则">
              <el-option v-for="s in shortStrategies" :key="s.id" :label="`${s.name}`" :value="s.id" />
            </el-option-group>
            <el-option-group label="辅助策略">
              <el-option v-for="s in auxStrategies" :key="s.id" :label="`${s.name}`" :value="s.id" />
            </el-option-group>
          </el-select>
        </el-form-item>
        <el-form-item label="执行模式" required>
          <el-radio-group v-model="wizardForm.mode">
            <el-radio value="backtest">回测</el-radio>
            <el-radio value="simulation">仿真</el-radio>
            <el-radio value="live">实盘</el-radio>
          </el-radio-group>
        </el-form-item>
        <el-form-item label="初始资金">
          <el-input-number v-model="wizardForm.initial_capital" :min="10000" :step="10000" :precision="0" style="width: 200px" />
          <span style="margin-left: 8px; color: #909399">元</span>
        </el-form-item>
        <el-form-item label="描述">
          <el-input v-model="wizardForm.description" type="textarea" :rows="2" placeholder="可选描述" />
        </el-form-item>
      </el-form>

      <!-- Step 2: 投资范围 -->
      <div v-if="wizardStep === 1">
        <el-radio-group v-model="wizardForm.scope_mode" style="margin-bottom: 20px">
          <el-radio-button value="single">单标的</el-radio-button>
          <el-radio-button value="pool">指定池</el-radio-button>
          <el-radio-button value="dynamic">动态筛选</el-radio-button>
        </el-radio-group>

        <!-- 单标的 -->
        <div v-if="wizardForm.scope_mode === 'single'">
          <el-form label-width="80px">
            <el-form-item label="品种代码">
              <el-input v-model="wizardForm.single_symbol" placeholder="如: 000001.SZ, rb888, IF2609" />
            </el-form-item>
          </el-form>
        </div>

        <!-- 指定池 -->
        <div v-if="wizardForm.scope_mode === 'pool'">
          <el-form label-width="80px">
            <el-form-item label="代码列表">
              <el-input v-model="wizardForm.pool_symbols" type="textarea" :rows="5" placeholder="每行一个代码，如:&#10;000001.SZ&#10;000002.SZ&#10;600000.SH" />
              <div style="margin-top: 4px; font-size: 12px; color: #909399">
                已输入 <b>{{ wizardForm.pool_symbols.split('\n').filter(Boolean).length }}</b> 个品种
              </div>
            </el-form-item>
          </el-form>
        </div>

        <!-- 动态筛选 -->
        <div v-if="wizardForm.scope_mode === 'dynamic'">
          <el-form label-width="100px">
            <el-form-item label="筛选逻辑">
              <el-input v-model="wizardForm.filter_expr" placeholder="如: rank(volume, 10) > 0.5" />
            </el-form-item>
            <el-form-item label="筛选范围">
              <el-select v-model="wizardForm.filter_markets" multiple placeholder="选择板块" style="width: 100%">
                <el-option label="沪深300" value="hs300" />
                <el-option label="中证500" value="zz500" />
                <el-option label="中证1000" value="zz1000" />
                <el-option label="创业板" value="cyb" />
                <el-option label="全A股" value="all_a" />
              </el-select>
            </el-form-item>
            <el-form-item label="筛选频率">
              <el-radio-group v-model="wizardForm.filter_freq">
                <el-radio value="daily">日</el-radio>
                <el-radio value="weekly">周</el-radio>
              </el-radio-group>
            </el-form-item>
            <el-form-item label="最大持仓数">
              <el-input-number v-model="wizardForm.max_positions" :min="1" :max="100" />
            </el-form-item>
          </el-form>
        </div>
      </div>

      <!-- Step 3: 确认 -->
      <div v-if="wizardStep === 2">
        <el-descriptions :column="1" border>
          <el-descriptions-item label="实例名称">{{ wizardForm.name || '--' }}</el-descriptions-item>
          <el-descriptions-item label="关联策略">{{ getStrategyName(wizardForm.strategy_id) }}</el-descriptions-item>
          <el-descriptions-item label="执行模式">{{ getModeLabel(wizardForm.mode) }}</el-descriptions-item>
          <el-descriptions-item label="初始资金">{{ formatMoney(wizardForm.initial_capital) }}</el-descriptions-item>
          <el-descriptions-item label="投资范围模式">{{ getScopeLabel(wizardForm.scope_mode) }}</el-descriptions-item>
          <el-descriptions-item v-if="wizardForm.scope_mode === 'single'" label="标的">{{ wizardForm.single_symbol || '--' }}</el-descriptions-item>
          <el-descriptions-item v-if="wizardForm.scope_mode === 'pool'" label="品种数量">{{ wizardForm.pool_symbols.split('\n').filter(Boolean).length }} 个</el-descriptions-item>
          <el-descriptions-item v-if="wizardForm.scope_mode === 'dynamic'" label="最大持仓">{{ wizardForm.max_positions }} 个</el-descriptions-item>
        </el-descriptions>
      </div>

      <template #footer>
        <el-button @click="wizardVisible = false">取消</el-button>
        <el-button v-if="wizardStep > 0" @click="wizardStep--">上一步</el-button>
        <el-button v-if="wizardStep < 2" type="primary" @click="wizardStep++">下一步</el-button>
        <el-button v-if="wizardStep === 2" type="primary" @click="confirmCreate">完成</el-button>
      </template>
    </el-dialog>

    <!-- 编辑对话框 -->
    <el-dialog v-model="editVisible" title="编辑策略实例" width="500px">
      <el-form :model="editForm" label-width="100px" v-if="editForm.instance">
        <el-form-item label="名称">
          <el-input v-model="editForm.instance.name" />
        </el-form-item>
        <el-form-item label="描述">
          <el-input v-model="editForm.instance.description" type="textarea" :rows="3" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="editVisible = false">取消</el-button>
        <el-button type="primary" @click="saveEdit">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Refresh } from '@element-plus/icons-vue'
import { getInstanceList, createInstance, updateInstance, deleteInstance as deleteInstanceApi, getStrategyList, strategyAction } from '../../api'

const loading = ref(false)
const instances = ref([])
const wizardVisible = ref(false)
const wizardStep = ref(0)
const editVisible = ref(false)
const strategies = ref([])

// V9.5策略分类
const v95Strategies = [
  // 做多规则
  { id: 'gann_long_rule1', name: '规则1: 支撑买入', category: 'long' },
  { id: 'gann_long_rule2', name: '规则2: 趋势确认', category: 'long' },
  { id: 'gann_long_rule3', name: '规则3: 突破回调', category: 'long' },
  { id: 'gann_long_rule6', name: '规则6: 脱缰野马', category: 'long' },
  { id: 'gann_long_rule7', name: '规则7: 50%回撤', category: 'long' },
  { id: 'gann_long_rule8', name: '规则8: 双底买入', category: 'long' },
  { id: 'gann_long_rule9', name: '规则9: 衰竭缺口', category: 'long' },
  // 做空规则
  { id: 'gann_short_rule1', name: '规则1: 阻力卖出', category: 'short' },
  { id: 'gann_short_rule2', name: '规则2: 趋势确认', category: 'short' },
  { id: 'gann_short_rule6', name: '规则6: 突破追空', category: 'short' },
  { id: 'gann_short_rule10', name: '规则10: 涨停反转', category: 'short' },
  // 辅助策略
  { id: 'volume_strategy', name: '成交量确认', category: 'aux' },
  { id: 'market_strength', name: '市场强弱4阶段', category: 'aux' },
  { id: 'auto_optimizer', name: '自动参数优化', category: 'aux' },
  { id: 'market_adaptation', name: '市场自适应', category: 'aux' },
]

const longStrategies = v95Strategies.filter(s => s.category === 'long')
const shortStrategies = v95Strategies.filter(s => s.category === 'short')
const auxStrategies = v95Strategies.filter(s => s.category === 'aux')

const wizardForm = reactive({
  name: '',
  strategy_id: null,
  description: '',
  mode: 'simulation',
  initial_capital: 100000,
  scope_mode: 'single',
  single_symbol: '',
  pool_symbols: '',
  filter_expr: '',
  filter_markets: [],
  filter_freq: 'daily',
  max_positions: 10
})

const editForm = reactive({ instance: null })

const countByStatus = computed(() => {
  const all = instances.value
  return {
    active: all.filter(i => i.status === 'active').length,
    ready: all.filter(i => i.status === 'ready').length,
    paused: all.filter(i => i.status === 'paused').length
  }
})

const loadInstances = async () => {
  loading.value = true
  try {
    const res = await getInstanceList({ page: 1, page_size: 100 })
    instances.value = res.data?.items || []
  } catch (e) {
    console.error(e)
    instances.value = []
  } finally {
    loading.value = false
  }
}

const loadStrategies = async () => {
  try {
    const res = await getStrategyList({ page: 1, page_size: 100 })
    const items = res.data?.items || res.data?.strategies || []
    strategies.value = items.map(s => ({
      id: s.id || s.strategy_id,
      name: s.name,
      version: s.version || '1.0'
    }))
  } catch { strategies.value = [] }
}

const openCreateWizard = () => {
  wizardStep.value = 0
  wizardForm.name = ''
  wizardForm.strategy_id = null
  wizardForm.description = ''
  wizardForm.mode = 'simulation'
  wizardForm.initial_capital = 100000
  wizardForm.scope_mode = 'single'
  wizardForm.single_symbol = ''
  wizardForm.pool_symbols = ''
  wizardForm.filter_expr = ''
  wizardForm.filter_markets = []
  wizardForm.filter_freq = 'daily'
  wizardForm.max_positions = 10
  wizardVisible.value = true
}

const confirmCreate = async () => {
  if (!wizardForm.name || !wizardForm.strategy_id) {
    ElMessage.warning('请填写实例名称和关联策略')
    wizardStep.value = 0
    return
  }
  try {
    await createInstance({
      name: wizardForm.name,
      strategy_id: wizardForm.strategy_id,
      strategy_name: getStrategyName(wizardForm.strategy_id),
      scope_mode: wizardForm.scope_mode,
      mode: wizardForm.mode,
      initial_capital: wizardForm.initial_capital,
      description: wizardForm.description
    })
    wizardVisible.value = false
    ElMessage.success('策略实例创建成功')
    loadInstances()
  } catch (e) {
    ElMessage.error('创建失败: ' + (e.message || e))
  }
}

const editInstance = (row) => {
  editForm.instance = { ...row }
  editVisible.value = true
}

const saveEdit = async () => {
  try {
    await updateInstance(editForm.instance.id, {
      name: editForm.instance.name,
      description: editForm.instance.description
    })
    editVisible.value = false
    ElMessage.success('保存成功')
    loadInstances()
  } catch (e) {
    ElMessage.error('保存失败: ' + (e.message || e))
  }
}

const handleAction = async (row, action) => {
  try {
    await strategyAction(row.id || row.strategy_id, action)
    ElMessage.success(`策略${action === 'start' ? '启动' : '暂停'}成功`)
    loadInstances()
  } catch (e) {
    ElMessage.error('操作失败')
  }
}

const quickBacktest = (row) => {
  ElMessage.info(`正在对 "${row.name}" 进行快速回测...`)
}

const viewDetail = (row) => {
  ElMessage.info(`查看 "${row.name}" 详情`)
}

const deleteInstance = async (row) => {
  try {
    await ElMessageBox.confirm(`确认删除策略实例 "${row.name}"?`, '删除确认', { type: 'warning' })
    await deleteInstanceApi(row.id)
    ElMessage.success('已删除')
    loadInstances()
  } catch (e) {
    if (e !== 'cancel') ElMessage.error('操作失败: ' + (e.message || e))
  }
}

const getStrategyName = (id) => {
  // 先在V9.5策略列表中查找
  const v95 = v95Strategies.find(s => s.id === id)
  if (v95) return v95.name
  // 再在API返回的策略列表中查找
  return strategies.value.find(s => s.id === id)?.name || id || '--'
}

const getScopeLabel = (mode) => {
  const map = { single: '单标的', pool: '指定池', dynamic: '动态筛选' }
  return map[mode] || mode
}

const getModeLabel = (mode) => {
  const map = { backtest: '回测', simulation: '仿真', live: '实盘' }
  return map[mode] || mode
}

const getModeTag = (mode) => {
  const map = { backtest: 'info', simulation: '', live: 'success' }
  return map[mode] || 'info'
}

const getStatusTag = (status) => {
  const map = { draft: 'info', ready: '', active: 'success', running: 'success', paused: 'warning', error: 'danger' }
  return map[status] || 'info'
}

const getStatusLabel = (status) => {
  const map = { draft: '草稿', ready: '就绪', active: '运行中', running: '运行中', paused: '已暂停', error: '异常' }
  return map[status] || status
}

const formatMoney = (val) => {
  if (val == null || isNaN(val)) return '--'
  return `${Number(val).toLocaleString()}`
}

onMounted(() => {
  loadInstances()
})
</script>

<style scoped>
.instance-page {
  animation: fadeIn 0.3s ease;
}
@keyframes fadeIn { from { opacity: 0; transform: translateY(10px); } to { opacity: 1; transform: translateY(0); } }
</style>
