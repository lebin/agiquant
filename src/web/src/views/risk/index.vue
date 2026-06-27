<!--
  文件名: index.vue
  相对路径: src/web/src/views/risk/index.vue
  功能: 风险控制，规则管理+风险监控
  开源协议: AGPL-3.0
  版权与作者: Copyright (c) 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
  创建日期: 2026-06-27
-->
<template>
  <div>
    <el-row :gutter="16">
      <el-col :span="12"><el-card header="风控规则">
        <el-button type="primary" size="small" @click="showCreate = true" style="margin-bottom: 12px">新建规则</el-button>
        <el-table :data="rules" v-loading="loading" stripe>
          <el-table-column prop="name" label="名称" />
          <el-table-column prop="rule_type" label="类型" width="120" />
          <el-table-column prop="is_active" label="状态" width="80">
            <template #default="{ row }"><el-tag :type="row.is_active ? 'success' : 'info'" size="small">{{ row.is_active ? '启用' : '禁用' }}</el-tag></template>
          </el-table-column>
          <el-table-column label="操作" width="160">
            <template #default="{ row }">
              <el-button v-if="!row.is_active" link type="success" @click="enable(row.id)">启用</el-button>
              <el-button v-else link type="warning" @click="disable(row.id)">禁用</el-button>
              <el-button link type="danger" @click="del(row.id)">删除</el-button>
            </template>
          </el-table-column>
        </el-table>
      </el-card></el-col>
      <el-col :span="12"><el-card header="风险监控">
        <el-descriptions :column="1" border>
          <el-descriptions-item label="总风险敞口">{{ monitor.total_exposure || '--' }}</el-descriptions-item>
          <el-descriptions-item label="日内亏损">{{ monitor.daily_loss || '--' }}</el-descriptions-item>
          <el-descriptions-item label="最大回撤">{{ monitor.max_drawdown || '--' }}</el-descriptions-item>
          <el-descriptions-item label="风控状态"><el-tag :type="monitor.status === 'normal' ? 'success' : 'danger'">{{ monitor.status || '--' }}</el-tag></el-descriptions-item>
        </el-descriptions>
      </el-card></el-col>
    </el-row>

    <el-dialog v-model="showCreate" title="新建风控规则" width="500px">
      <el-form :model="newRule" label-width="80px">
        <el-form-item label="名称"><el-input v-model="newRule.name" /></el-form-item>
        <el-form-item label="类型"><el-select v-model="newRule.rule_type"><el-option label="止损" value="stop_loss" /><el-option label="仓位限制" value="position_limit" /><el-option label="回撤限制" value="drawdown_limit" /></el-select></el-form-item>
        <el-form-item label="参数"><el-input v-model="newRule.parameters" type="textarea" placeholder='{"max_loss": 0.05}' /></el-form-item>
      </el-form>
      <template #footer><el-button @click="showCreate = false">取消</el-button><el-button type="primary" @click="create">确定</el-button></template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { getRiskRules, createRiskRule, enableRiskRule, disableRiskRule, deleteRiskRule, getRiskMonitor } from '../../api'
import { ElMessage } from 'element-plus'

const loading = ref(false)
const rules = ref([])
const monitor = ref({})
const showCreate = ref(false)
const newRule = reactive({ name: '', rule_type: 'stop_loss', parameters: '{}' })

const loadData = async () => {
  loading.value = true
  try {
    const [rRes, mRes] = await Promise.all([getRiskRules({ page: 1, page_size: 50 }).catch(() => null), getRiskMonitor().catch(() => null)])
    rules.value = rRes?.data?.items || []
    monitor.value = mRes?.data || {}
  } catch (e) {}
  loading.value = false
}
const create = async () => { try { await createRiskRule({ ...newRule, parameters: JSON.parse(newRule.parameters || '{}') }); showCreate.value = false; ElMessage.success('创建成功'); loadData() } catch (e) { ElMessage.error('创建失败') } }
const enable = async (id) => { await enableRiskRule(id); loadData() }
const disable = async (id) => { await disableRiskRule(id); loadData() }
const del = async (id) => { await deleteRiskRule(id); loadData() }
onMounted(loadData)
</script>
