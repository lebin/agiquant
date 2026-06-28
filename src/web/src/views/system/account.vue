<!--
  文件名: account.vue
  相对路径: src/web/src/views/system/account.vue
  功能: 资金账户管理 — 含账户模式（内置仿真/外部仿真/实盘）和交易接口配置绑定
  开源协议: AGPL-3.0
  版权与作者: Copyright (c) 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
  创建日期: 2026-06-27 / 更新: 2026-06-28
-->
<template>
  <div class="account-page">
    <!-- 说明 -->
    <el-card class="mb-16">
      <el-alert type="info" :closable="false" show-icon>
        <template #title>
          <strong>内置仿真账户</strong>（account_mode=builtin_sim）：完全在本地模拟交易，不需要配置任何第三方接口。<br>
          <strong>外部仿真账户</strong>（account_mode=external_sim）：通过第三方仿真接口交易（如SimNow CTP），需关联交易接口配置。<br>
          <strong>实盘账户</strong>（account_mode=real）：通过第三方实盘接口交易，需关联交易接口配置。
        </template>
      </el-alert>
    </el-card>

    <el-card header="账户管理">
      <template #header>
        <div class="card-header">
          <span>资金账户列表</span>
          <el-button type="primary" size="small" @click="openCreateDialog">新增账户</el-button>
        </div>
      </template>
      <el-table :data="items" v-loading="loading" stripe>
        <el-table-column prop="name" label="名称" width="140" />
        <el-table-column label="账户模式" width="120" align="center">
          <template #default="{ row }">
            <el-tag :type="getModeTag(row.account_mode)" size="small">
              {{ getModeText(row.account_mode) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="broker" label="券商" width="100" />
        <el-table-column prop="account_type" label="市场" width="80" />
        <el-table-column label="关联接口配置" min-width="160">
          <template #default="{ row }">
            <template v-if="row.account_mode === 'builtin_sim'">
              <el-tag size="small" type="info">内置仿真（无需配置）</el-tag>
            </template>
            <template v-else-if="row.trading_interface_config_id">
              <el-tag size="small" type="success">
                <template v-if="getConfigName(row.trading_interface_config_id)">
                  {{ getConfigName(row.trading_interface_config_id) }}
                </template>
                <template v-else>ID: {{ row.trading_interface_config_id }}</template>
              </el-tag>
            </template>
            <template v-else>
              <el-tag size="small" type="danger">未配置交易接口</el-tag>
            </template>
          </template>
        </el-table-column>
        <el-table-column prop="balance" label="余额" width="120" />
        <el-table-column label="状态" width="80" align="center">
          <template #default="{ row }">
            <el-tag :type="row.status === 'active' ? 'success' : 'info'" size="small">{{ row.status }}</el-tag>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <!-- 创建对话框 -->
    <el-dialog v-model="dialog.visible" title="新增资金账户" width="550px" destroy-on-close>
      <el-form :model="dialog.form" label-width="130px">
        <el-form-item label="账户名称" required>
          <el-input v-model="dialog.form.name" placeholder="如：我的仿真账户" />
        </el-form-item>
        <el-form-item label="账户模式" required>
          <el-radio-group v-model="dialog.form.account_mode" @change="onModeChange">
            <el-radio value="builtin_sim">内置仿真</el-radio>
            <el-radio value="external_sim">外部仿真</el-radio>
            <el-radio value="real">实盘</el-radio>
          </el-radio-group>
        </el-form-item>
        <el-form-item label="市场类型" required>
          <el-select v-model="dialog.form.account_type">
            <el-option value="futures" label="期货" />
            <el-option value="stock" label="股票" />
            <el-option value="fund" label="基金" />
            <el-option value="option" label="期权" />
            <el-option value="forex" label="外汇" />
            <el-option value="crypto" label="数字货币" />
          </el-select>
        </el-form-item>
        <el-form-item label="券商">
          <el-input v-model="dialog.form.broker" placeholder="如：中信期货、东方财富" />
        </el-form-item>
        <el-form-item v-if="dialog.form.account_mode !== 'builtin_sim'" label="关联交易接口配置" required>
          <el-select v-model="dialog.form.trading_interface_config_id" placeholder="选择已创建的交易接口配置" style="width:100%">
            <el-option v-for="c in filteredConfigs" :key="c.id"
              :label="`${c.config_name} (${c.executor_type.toUpperCase()} / ${c.account_mode === 'real' ? '实盘' : '仿真'})`"
              :value="c.id" />
          </el-select>
          <div class="form-tip">请先在"配置管理 → 交易接口配置"页面创建对应配置</div>
        </el-form-item>
        <el-form-item label="初始资金">
          <el-input-number v-model="dialog.form.initial_capital" :min="0" :step="10000" style="width:100%" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialog.visible = false">取消</el-button>
        <el-button type="primary" @click="submitDialog" :loading="dialog.submitting">创建</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted } from 'vue'
import { getAccountList, getTradingInterfaceConfigs } from '../../api'
import request from '../../api/request'
import { ElMessage } from 'element-plus'

const loading = ref(false)
const items = ref([])
const ticConfigs = ref([])

const dialog = reactive({
  visible: false,
  submitting: false,
  form: {
    name: '',
    account_mode: 'builtin_sim',
    account_type: 'futures',
    broker: '',
    trading_interface_config_id: null,
    initial_capital: 100000
  }
})

const filteredConfigs = computed(() => {
  return ticConfigs.value.filter(c =>
    c.account_mode === dialog.form.account_mode && c.is_enabled
  )
})

const getModeTag = (mode) => {
  return mode === 'real' ? 'danger' : mode === 'external_sim' ? 'warning' : 'info'
}
const getModeText = (mode) => {
  return mode === 'real' ? '实盘' : mode === 'external_sim' ? '外部仿真' : '内置仿真'
}

const getConfigName = (id) => {
  const c = ticConfigs.value.find(c => c.id === id)
  return c ? c.config_name : null
}

const loadData = async () => {
  loading.value = true
  try {
    const [accRes, ticRes] = await Promise.all([
      getAccountList({ page: 1, page_size: 100 }),
      getTradingInterfaceConfigs()
    ])
    items.value = (accRes.data?.items || [])
    ticConfigs.value = (ticRes.data?.items || [])
  } catch (e) { /* ignore */ }
  loading.value = false
}

const onModeChange = () => {
  if (dialog.form.account_mode === 'builtin_sim') {
    dialog.form.trading_interface_config_id = null
  }
}

const openCreateDialog = async () => {
  dialog.form = {
    name: '',
    account_mode: 'builtin_sim',
    account_type: 'futures',
    broker: '',
    trading_interface_config_id: null,
    initial_capital: 100000
  }
  if (ticConfigs.value.length === 0) {
    try {
      const res = await getTradingInterfaceConfigs()
      ticConfigs.value = (res.data?.items || [])
    } catch (e) { /* ignore */ }
  }
  dialog.visible = true
}

const submitDialog = async () => {
  if (!dialog.form.name || !dialog.form.account_type) {
    ElMessage.warning('请填写账户名称和市场类型')
    return
  }
  if (dialog.form.account_mode !== 'builtin_sim' && !dialog.form.trading_interface_config_id) {
    ElMessage.warning('外部仿真/实盘账户必须关联交易接口配置')
    return
  }
  dialog.submitting = true
  try {
    await request.post('/account/', {
      name: dialog.form.name,
      account_type: dialog.form.account_type,
      account_mode: dialog.form.account_mode,
      broker: dialog.form.broker,
      trading_interface_config_id: dialog.form.trading_interface_config_id,
      initial_capital: dialog.form.initial_capital
    })
    ElMessage.success('账户创建成功')
    dialog.visible = false
    loadData()
  } catch (e) {
    ElMessage.error('创建失败: ' + (e.response?.data?.detail || e.message || e))
  }
  dialog.submitting = false
}

onMounted(loadData)
</script>

<style scoped>
.account-page { display: flex; flex-direction: column; gap: 16px; }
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
