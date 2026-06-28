<!--
  文件名: trading-interface-configs.vue
  相对路径: src/web/src/views/config/trading-interface-configs.vue
  功能: 交易接口配置管理 — 创建/编辑/删除多配置实例（如多个CTP配置）
  开源协议: AGPL-3.0
  版权与作者: Copyright (c) 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
  创建日期: 2026-06-28
-->
<template>
  <div class="tic-page">
    <!-- 说明卡片 -->
    <el-card class="mb-16">
      <el-alert type="info" :closable="false" show-icon>
        <template #title>
          交易接口配置用于管理不同券商/期货公司的实际连接参数。同一接口类型（如CTP）可以创建多个配置，
          分别用于不同期货公司的实盘交易或仿真交易（如SimNow）。
          在资金账户管理中，将账户与对应的交易接口配置绑定即可。
        </template>
      </el-alert>
    </el-card>

    <!-- 配置列表 -->
    <el-card>
      <template #header>
        <div class="card-header">
          <span>交易接口配置列表</span>
          <div>
            <el-button type="primary" size="small" @click="openCreateDialog">新增配置</el-button>
            <el-button size="small" @click="loadData" :loading="loading">刷新</el-button>
          </div>
        </div>
      </template>

      <el-table :data="configs" v-loading="loading" stripe>
        <el-table-column prop="config_name" label="配置名称" width="180" />
        <el-table-column prop="executor_type" label="接口类型" width="100">
          <template #default="{ row }">
            <el-tag size="small">{{ row.executor_type.toUpperCase() }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="账户模式" width="110" align="center">
          <template #default="{ row }">
            <el-tag :type="row.account_mode === 'real' ? 'danger' : 'warning'" size="small">
              {{ row.account_mode === 'real' ? '实盘' : '外部仿真' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="market_types" label="适用市场" width="120" />
        <el-table-column label="关联凭证" width="130">
          <template #default="{ row }">
            <el-tag v-if="row.third_party_config_id" size="small" type="success">已关联(ID:{{ row.third_party_config_id }})</el-tag>
            <el-tag v-else size="small" type="info">未关联</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="description" label="描述" min-width="180" show-overflow-tooltip />
        <el-table-column label="状态" width="90" align="center">
          <template #default="{ row }">
            <el-switch v-model="row.is_enabled" :active-value="1" :inactive-value="0"
              @change="toggleEnabled(row)" size="small" />
          </template>
        </el-table-column>
        <el-table-column label="默认" width="70" align="center">
          <template #default="{ row }">
            <el-tag v-if="row.is_default" size="small" type="success">默认</el-tag>
            <span v-else>-</span>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="180" align="center">
          <template #default="{ row }">
            <el-button link type="primary" size="small" @click="openEditDialog(row)">编辑</el-button>
            <el-popconfirm title="确定删除此配置？" @confirm="deleteConfig(row.id)">
              <template #reference>
                <el-button link type="danger" size="small">删除</el-button>
              </template>
            </el-popconfirm>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <!-- 创建/编辑对话框 -->
    <el-dialog v-model="dialog.visible" :title="dialog.isEdit ? '编辑交易接口配置' : '新增交易接口配置'"
      width="600px" destroy-on-close>
      <el-form :model="dialog.form" label-width="110px" :rules="formRules">
        <el-form-item label="配置名称" prop="config_name" required>
          <el-input v-model="dialog.form.config_name" placeholder="如：SimNow仿真CTP、中信期货实盘CTP" />
        </el-form-item>
        <el-form-item label="执行器类型" prop="executor_type" required>
          <el-select v-model="dialog.form.executor_type" placeholder="选择执行器类型">
            <el-option v-for="e in executorTypes" :key="e.value" :label="e.label" :value="e.value" />
          </el-select>
        </el-form-item>
        <el-form-item label="账户模式" prop="account_mode" required>
          <el-radio-group v-model="dialog.form.account_mode">
            <el-radio value="external_sim">外部仿真模拟</el-radio>
            <el-radio value="real">实盘交易</el-radio>
          </el-radio-group>
        </el-form-item>
        <el-form-item label="适用市场" required>
          <el-checkbox-group v-model="dialog.form.market_types_array">
            <el-checkbox value="futures">期货</el-checkbox>
            <el-checkbox value="stock">股票</el-checkbox>
            <el-checkbox value="fund">基金</el-checkbox>
            <el-checkbox value="option">期权</el-checkbox>
            <el-checkbox value="forex">外汇</el-checkbox>
          </el-checkbox-group>
        </el-form-item>
        <el-form-item label="关联第三方凭证">
          <el-input-number v-model="dialog.form.third_party_config_id" :min="0"
            placeholder="填入已配置的第三方凭证ID" style="width:100%" />
          <div class="form-tip">在"第三方凭证"页面预先配置好连接凭据（加密存储），此处填入对应ID</div>
        </el-form-item>
        <el-form-item label="设为默认">
          <el-switch v-model="dialog.form.is_default" :active-value="1" :inactive-value="0" />
          <div class="form-tip">同类型+同模式下只有一个默认配置会被优先使用</div>
        </el-form-item>
        <el-form-item label="优先级">
          <el-input-number v-model="dialog.form.priority_order" :min="0" :max="99" />
        </el-form-item>

        <!-- CTP专用配置 -->
        <template v-if="dialog.form.executor_type === 'ctp'">
          <el-divider content-position="left">CTP接口专用参数</el-divider>
          <el-form-item label="交易前置地址">
            <el-input v-model="dialog.form.extra.td_address" placeholder="tcp://180.168.146.187:10130（SimNow）" />
          </el-form-item>
          <el-form-item label="经纪商代码">
            <el-input v-model="dialog.form.extra.broker_id" placeholder="如 9999（SimNow）" />
          </el-form-item>
          <el-form-item label="穿透式AppID">
            <el-input v-model="dialog.form.extra.app_id" placeholder="穿透式监管AppID" />
          </el-form-item>
          <el-form-item label="穿透式AuthCode">
            <el-input v-model="dialog.form.extra.auth_code" type="password" placeholder="穿透式监管授权码" show-password />
          </el-form-item>
        </template>

        <!-- TqSdk专用配置 -->
        <template v-if="dialog.form.executor_type === 'tqsdk'">
          <el-divider content-position="left">TqSdk专用参数</el-divider>
          <el-form-item label="账号">
            <el-input v-model="dialog.form.extra.username" placeholder="天勤账号" />
          </el-form-item>
          <el-form-item label="密码">
            <el-input v-model="dialog.form.extra.password" type="password" placeholder="天勤密码" show-password />
          </el-form-item>
        </template>

        <!-- XtQuant专用配置 -->
        <template v-if="dialog.form.executor_type === 'xtquant'">
          <el-divider content-position="left">miniQMT专用参数</el-divider>
          <el-form-item label="资金账号">
            <el-input v-model="dialog.form.extra.account_id" placeholder="miniQMT资金账号" />
          </el-form-item>
        </template>

        <el-form-item label="描述">
          <el-input v-model="dialog.form.description" type="textarea" :rows="2"
            placeholder="备注说明" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialog.visible = false">取消</el-button>
        <el-button type="primary" @click="submitDialog" :loading="dialog.submitting">
          {{ dialog.isEdit ? '保存' : '创建' }}
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import {
  getTradingInterfaceConfigs, createTradingInterfaceConfig,
  updateTradingInterfaceConfig, deleteTradingInterfaceConfig
} from '../../api'
import { ElMessage } from 'element-plus'

const executorTypes = [
  { value: 'ctp', label: 'CTP (期货)' },
  { value: 'tqsdk', label: 'TqSdk (期货)' },
  { value: 'xtquant', label: 'XtQuant (股票/基金/期权)' },
  { value: 'myquant', label: 'MyQuant/掘金' },
  { value: 'tiger', label: '老虎证券' },
  { value: 'futu', label: '富途牛牛' },
  { value: 'ib', label: '盈透证券 IB' },
  { value: 'oes', label: '宽睿 OES' }
]

const loading = ref(false)
const configs = ref([])

const dialog = reactive({
  visible: false,
  isEdit: false,
  submitting: false,
  form: {
    id: null,
    config_name: '',
    executor_type: '',
    account_mode: 'external_sim',
    market_types_array: ['futures'],
    third_party_config_id: null,
    is_default: 0,
    priority_order: 0,
    description: '',
    extra: {}
  }
})

const formRules = {}

const loadData = async () => {
  loading.value = true
  try {
    const res = await getTradingInterfaceConfigs()
    const data = res.data || res
    configs.value = (data.items || [])
  } catch (e) {
    ElMessage.error('加载配置失败')
  }
  loading.value = false
}

const resetForm = () => {
  dialog.form = {
    id: null,
    config_name: '',
    executor_type: '',
    account_mode: 'external_sim',
    market_types_array: ['futures'],
    third_party_config_id: null,
    is_default: 0,
    priority_order: 0,
    description: '',
    extra: {}
  }
}

const openCreateDialog = () => {
  resetForm()
  dialog.isEdit = false
  dialog.visible = true
}

const openEditDialog = (row) => {
  dialog.isEdit = true
  let extra = row.extra_config || {}
  if (typeof extra === 'string') {
    try { extra = JSON.parse(extra) } catch (e) { extra = {} }
  }
  dialog.form = {
    id: row.id,
    config_name: row.config_name,
    executor_type: row.executor_type,
    account_mode: row.account_mode,
    market_types_array: (row.market_types || 'futures').split(',').filter(Boolean),
    third_party_config_id: row.third_party_config_id,
    is_default: row.is_default,
    priority_order: row.priority_order,
    description: row.description || '',
    extra: { ...extra }
  }
  dialog.visible = true
}

const submitDialog = async () => {
  if (!dialog.form.config_name || !dialog.form.executor_type) {
    ElMessage.warning('请填写配置名称和执行器类型')
    return
  }
  dialog.submitting = true
  try {
    const payload = {
      config_name: dialog.form.config_name,
      executor_type: dialog.form.executor_type,
      account_mode: dialog.form.account_mode,
      market_types: dialog.form.market_types_array.join(','),
      third_party_config_id: dialog.form.third_party_config_id || null,
      extra_config: dialog.form.extra || {},
      is_default: dialog.form.is_default,
      is_enabled: 1,
      priority_order: dialog.form.priority_order,
      description: dialog.form.description
    }
    if (dialog.isEdit) {
      await updateTradingInterfaceConfig(dialog.form.id, payload)
      ElMessage.success('配置已更新')
    } else {
      await createTradingInterfaceConfig(payload)
      ElMessage.success('配置已创建')
    }
    dialog.visible = false
    loadData()
  } catch (e) {
    ElMessage.error('保存失败: ' + (e.message || e))
  }
  dialog.submitting = false
}

const deleteConfig = async (id) => {
  try {
    await deleteTradingInterfaceConfig(id)
    ElMessage.success('配置已删除')
    loadData()
  } catch (e) {
    ElMessage.error('删除失败')
  }
}

const toggleEnabled = async (row) => {
  try {
    await updateTradingInterfaceConfig(row.id, { is_enabled: row.is_enabled })
    ElMessage.success(row.is_enabled ? '已启用' : '已禁用')
  } catch (e) {
    row.is_enabled = row.is_enabled ? 0 : 1
    ElMessage.error('更新失败')
  }
}

onMounted(loadData)
</script>

<style scoped>
.tic-page { display: flex; flex-direction: column; gap: 16px; }
.mb-16 { margin-bottom: 16px; }
.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}
.form-tip {
  font-size: 12px;
  color: #909399;
  margin-top: 4px;
}
</style>
