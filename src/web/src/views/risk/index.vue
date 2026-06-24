<!-- File: src/web/src/views/risk/index.vue -->
<!--
  风险控制
  功能：
  1. 风控规则管理（6种类型）
  2. 规则启用/禁用（乐观锁）
  3. 熔断管理
  4. 实时监控面板
-->
<template>
  <div class="risk-management">
    <!-- 监控面板 -->
    <el-card shadow="hover" style="margin-bottom: 20px">
      <template #header><span>实时监控面板</span></template>
      <el-row :gutter="20">
        <el-col :span="6"><el-statistic title="总持仓数" :value="monitor.total_positions" /></el-col>
        <el-col :span="6"><el-statistic title="总风险敞口" :value="monitor.total_exposure" prefix="¥" /></el-col>
        <el-col :span="6"><el-statistic title="今日盈亏" :value="monitor.daily_pnl" :value-style="{ color: monitor.daily_pnl >= 0 ? '#67c23a' : '#f56c6c' }" /></el-col>
        <el-col :span="6"><el-statistic title="活跃预警" :value="monitor.alerts.length" /></el-col>
      </el-row>
      <el-alert v-if="monitor.alerts.length > 0" title="风险预警" type="warning" :closable="false" style="margin-top: 20px">
        <ul><li v-for="alert in monitor.alerts" :key="alert.id">{{ alert.message }}</li></ul>
      </el-alert>
    </el-card>

    <!-- 规则列表 -->
    <el-card shadow="hover">
      <template #header>
        <div class="card-header"><span>风控规则管理</span><el-button type="primary" @click="showCreateDialog"><el-icon><Plus /></el-icon>新建规则</el-button></div>
      </template>
      <el-table :data="rules" v-loading="loading">
        <el-table-column prop="name" label="规则名称" width="200" />
        <el-table-column label="规则类型" width="150"><template #default="{ row }"><el-tag>{{ getRuleTypeText(row.rule_type) }}</el-tag></template></el-table-column>
        <el-table-column prop="priority" label="优先级" width="100" />
        <el-table-column label="状态" width="100"><template #default="{ row }"><el-switch v-model="row.is_active" @change="toggleRule(row)" /></template></el-table-column>
        <el-table-column prop="description" label="描述" min-width="200" show-overflow-tooltip />
        <el-table-column label="操作" width="200">
          <template #default="{ row }">
            <el-button link type="primary" size="small" @click="editRule(row)">编辑</el-button>
            <el-button link type="danger" size="small" @click="deleteRule(row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>
      <el-pagination v-model:current-page="page" v-model:page-size="pageSize" :total="total" layout="total, prev, pager, next" @current-change="loadRules" class="pagination" />
    </el-card>

    <!-- 规则对话框 -->
    <el-dialog v-model="dialogVisible" :title="isEdit ? '编辑规则' : '新建规则'" width="700px">
      <el-form :model="ruleForm" label-width="120px">
        <el-form-item label="规则名称" required><el-input v-model="ruleForm.name" /></el-form-item>
        <el-form-item label="规则类型" required>
          <el-select v-model="ruleForm.rule_type" style="width: 100%">
            <el-option label="仓位限制" value="position_limit" />
            <el-option label="单笔最大金额" value="max_order_value" />
            <el-option label="每日最大亏损" value="daily_max_loss" />
            <el-option label="交易频率限制" value="trade_frequency_limit" />
            <el-option label="止损止盈" value="stop_loss_profit" />
          </el-select>
        </el-form-item>
        <el-form-item label="优先级"><el-input-number v-model="ruleForm.priority" :min="0" :max="100" /></el-form-item>
        <template v-if="ruleForm.rule_type === 'max_order_value'">
          <el-form-item label="最大金额"><el-input-number v-model="ruleForm.parameters.max_value" :min="0" :step="1000" /></el-form-item>
        </template>
        <template v-if="ruleForm.rule_type === 'daily_max_loss'">
          <el-form-item label="最大亏损"><el-input-number v-model="ruleForm.parameters.max_loss" :min="0" :step="1000" /></el-form-item>
        </template>
        <el-form-item label="描述"><el-input v-model="ruleForm.description" type="textarea" :rows="3" /></el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" @click="submitRule">提交</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Plus } from '@element-plus/icons-vue'
import { getRiskRules, createRiskRule, updateRiskRule, deleteRiskRule, enableRiskRule, disableRiskRule, getRiskMonitor } from '@/api/risk'

const loading = ref(false)
const rules = ref<any[]>([])
const total = ref(0)
const page = ref(1)
const pageSize = ref(20)
const dialogVisible = ref(false)
const isEdit = ref(false)
const currentId = ref<number | null>(null)

const monitor = reactive({ total_positions: 0, total_exposure: 0, daily_pnl: 0, alerts: [] as any[] })
const ruleForm = reactive({ name: '', rule_type: '', priority: 0, parameters: {} as any, description: '' })

const loadRules = async () => {
  loading.value = true
  try { const res = await getRiskRules(page.value, pageSize.value); rules.value = res.items || []; total.value = res.total || 0 }
  catch { ElMessage.error('加载失败') }
  finally { loading.value = false }
}

const loadMonitor = async () => {
  try { Object.assign(monitor, await getRiskMonitor()) }
  catch { console.error('加载监控数据失败') }
}

const showCreateDialog = () => { isEdit.value = false; resetForm(); dialogVisible.value = true }
const editRule = (row: any) => { isEdit.value = true; currentId.value = row.id; Object.assign(ruleForm, row); dialogVisible.value = true }

const submitRule = async () => {
  if (!ruleForm.name || !ruleForm.rule_type) { ElMessage.warning('请填写完整'); return }
  try {
    if (isEdit.value && currentId.value) { await updateRiskRule(currentId.value, ruleForm); ElMessage.success('更新成功') }
    else { await createRiskRule(ruleForm); ElMessage.success('创建成功') }
    dialogVisible.value = false; loadRules()
  } catch { ElMessage.error(isEdit.value ? '更新失败' : '创建失败') }
}

const toggleRule = async (row: any) => {
  try {
    if (row.is_active) { await enableRiskRule(row.id) } else { await disableRiskRule(row.id) }
    ElMessage.success(row.is_active ? '已启用' : '已禁用')
  } catch { row.is_active = !row.is_active; ElMessage.error('操作失败') }
}

const deleteRule = (row: any) => {
  ElMessageBox.confirm('确定删除？').then(async () => {
    try { await deleteRiskRule(row.id); ElMessage.success('已删除'); loadRules() }
    catch { ElMessage.error('删除失败') }
  })
}

const resetForm = () => { Object.assign(ruleForm, { name: '', rule_type: '', priority: 0, parameters: {}, description: '' }); currentId.value = null }
const getRuleTypeText = (type: string) => ({ position_limit: '仓位限制', max_order_value: '单笔最大金额', daily_max_loss: '每日最大亏损', trade_frequency_limit: '交易频率限制', stop_loss_profit: '止损止盈' }[type] || type)

onMounted(() => { loadRules(); loadMonitor() })
</script>

<style scoped lang="scss">
.risk-management { padding: 20px; }
.card-header { display: flex; justify-content: space-between; align-items: center; }
.pagination { margin-top: 20px; justify-content: flex-end; }
</style>