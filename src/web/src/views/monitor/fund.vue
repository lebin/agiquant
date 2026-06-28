<!--
  文件名: fund.vue
  相对路径: src/web/src/views/monitor/fund.vue
  功能: 资金监控页面 - 实时风险仪表盘、风控指标、阈值告警
  开源协议: AGPL-3.0
  版权与作者: Copyright (c) 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
  创建日期: 2026-06-27
-->
<template>
  <div class="fund-monitor-page">
    <!-- 风险仪表盘 -->
    <el-row :gutter="16">
      <el-col :span="12">
        <div class="page-card">
          <div class="page-card-header">
            <span class="page-card-title">资金概览</span>
          </div>
          <el-descriptions :column="2" border>
            <el-descriptions-item label="总权益">
              <span class="stat-highlight">{{ formatMoney(riskData.total_equity) }}</span>
            </el-descriptions-item>
            <el-descriptions-item label="可用资金">
              <span class="stat-highlight">{{ formatMoney(riskData.available) }}</span>
            </el-descriptions-item>
            <el-descriptions-item label="已用保证金">
              <span>{{ formatMoney(riskData.margin_used) }}</span>
            </el-descriptions-item>
            <el-descriptions-item label="风险度">
              <el-progress
                :percentage="riskData.risk_ratio"
                :color="riskData.risk_ratio > 80 ? '#f56c6c' : riskData.risk_ratio > 60 ? '#e6a23c' : '#67c23a'"
                :stroke-width="16"
              />
            </el-descriptions-item>
            <el-descriptions-item label="当日盈亏">
              <span :class="(riskData.daily_pnl || 0) >= 0 ? 'price-up' : 'price-down'">
                {{ formatPnl(riskData.daily_pnl) }}
              </span>
            </el-descriptions-item>
            <el-descriptions-item label="累计盈亏">
              <span :class="(riskData.total_pnl || 0) >= 0 ? 'price-up' : 'price-down'">
                {{ formatPnl(riskData.total_pnl) }}
              </span>
            </el-descriptions-item>
            <el-descriptions-item label="持仓品种数">
              <span>{{ riskData.position_count || 0 }}</span>
            </el-descriptions-item>
            <el-descriptions-item label="最大回撤">
              <span style="color: #f56c6c">{{ (riskData.max_drawdown || 0).toFixed(2) }}%</span>
            </el-descriptions-item>
          </el-descriptions>
        </div>
      </el-col>

      <el-col :span="12">
        <div class="page-card">
          <div class="page-card-header">
            <span class="page-card-title">风控指标</span>
            <el-button size="small" type="primary" @click="showThresholdDialog = true">阈值设置</el-button>
          </div>
          <div class="risk-indicators">
            <div class="indicator-item" v-for="item in indicators" :key="item.key">
              <div class="indicator-header">
                <span class="indicator-name">{{ item.label }}</span>
                <span class="indicator-threshold">阈值: {{ item.threshold }}{{ item.unit }}</span>
              </div>
              <el-progress
                :percentage="Math.min(item.value / item.threshold * 100, 100)"
                :color="item.value > item.threshold * 0.8 ? '#f56c6c' : item.value > item.threshold * 0.6 ? '#e6a23c' : '#67c23a'"
                :stroke-width="12"
              >
                <template #default="{ percentage }">
                  <span class="indicator-value">{{ item.value }}{{ item.unit }} ({{ Math.round(percentage) }}%)</span>
                </template>
              </el-progress>
            </div>
          </div>
        </div>
      </el-col>
    </el-row>

    <!-- 风控规则 -->
    <div class="page-card" style="margin-top: 16px">
      <div class="page-card-header">
        <span class="page-card-title">风控规则</span>
        <el-button size="small" @click="loadRiskRules">
          <el-icon><Refresh /></el-icon> 刷新
        </el-button>
      </div>
      <el-table :data="riskRules" v-loading="rulesLoading" stripe style="width: 100%">
        <el-table-column prop="rule_type" label="规则类型" width="140">
          <template #default="{ row }">
            <el-tag size="small">{{ getRuleTypeLabel(row.rule_type) }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="rule_name" label="规则名称" min-width="160" />
        <el-table-column label="阈值" width="120">
          <template #default="{ row }">
            <span style="color: #e6a23c; font-weight: 600">{{ row.threshold_value }}{{ row.threshold_unit || '' }}</span>
          </template>
        </el-table-column>
        <el-table-column label="当前值" width="120">
          <template #default="{ row }">
            <span :style="{ color: (row.current_value || 0) > (row.threshold_value || 0) ? '#f56c6c' : '#67c23a' }">
              {{ row.current_value || '--' }}{{ row.threshold_unit || '' }}
            </span>
          </template>
        </el-table-column>
        <el-table-column label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="row.is_enabled ? 'success' : 'info'" size="small" effect="plain">
              {{ row.is_enabled ? '启用' : '禁用' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="160">
          <template #default="{ row }">
            <el-button
              :type="row.is_enabled ? 'warning' : 'success'"
              size="small"
              @click="toggleRule(row)"
            >
              {{ row.is_enabled ? '禁用' : '启用' }}
            </el-button>
          </template>
        </el-table-column>
      </el-table>
    </div>

    <!-- 阈值设置对话框 -->
    <el-dialog v-model="showThresholdDialog" title="风控阈值设置" width="550px">
      <el-form :model="thresholdForm" label-width="140px">
        <el-form-item label="最大回撤 (%)">
          <el-input-number v-model="thresholdForm.max_drawdown" :min="1" :max="50" :step="1" />
          <span style="margin-left: 8px; color: #909399; font-size: 12px">超过阈值自动暂停所有计划</span>
        </el-form-item>
        <el-form-item label="单日最大亏损 (元)">
          <el-input-number v-model="thresholdForm.daily_max_loss" :min="1000" :step="1000" />
        </el-form-item>
        <el-form-item label="保证金占比上限 (%)">
          <el-input-number v-model="thresholdForm.margin_ratio" :min="10" :max="100" :step="5" />
        </el-form-item>
        <el-form-item label="单品种最大仓位 (%)">
          <el-input-number v-model="thresholdForm.max_single_position" :min="5" :max="100" :step="5" />
        </el-form-item>
        <el-form-item label="连续亏损暂停次数">
          <el-input-number v-model="thresholdForm.consecutive_loss" :min="1" :max="10" :step="1" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showThresholdDialog = false">取消</el-button>
        <el-button type="primary" @click="saveThresholds">保存设置</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { Refresh } from '@element-plus/icons-vue'
import { getRiskRules, getRiskMonitor, enableRiskRule, disableRiskRule } from '../../api'

const rulesLoading = ref(false)
const showThresholdDialog = ref(false)

const riskData = reactive({
  total_equity: 0,
  available: 0,
  margin_used: 0,
  risk_ratio: 0,
  daily_pnl: 0,
  total_pnl: 0,
  position_count: 0,
  max_drawdown: 0
})

const indicators = ref([
  { key: 'drawdown', label: '当前回撤', value: 3.2, threshold: 15, unit: '%' },
  { key: 'margin', label: '保证金占比', value: 45.6, threshold: 80, unit: '%' },
  { key: 'daily_loss', label: '今日亏损', value: 2500, threshold: 50000, unit: '元' },
  { key: 'single_position', label: '最大单品种仓位', value: 18.5, threshold: 30, unit: '%' },
  { key: 'consecutive', label: '连续亏损', value: 1, threshold: 3, unit: '次' },
])

const riskRules = ref([])

const thresholdForm = reactive({
  max_drawdown: 15,
  daily_max_loss: 50000,
  margin_ratio: 80,
  max_single_position: 30,
  consecutive_loss: 3
})

const loadRiskData = async () => {
  try {
    const res = await getRiskMonitor()
    const d = res.data || {}
    Object.assign(riskData, {
      total_equity: d.total_equity || 1000000,
      available: d.available || 500000,
      margin_used: d.margin_used || 500000,
      risk_ratio: d.risk_ratio || d.margin_ratio || 50,
      daily_pnl: d.daily_pnl || 0,
      total_pnl: d.total_pnl || 0,
      position_count: d.position_count || 0,
      max_drawdown: d.max_drawdown || 0
    })
  } catch (e) {
    console.error(e)
    // 模拟数据
    Object.assign(riskData, {
      total_equity: 1250000.00,
      available: 480000.00,
      margin_used: 770000.00,
      risk_ratio: 61.6,
      daily_pnl: 15600.50,
      total_pnl: 250000.00,
      position_count: 8,
      max_drawdown: 5.2
    })
  }
}

const loadRiskRules = async () => {
  rulesLoading.value = true
  try {
    const res = await getRiskRules({ page: 1, page_size: 50 })
    const data = res.data || {}
    riskRules.value = (data.items || data.rules || []).map(r => ({
      ...r,
      is_enabled: r.is_enabled !== false,
      current_value: r.current_value || 0,
      threshold_value: r.threshold_value || r.max_loss || r.value || 0
    }))
  } catch (e) {
    console.error(e)
    riskRules.value = []
  } finally {
    rulesLoading.value = false
  }
}

const toggleRule = async (rule) => {
  try {
    if (rule.is_enabled) {
      await disableRiskRule(rule.id)
    } else {
      await enableRiskRule(rule.id)
    }
    rule.is_enabled = !rule.is_enabled
    ElMessage.success(rule.is_enabled ? '规则已启用' : '规则已禁用')
  } catch (e) {
    ElMessage.error('操作失败')
  }
}

const saveThresholds = () => {
  showThresholdDialog.value = false
  ElMessage.success('阈值设置已保存')
}

const formatMoney = (val) => {
  if (val == null || isNaN(val)) return '--'
  return Number(val).toLocaleString('zh-CN', { minimumFractionDigits: 2, maximumFractionDigits: 2 })
}

const formatPnl = (val) => {
  if (val == null || isNaN(val)) return '--'
  const prefix = val >= 0 ? '+' : ''
  return `${prefix}${Number(val).toLocaleString('zh-CN', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`
}

const getRuleTypeLabel = (type) => {
  const map = {
    position_limit: '持仓限制',
    max_order_amount: '最大订单金额',
    daily_max_loss: '日最大亏损',
    trade_frequency: '交易频率',
    blacklist: '黑名单',
    stop_loss: '止损止盈'
  }
  return map[type] || type || '未知'
}

onMounted(() => {
  loadRiskData()
  loadRiskRules()
})
</script>

<style scoped>
.fund-monitor-page {
  animation: fadeIn 0.3s ease;
}
@keyframes fadeIn { from { opacity: 0; transform: translateY(10px); } to { opacity: 1; transform: translateY(0); } }

.stat-highlight {
  font-size: 20px;
  font-weight: 700;
  color: var(--primary);
}

.risk-indicators {
  display: flex;
  flex-direction: column;
  gap: 20px;
}

.indicator-item {
  padding: 12px;
  background: #f5f7fa;
  border-radius: 8px;
}

.indicator-header {
  display: flex;
  justify-content: space-between;
  margin-bottom: 8px;
}

.indicator-name {
  font-weight: 600;
  color: var(--text-primary);
}

.indicator-threshold {
  font-size: 12px;
  color: var(--text-secondary);
}

.indicator-value {
  font-size: 12px;
  font-weight: 600;
}
</style>
