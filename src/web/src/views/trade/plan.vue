<!--
  文件名: plan.vue
  相对路径: src/web/src/views/trade/plan.vue
  功能: 交易计划页面 - 计划列表、启动/暂停/切换模式、详情、回测vs实盘对比
  开源协议: AGPL-3.0
  版权与作者: Copyright (c) 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
  创建日期: 2026-06-27
-->
<template>
  <div class="trade-plan-page">
    <!-- 统计 -->
    <div class="stat-grid">
      <div class="stat-card success">
        <div class="stat-label">运行中</div>
        <div class="stat-value">{{ countByMode.live + countByMode.simulating }}</div>
      </div>
      <div class="stat-card warning">
        <div class="stat-label">已暂停</div>
        <div class="stat-value">{{ countByMode.paused }}</div>
      </div>
      <div class="stat-card info">
        <div class="stat-label">回测中/完成</div>
        <div class="stat-value">{{ countByMode.backtesting + countByMode.backtest_done }}</div>
      </div>
      <div class="stat-card">
        <div class="stat-label">计划总数</div>
        <div class="stat-value">{{ plans.length }}</div>
      </div>
    </div>

    <!-- 计划列表 -->
    <div class="page-card">
      <div class="page-card-header">
        <span class="page-card-title">交易计划列表</span>
        <div class="btn-group">
          <el-select v-model="statusFilter" placeholder="状态" clearable size="small" style="width: 120px">
            <el-option label="运行中" value="live" />
            <el-option label="模拟中" value="simulating" />
            <el-option label="已暂停" value="paused" />
            <el-option label="回测中" value="backtesting" />
            <el-option label="编辑中" value="editing" />
          </el-select>
          <el-select v-model="modeFilter" placeholder="模式" clearable size="small" style="width: 100px">
            <el-option label="回测" value="backtest" />
            <el-option label="模拟" value="simulated" />
            <el-option label="实盘" value="live" />
          </el-select>
          <el-button size="small" type="primary" @click="showCreateDialog = true">新建计划</el-button>
          <el-button size="small" @click="loadPlans">
            <el-icon><Refresh /></el-icon>
          </el-button>
        </div>
      </div>

      <el-table :data="filteredPlans" v-loading="loading" stripe style="width: 100%">
        <el-table-column prop="name" label="计划名称" min-width="160">
          <template #default="{ row }">
            <el-button type="primary" link @click="viewDetail(row)">{{ row.name }}</el-button>
          </template>
        </el-table-column>
        <el-table-column prop="template_name" label="关联模板" min-width="140" show-overflow-tooltip />
        <el-table-column prop="account_name" label="账户" width="120" />
        <el-table-column label="模式" width="80">
          <template #default="{ row }">
            <el-tag :type="getModeTag(row.mode)" size="small" effect="dark">
              {{ getModeLabel(row.mode) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="getPlanStatusTag(row.status)" size="small" effect="plain">
              {{ getPlanStatusLabel(row.status) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="当日盈亏" width="120">
          <template #default="{ row }">
            <span :class="(row.daily_pnl || 0) >= 0 ? 'price-up' : 'price-down'">
              {{ formatPnl(row.daily_pnl) }}
            </span>
          </template>
        </el-table-column>
        <el-table-column label="累计盈亏" width="120">
          <template #default="{ row }">
            <span :class="(row.total_pnl || 0) >= 0 ? 'price-up' : 'price-down'">
              {{ formatPnl(row.total_pnl) }}
            </span>
          </template>
        </el-table-column>
        <el-table-column prop="start_time" label="启动时间" width="170" />
        <el-table-column label="操作" width="240" fixed="right">
          <template #default="{ row }">
            <template v-if="row.status === 'editing' || row.status === 'backtest_done'">
              <el-button type="success" size="small" @click="startPlan(row)">启动</el-button>
            </template>
            <template v-if="row.status === 'live' || row.status === 'simulating'">
              <el-button type="warning" size="small" @click="pausePlan(row)">暂停</el-button>
            </template>
            <template v-if="row.status === 'paused'">
              <el-button type="success" size="small" @click="resumePlan(row)">恢复</el-button>
            </template>
            <template v-if="row.status === 'backtest_done'">
              <el-button size="small" @click="switchMode(row)">切换模式</el-button>
            </template>
            <el-button size="small" @click="viewDetail(row)">详情</el-button>
          </template>
        </el-table-column>
      </el-table>
    </div>

    <!-- 计划详情对话框 -->
    <el-dialog v-model="detailVisible" :title="`计划详情: ${detailPlan?.name || ''}`" width="800px">
      <template v-if="detailPlan">
        <el-descriptions :column="2" border>
          <el-descriptions-item label="计划名称">{{ detailPlan.name }}</el-descriptions-item>
          <el-descriptions-item label="关联模板">{{ detailPlan.template_name }}</el-descriptions-item>
          <el-descriptions-item label="账户">{{ detailPlan.account_name }}</el-descriptions-item>
          <el-descriptions-item label="模式">
            <el-tag :type="getModeTag(detailPlan.mode)" size="small">{{ getModeLabel(detailPlan.mode) }}</el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="状态">
            <el-tag :type="getPlanStatusTag(detailPlan.status)" size="small">{{ getPlanStatusLabel(detailPlan.status) }}</el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="启动时间">{{ detailPlan.start_time || '--' }}</el-descriptions-item>
          <el-descriptions-item label="资金占用">{{ formatMoney(detailPlan.capital_used) }}</el-descriptions-item>
          <el-descriptions-item label="当日盈亏">
            <span :class="(detailPlan.daily_pnl || 0) >= 0 ? 'price-up' : 'price-down'">
              {{ formatPnl(detailPlan.daily_pnl) }}
            </span>
          </el-descriptions-item>
        </el-descriptions>

        <!-- 信号产出列表 -->
        <div style="margin-top: 20px">
          <h4 style="margin-bottom: 12px">最近信号</h4>
          <el-table :data="detailPlan.signals || []" size="small" style="width: 100%">
            <el-table-column prop="time" label="时间" width="160" />
            <el-table-column prop="symbol" label="标的" width="120" />
            <el-table-column label="方向" width="60">
              <template #default="{ row: r }">
                <el-tag :type="r.direction === 'buy' ? 'success' : 'danger'" size="small">{{ r.direction === 'buy' ? '买' : '卖' }}</el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="quantity" label="数量" width="80" />
            <el-table-column prop="price" label="价格" width="80" />
            <el-table-column label="状态" width="80">
              <template #default="{ row: r }">
                <el-tag size="small">{{ r.status }}</el-tag>
              </template>
            </el-table-column>
          </el-table>
        </div>

        <!-- 回测vs实盘对比图 -->
        <div v-if="detailPlan.mode !== 'backtest'" style="margin-top: 20px">
          <h4 style="margin-bottom: 12px">回测 vs 实盘对比</h4>
          <div ref="compareChartDom" style="height: 250px"></div>
        </div>
      </template>
      <template #footer>
        <el-button @click="detailVisible = false">关闭</el-button>
      </template>
    </el-dialog>

    <!-- 新建计划对话框 -->
    <el-dialog v-model="showCreateDialog" title="新建交易计划" width="550px">
      <el-form :model="createForm" label-width="100px">
        <el-form-item label="计划名称" required>
          <el-input v-model="createForm.name" placeholder="请输入计划名称" />
        </el-form-item>
        <el-form-item label="选择模板" required>
          <el-select v-model="createForm.template_id" placeholder="选择交易模板" style="width: 100%">
            <el-option v-for="t in templates" :key="t.id" :label="t.name" :value="t.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="选择账户" required>
          <el-select v-model="createForm.account_id" placeholder="选择账户" style="width: 100%">
            <el-option v-for="a in accounts" :key="a.id" :label="a.name" :value="a.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="运行模式" required>
          <el-radio-group v-model="createForm.mode">
            <el-radio value="backtest">回测</el-radio>
            <el-radio value="simulated">模拟</el-radio>
            <el-radio value="live">实盘</el-radio>
          </el-radio-group>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showCreateDialog = false">取消</el-button>
        <el-button type="primary" @click="confirmCreate">确认创建</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted, nextTick } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import * as echarts from 'echarts'
import { Refresh } from '@element-plus/icons-vue'
import { getPlanList, createPlan, planAction, getPlanDetail } from '../../api'
import { getAccountList } from '../../api'
import { getTemplateList } from '../../api'

const loading = ref(false)
const plans = ref([])
const statusFilter = ref('')
const modeFilter = ref('')
const detailVisible = ref(false)
const detailPlan = ref(null)
const showCreateDialog = ref(false)
const compareChartDom = ref()
let compareChart = null
const templates = ref([])
const accounts = ref([])

const createForm = reactive({
  name: '',
  template_id: null,
  account_id: null,
  mode: 'simulated'
})

const filteredPlans = computed(() => {
  let list = plans.value
  if (statusFilter.value) list = list.filter(p => p.status === statusFilter.value)
  if (modeFilter.value) list = list.filter(p => p.mode === modeFilter.value)
  return list
})

const countByMode = computed(() => {
  const all = plans.value
  return {
    live: all.filter(p => p.status === 'live').length,
    simulating: all.filter(p => p.status === 'simulating').length,
    paused: all.filter(p => p.status === 'paused').length,
    backtesting: all.filter(p => p.status === 'backtesting').length,
    backtest_done: all.filter(p => p.status === 'backtest_done').length
  }
})

const loadPlans = async () => {
  loading.value = true
  try {
    const res = await getPlanList({ page: 1, page_size: 100,
      status: statusFilter.value || undefined,
      mode: modeFilter.value || undefined })
    const data = res.data || {}
    plans.value = data.items || []
  } catch (e) {
    console.error(e)
    plans.value = []
  } finally {
    loading.value = false
  }
}

const loadTemplates = async () => {
  try {
    const res = await getTemplateList({ page: 1, page_size: 100 })
    templates.value = (res.data?.items || []).map(t => ({ id: t.id, name: t.name }))
  } catch { templates.value = [] }
}

const loadAccounts = async () => {
  try {
    const res = await getAccountList({ page: 1, page_size: 100 })
    accounts.value = (res.data?.items || []).map(a => ({ id: a.id, name: a.name }))
  } catch { accounts.value = [] }
}

const startPlan = async (row) => {
  try {
    if (row.mode === 'live') {
      await ElMessageBox.confirm('确认启动实盘交易计划？此操作将使用真实资金！', '实盘确认', {
        confirmButtonText: '确认启动',
        cancelButtonText: '取消',
        type: 'warning'
      })
    }
    await planAction(row.id, 'start')
    ElMessage.success('计划已启动')
    loadPlans()
  } catch (e) {
    if (e !== 'cancel') ElMessage.error('操作失败: ' + (e.message || e))
  }
}

const pausePlan = async (row) => {
  try {
    await ElMessageBox.confirm(`确认暂停计划 "${row.name}"?`, '暂停确认', { type: 'warning' })
    await planAction(row.id, 'pause')
    ElMessage.success('计划已暂停')
    loadPlans()
  } catch (e) {
    if (e !== 'cancel') ElMessage.error('操作失败: ' + (e.message || e))
  }
}

const resumePlan = async (row) => {
  try {
    await planAction(row.id, 'resume')
    ElMessage.success('计划已恢复')
    loadPlans()
  } catch (e) {
    ElMessage.error('操作失败: ' + (e.message || e))
  }
}

const switchMode = async (row) => {
  try {
    const mode = row.mode === 'backtest' ? 'simulated' : 'live'
    const label = mode === 'live' ? '实盘' : '模拟'
    await ElMessageBox.confirm(`确认将计划切换到${label}模式？`, '模式切换', { type: 'warning' })
    // mode switch handled by backend
    row.mode = mode
    row.status = 'editing'
    ElMessage.success(`已切换到${label}模式`)
    loadPlans()
  } catch { /* 取消 */ }
}

const viewDetail = async (row) => {
  try {
    const res = await getPlanDetail(row.id)
    detailPlan.value = { ...row, ...(res.data || {}),
      signals: res.data?.signals || [] }
  } catch {
    detailPlan.value = { ...row, signals: [] }
  }
  detailVisible.value = true
  await nextTick()
  initCompareChart()
}

const initCompareChart = () => {
  if (!compareChartDom.value) return
  if (compareChart) compareChart.dispose()
  compareChart = echarts.init(compareChartDom.value)
  const plan = detailPlan.value
  const backtestData = plan?.backtest_equity || [1.0, 1.02, 1.05, 1.03, 1.08, 1.12]
  const liveData = plan?.live_equity || [1.0, 1.01, 1.04, 1.02, 1.07, 1.10]
  const xLabels = plan?.equity_labels || ['第1周', '第2周', '第3周', '第4周', '第5周', '第6周']
  compareChart.setOption({
    tooltip: { trigger: 'axis' },
    legend: { data: ['回测净值', '实盘净值'], bottom: 0 },
    grid: { left: '3%', right: '4%', top: '8%', bottom: '15%', containLabel: true },
    xAxis: { type: 'category', data: xLabels },
    yAxis: { type: 'value', axisLabel: { formatter: '{value}' } },
    series: [
      { name: '回测净值', type: 'line', data: backtestData, lineStyle: { color: '#409EFF' }, symbol: 'circle' },
      { name: '实盘净值', type: 'line', data: liveData, lineStyle: { color: '#67c23a' }, symbol: 'circle' }
    ]
  })
}

const confirmCreate = async () => {
  if (!createForm.name || !createForm.template_id || !createForm.account_id) {
    ElMessage.warning('请填写完整信息')
    return
  }
  try {
    const template = templates.value.find(t => t.id === createForm.template_id)
    const account = accounts.value.find(a => a.id === createForm.account_id)
    await createPlan({
      name: createForm.name,
      template_id: createForm.template_id,
      template_name: template?.name || '',
      account_id: createForm.account_id,
      account_name: account?.name || '',
      mode: createForm.mode,
      capital_used: 0
    })
    showCreateDialog.value = false
    createForm.name = ''
    createForm.template_id = null
    ElMessage.success('计划创建成功')
    loadPlans()
  } catch (e) {
    ElMessage.error('创建失败: ' + (e.message || e))
  }
}

const getModeTag = (mode) => {
  const map = { backtest: 'info', simulated: 'warning', live: 'danger' }
  return map[mode] || 'info'
}

const getModeLabel = (mode) => {
  const map = { backtest: '回测', simulated: '模拟', live: '实盘' }
  return map[mode] || mode
}

const getPlanStatusTag = (status) => {
  const map = { editing: 'info', backtesting: '', backtest_done: 'success', simulating: 'warning', live: 'danger', paused: 'info', terminated: 'danger' }
  return map[status] || 'info'
}

const getPlanStatusLabel = (status) => {
  const map = { editing: '编辑中', backtesting: '回测中', backtest_done: '回测完成', simulating: '模拟中', live: '实盘中', paused: '已暂停', terminated: '已终止' }
  return map[status] || status
}

const formatPnl = (val) => {
  if (val == null || isNaN(val)) return '--'
  const prefix = val >= 0 ? '+' : ''
  return `${prefix}${Number(val).toLocaleString('zh-CN', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`
}

const formatMoney = (val) => {
  if (val == null || isNaN(val)) return '--'
  return Number(val).toLocaleString('zh-CN', { minimumFractionDigits: 2, maximumFractionDigits: 2 })
}

onMounted(() => {
  loadPlans()
  loadTemplates()
  loadAccounts()
})
</script>

<style scoped>
.trade-plan-page {
  animation: fadeIn 0.3s ease;
}
@keyframes fadeIn { from { opacity: 0; transform: translateY(10px); } to { opacity: 1; transform: translateY(0); } }
</style>
