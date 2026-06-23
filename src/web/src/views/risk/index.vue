<!-- File: src/web/src/views/risk/index.vue -->

<template>
  <div class="risk-management">
    <el-card shadow="hover">
      <template #header>
        <div class="card-header">
          <span>风险控制管理</span>
          <el-button type="primary" @click="showCreateDialog">
            <el-icon><Plus /></el-icon>
            新建规则
          </el-button>
        </div>
      </template>

      <!-- 规则列表 -->
      <el-table :data="rules" stripe border v-loading="loading">
        <el-table-column prop="name" label="规则名称" width="200" />
        <el-table-column label="规则类型" width="150">
          <template #default="{ row }">
            <el-tag>{{ getRuleTypeText(row.rule_type) }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="优先级" width="100">
          <template #default="{ row }">
            <el-tag size="small">{{ row.priority }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="状态" width="100">
          <template #default="{ row }">
            <el-switch 
              v-model="row.is_active" 
              @change="toggleRuleStatus(row)"
            />
          </template>
        </el-table-column>
        <el-table-column prop="description" label="描述" min-width="200" show-overflow-tooltip />
        <el-table-column prop="created_at" label="创建时间" width="180">
          <template #default="{ row }">
            {{ formatTime(row.created_at) }}
          </template>
        </el-table-column>
        <el-table-column label="操作" width="150" fixed="right">
          <template #default="{ row }">
            <el-button link type="primary" size="small" @click="editRule(row)">
              编辑
            </el-button>
            <el-button link type="danger" size="small" @click="deleteRule(row)">
              删除
            </el-button>
          </template>
        </el-table-column>
      </el-table>

      <!-- 分页 -->
      <el-pagination
        v-model:current-page="pagination.page"
        v-model:page-size="pagination.page_size"
        :total="pagination.total"
        layout="total, prev, pager, next"
        @current-change="loadRules"
        style="margin-top: 20px; justify-content: flex-end"
      />
    </el-card>

    <!-- 新建/编辑规则对话框 -->
    <el-dialog v-model="dialogVisible" :title="isEdit ? '编辑规则' : '新建规则'" width="700px">
      <el-form :model="ruleForm" label-width="120px">
        <el-form-item label="规则名称" required>
          <el-input v-model="ruleForm.name" placeholder="请输入规则名称" />
        </el-form-item>
        <el-form-item label="规则类型" required>
          <el-select v-model="ruleForm.rule_type" placeholder="选择规则类型">
            <el-option label="仓位限制" value="position_limit" />
            <el-option label="单笔最大金额" value="max_order_value" />
            <el-option label="每日最大亏损" value="daily_max_loss" />
            <el-option label="交易频率限制" value="trade_frequency_limit" />
            <el-option label="黑名单管理" value="blacklist" />
            <el-option label="止损止盈" value="stop_loss_profit" />
          </el-select>
        </el-form-item>
        <el-form-item label="优先级">
          <el-input-number v-model="ruleForm.priority" :min="0" :max="100" />
        </el-form-item>
        
        <!-- 动态参数配置 -->
        <el-divider>规则参数</el-divider>
        
        <!-- 仓位限制参数 -->
        <template v-if="ruleForm.rule_type === 'position_limit'">
          <el-form-item label="最大持仓比例">
            <el-input-number v-model="ruleForm.parameters.max_position_ratio" :min="0" :max="1" :step="0.1" />
            <span class="param-tip">（0-1之间，如0.8表示80%）</span>
          </el-form-item>
          <el-form-item label="单品种最大仓位">
            <el-input-number v-model="ruleForm.parameters.max_single_position" :min="0" :step="0.1" />
          </el-form-item>
        </template>
        
        <!-- 单笔最大金额参数 -->
        <template v-if="ruleForm.rule_type === 'max_order_value'">
          <el-form-item label="最大订单金额">
            <el-input-number v-model="ruleForm.parameters.max_value" :min="0" :step="1000" />
          </el-form-item>
        </template>
        
        <!-- 每日最大亏损参数 -->
        <template v-if="ruleForm.rule_type === 'daily_max_loss'">
          <el-form-item label="最大亏损金额">
            <el-input-number v-model="ruleForm.parameters.max_loss" :min="0" :step="1000" />
          </el-form-item>
          <el-form-item label="最大亏损比例">
            <el-input-number v-model="ruleForm.parameters.max_loss_ratio" :min="0" :max="1" :step="0.01" />
          </el-form-item>
        </template>
        
        <!-- 交易频率限制参数 -->
        <template v-if="ruleForm.rule_type === 'trade_frequency_limit'">
          <el-form-item label="最大交易次数">
            <el-input-number v-model="ruleForm.parameters.max_trades" :min="1" />
          </el-form-item>
          <el-form-item label="时间窗口（分钟）">
            <el-input-number v-model="ruleForm.parameters.time_window" :min="1" />
          </el-form-item>
        </template>
        
        <!-- 止损止盈参数 -->
        <template v-if="ruleForm.rule_type === 'stop_loss_profit'">
          <el-form-item label="止损比例">
            <el-input-number v-model="ruleForm.parameters.stop_loss_ratio" :min="0" :max="1" :step="0.01" />
            <span class="param-tip">（如0.05表示5%）</span>
          </el-form-item>
          <el-form-item label="止盈比例">
            <el-input-number v-model="ruleForm.parameters.take_profit_ratio" :min="0" :max="1" :step="0.01" />
          </el-form-item>
        </template>
        
        <el-form-item label="规则描述">
          <el-input 
            v-model="ruleForm.description" 
            type="textarea" 
            :rows="3" 
            placeholder="请输入规则描述"
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" @click="submitRule" :loading="submitting">提交</el-button>
      </template>
    </el-dialog>

    <!-- 风险监控面板 -->
    <el-card shadow="hover" style="margin-top: 20px">
      <template #header>
        <div class="card-header">
          <span>实时监控面板</span>
          <el-button type="primary" size="small" @click="refreshMonitor">
            <el-icon><Refresh /></el-icon>
            刷新
          </el-button>
        </div>
      </template>
      
      <el-row :gutter="20">
        <el-col :span="6">
          <el-statistic title="总持仓数" :value="monitorData.total_positions" />
        </el-col>
        <el-col :span="6">
          <el-statistic title="总风险敞口" :value="monitorData.total_exposure" prefix="¥" />
        </el-col>
        <el-col :span="6">
          <el-statistic title="今日盈亏" :value="monitorData.daily_pnl" :value-style="{ color: monitorData.daily_pnl >= 0 ? '#67c23a' : '#f56c6c' }" />
        </el-col>
        <el-col :span="6">
          <el-statistic title="活跃预警" :value="monitorData.alerts.length" />
        </el-col>
      </el-row>
      
      <el-alert
        v-if="monitorData.alerts.length > 0"
        title="风险预警"
        type="warning"
        :closable="false"
        style="margin-top: 20px"
      >
        <ul>
          <li v-for="(alert, index) in monitorData.alerts" :key="index">
            {{ alert.message }}
          </li>
        </ul>
      </el-alert>
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Plus, Refresh } from '@element-plus/icons-vue'

const loading = ref(false)
const dialogVisible = ref(false)
const submitting = ref(false)
const isEdit = ref(false)
const rules = ref<any[]>([])
const currentRule = ref<any>(null)

const pagination = reactive({
  page: 1,
  page_size: 20,
  total: 0
})

const ruleForm = reactive({
  name: '',
  rule_type: '',
  priority: 0,
  parameters: {} as any,
  description: ''
})

const monitorData = reactive({
  total_positions: 0,
  total_exposure: 0,
  daily_pnl: 0,
  alerts: [] as any[]
})

// 加载规则列表
const loadRules = async () => {
  loading.value = true
  try {
    // TODO: 调用真实API
    // const res = await getRiskRules(pagination.page, pagination.page_size)
    
    // 模拟数据
    rules.value = [
      {
        id: 1,
        name: '单笔最大金额限制',
        rule_type: 'max_order_value',
        parameters: { max_value: 1000000 },
        priority: 10,
        is_active: true,
        description: '单笔订单金额不超过100万',
        created_at: new Date().toISOString()
      },
      {
        id: 2,
        name: '总仓位限制',
        rule_type: 'position_limit',
        parameters: { max_position_ratio: 0.8 },
        priority: 20,
        is_active: true,
        description: '总仓位不超过80%',
        created_at: new Date().toISOString()
      }
    ]
    pagination.total = 2
  } catch (error) {
    ElMessage.error('加载规则列表失败')
  } finally {
    loading.value = false
  }
}

// 显示新建对话框
const showCreateDialog = () => {
  isEdit.value = false
  resetForm()
  dialogVisible.value = true
}

// 编辑规则
const editRule = (rule: any) => {
  isEdit.value = true
  currentRule.value = rule
  ruleForm.name = rule.name
  ruleForm.rule_type = rule.rule_type
  ruleForm.priority = rule.priority
  ruleForm.parameters = rule.parameters || {}
  ruleForm.description = rule.description || ''
  dialogVisible.value = true
}

// 提交规则
const submitRule = async () => {
  if (!ruleForm.name || !ruleForm.rule_type) {
    ElMessage.warning('请填写完整信息')
    return
  }
  
  submitting.value = true
  try {
    // TODO: 调用真实API
    // if (isEdit.value) {
    //   await updateRiskRule(currentRule.value.id, ruleForm)
    // } else {
    //   await createRiskRule(ruleForm)
    // }
    
    ElMessage.success(isEdit.value ? '规则更新成功' : '规则创建成功')
    dialogVisible.value = false
    loadRules()
  } catch (error) {
    ElMessage.error('操作失败')
  } finally {
    submitting.value = false
  }
}

// 删除规则
const deleteRule = async (rule: any) => {
  try {
    await ElMessageBox.confirm('确定要删除该规则吗？', '提示', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning'
    })
    
    // TODO: 调用真实API
    // await deleteRiskRule(rule.id)
    
    ElMessage.success('规则已删除')
    loadRules()
  } catch (error) {
    if (error !== 'cancel') {
      ElMessage.error('删除失败')
    }
  }
}

// 切换规则状态
const toggleRuleStatus = async (rule: any) => {
  try {
    // TODO: 调用真实API
    // if (rule.is_active) {
    //   await enableRiskRule(rule.id)
    // } else {
    //   await disableRiskRule(rule.id)
    // }
    
    ElMessage.success(rule.is_active ? '规则已启用' : '规则已禁用')
  } catch (error) {
    rule.is_active = !rule.is_active
    ElMessage.error('状态切换失败')
  }
}

// 刷新监控数据
const refreshMonitor = async () => {
  try {
    // TODO: 调用真实API
    // const res = await getRiskMonitor()
    
    // 模拟数据
    monitorData.total_positions = 5
    monitorData.total_exposure = 500000
    monitorData.daily_pnl = 12500
    monitorData.alerts = []
  } catch (error) {
    console.error('加载监控数据失败', error)
  }
}

// 重置表单
const resetForm = () => {
  ruleForm.name = ''
  ruleForm.rule_type = ''
  ruleForm.priority = 0
  ruleForm.parameters = {}
  ruleForm.description = ''
}

// 获取规则类型文本
const getRuleTypeText = (type: string) => {
  const map: Record<string, string> = {
    'position_limit': '仓位限制',
    'max_order_value': '单笔最大金额',
    'daily_max_loss': '每日最大亏损',
    'trade_frequency_limit': '交易频率限制',
    'blacklist': '黑名单管理',
    'stop_loss_profit': '止损止盈'
  }
  return map[type] || type
}

// 格式化时间
const formatTime = (time: string) => {
  if (!time) return '-'
  return new Date(time).toLocaleString('zh-CN')
}

onMounted(() => {
  loadRules()
  refreshMonitor()
})
</script>

<style scoped lang="scss">
.risk-management {
  padding: 20px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.param-tip {
  margin-left: 10px;
  font-size: 12px;
  color: #909399;
}
</style>
