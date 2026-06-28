<!--
  文件名: template.vue
  相对路径: src/web/src/views/trade/template.vue
  功能: 交易模板管理 - 信号源选择、资金规则、风控参数、执行算法
  开源协议: AGPL-3.0
  版权与作者: Copyright (c) 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
  创建日期: 2026-06-27
-->
<template>
  <div class="template-page">
    <div class="page-card">
      <div class="page-card-header">
        <span class="page-card-title">交易模板</span>
        <el-button type="primary" size="small" @click="openCreate">创建模板</el-button>
      </div>
      <el-table :data="templates" stripe style="width: 100%">
        <el-table-column prop="name" label="模板名称" min-width="160">
          <template #default="{ row }">
            <span style="font-weight: 600; color: #409EFF; cursor: pointer">{{ row.name }}</span>
          </template>
        </el-table-column>
        <el-table-column prop="signal_source" label="信号源" min-width="140" show-overflow-tooltip />
        <el-table-column label="资金规则" width="140" show-overflow-tooltip>
          <template #default="{ row }">
            <span style="font-size: 12px">{{ row.capital_summary }}</span>
          </template>
        </el-table-column>
        <el-table-column label="风控" width="100" show-overflow-tooltip>
          <template #default="{ row }">
            <span style="font-size: 12px">{{ row.risk_summary }}</span>
          </template>
        </el-table-column>
        <el-table-column prop="version" label="版本" width="60" align="center">
          <template #default="{ row }">v{{ row.version }}</template>
        </el-table-column>
        <el-table-column label="状态" width="80">
          <template #default="{ row }">
            <el-tag :type="row.status === 'active' ? 'success' : 'info'" size="small">{{ row.status === 'active' ? '启用' : '草稿' }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="200">
          <template #default="{ row }">
            <el-button size="small" @click="generatePlan(row)">生成计划</el-button>
            <el-button size="small" @click="editTemplate(row)">编辑</el-button>
            <el-button size="small" type="danger" @click="deleteTemplate(row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>
    </div>

    <el-dialog v-model="createVisible" title="创建交易模板" width="650px">
      <el-form :model="createForm" label-width="110px">
        <el-form-item label="模板名称" required>
          <el-input v-model="createForm.name" />
        </el-form-item>
        <el-form-item label="信号源类型">
          <el-radio-group v-model="createForm.signal_type">
            <el-radio value="instance">策略实例</el-radio>
            <el-radio value="combo">策略组合</el-radio>
          </el-radio-group>
        </el-form-item>
        <el-form-item label="选择信号源">
          <el-select v-model="createForm.signal_id" placeholder="选择策略实例/组合" style="width: 100%">
            <el-option label="多因子A股精选" value="1" />
            <el-option label="期货海龟突破" value="2" />
            <el-option label="多因子+MACD组合" value="3" />
          </el-select>
        </el-form-item>
        <el-divider>资金规则</el-divider>
        <el-form-item label="分配方式">
          <el-radio-group v-model="createForm.alloc_type">
            <el-radio value="ratio">按比例</el-radio>
            <el-radio value="fixed">固定金额</el-radio>
          </el-radio-group>
        </el-form-item>
        <el-form-item label="资金/比例">
          <el-input-number v-model="createForm.capital" :min="0" :step="10000" style="width: 200px" />
          <span style="margin-left: 8px; color: #909399">{{ createForm.alloc_type === 'ratio' ? '%' : '元' }}</span>
        </el-form-item>
        <el-form-item label="单品种最大仓位">
          <el-input-number v-model="createForm.max_single" :min="1" :max="100" style="width: 120px" />
          <span style="margin-left: 8px; color: #909399">%</span>
        </el-form-item>
        <el-divider>风控参数</el-divider>
        <el-form-item label="止损比例">
          <el-input-number v-model="createForm.stop_loss" :min="0" :precision="1" style="width: 120px" />
          <span style="margin-left: 8px; color: #909399">%</span>
        </el-form-item>
        <el-form-item label="止盈比例">
          <el-input-number v-model="createForm.stop_profit" :min="0" :precision="1" style="width: 120px" />
          <span style="margin-left: 8px; color: #909399">%</span>
        </el-form-item>
        <el-form-item label="最大回撤">
          <el-input-number v-model="createForm.max_drawdown" :min="1" :max="50" style="width: 120px" />
          <span style="margin-left: 8px; color: #909399">%</span>
        </el-form-item>
        <el-form-item label="江恩风控模式">
          <el-switch v-model="createForm.gann_mode" />
          <span style="margin-left: 8px; color: #909399; font-size: 12px">应用G1模板默认参数</span>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="createVisible = false">取消</el-button>
        <el-button type="primary" @click="confirmCreate">确认创建</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { getTemplateList, createTemplate, deleteTemplate as deleteTemplateApi } from '../../api'

const templates = ref([])

const createVisible = ref(false)
const createForm = reactive({
  name: '', signal_type: 'instance', signal_id: null,
  alloc_type: 'ratio', capital: 30, max_single: 20,
  stop_loss: 5, stop_profit: 15, max_drawdown: 15,
  gann_mode: false
})

const loadTemplates = async () => {
  try {
    const res = await getTemplateList({ page: 1, page_size: 100 })
    templates.value = res.data?.items || []
  } catch {
    templates.value = []
  }
}

const openCreate = () => { createVisible.value = true }
const confirmCreate = async () => {
  if (!createForm.name) { ElMessage.warning('请输入模板名称'); return }
  try {
    const capitalSummary = createForm.alloc_type === 'ratio' ? `比例${createForm.capital}%` : `固定${createForm.capital}元`
    const riskSummary = createForm.gann_mode ? 'G1模式' : `止损${createForm.stop_loss}%`
    const signalSource = createForm.signal_type === 'instance' ? '策略实例' : '策略组合'
    await createTemplate({
      name: createForm.name,
      signal_type: createForm.signal_type,
      signal_id: createForm.signal_id,
      signal_source: signalSource,
      alloc_type: createForm.alloc_type,
      capital: createForm.capital,
      max_single: createForm.max_single,
      stop_loss: createForm.stop_loss,
      stop_profit: createForm.stop_profit,
      max_drawdown: createForm.max_drawdown,
      gann_mode: createForm.gann_mode,
      capital_summary: capitalSummary,
      risk_summary: riskSummary
    })
    createVisible.value = false
    ElMessage.success('模板创建成功')
    loadTemplates()
  } catch (e) {
    ElMessage.error('创建失败: ' + (e.message || e))
  }
}
const generatePlan = (row) => { ElMessage.info(`从模板 "${row.name}" 生成交易计划`) }
const editTemplate = (row) => { ElMessage.info(`编辑模板 "${row.name}"`) }
const deleteTemplate = async (row) => {
  try {
    await ElMessageBox.confirm(`确认删除模板 "${row.name}"?`, '删除确认', { type: 'warning' })
    await deleteTemplateApi(row.id)
    ElMessage.success('已删除')
    loadTemplates()
  } catch { /* 取消 */ }
}

onMounted(() => { loadTemplates() })
</script>

<style scoped>
.template-page { animation: fadeIn 0.3s ease; }
@keyframes fadeIn { from { opacity: 0; transform: translateY(10px); } to { opacity: 1; transform: translateY(0); } }
</style>
