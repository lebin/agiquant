<!--
  文件名: trading-interface.vue
  相对路径: src/web/src/views/config/trading-interface.vue
  功能: 交易接口管理 — 卡片列表+添加/编辑配置+优先级降级+连接测试日志
  开源协议: AGPL-3.0
  版权与作者: Copyright (c) 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
  创建日期: 2026-06-28
-->
<template>
  <div class="trading-interface-page">
    <!-- 交易网关路由状态 -->
    <el-card shadow="never">
      <template #header>
        <div class="card-header-bar">
          <span class="card-title"><el-icon><Connection /></el-icon> 交易网关路由状态</span>
          <el-button link type="primary" size="small" @click="loadRouting" :loading="routingLoading">刷新</el-button>
        </div>
      </template>
      <el-row :gutter="16">
        <el-col :span="6" v-for="mkt in tradeMarkets" :key="mkt.key">
          <div class="route-mini">
            <div class="route-mkt-name">{{ mkt.label }}</div>
            <el-tag :type="getMktTagType(tradingRoutes[mkt.key])" size="small">{{ tradingRoutes[mkt.key] || '--' }}</el-tag>
          </div>
        </el-col>
      </el-row>
    </el-card>

    <!-- 账户模式说明 -->
    <el-alert type="info" :closable="false" show-icon title="账户模式说明" style="margin-bottom:0">
      <template #default>
        <div class="mode-explain">
          <span>🏠 <b>内置仿真</b>: 本地模拟，无需外部依赖 | </span>
          <span>🟡 <b>外部仿真</b>: 第三方模拟环境 (如CTP SimNow) | </span>
          <span>🔴 <b>实盘</b>: 真实资金交易</span>
        </div>
      </template>
    </el-alert>

    <!-- 操作栏 -->
    <div class="toolbar">
      <el-input v-model="searchText" placeholder="搜索接口名称/类型" style="width:260px" clearable prefix-icon="Search" />
      <div style="flex:1"></div>
      <el-button type="primary" @click="openAddDialog">添加接口</el-button>
      <el-button @click="loadData" :loading="loading">刷新</el-button>
    </div>

    <!-- 接口配置卡片 -->
    <div v-loading="loading">
      <div class="iface-cards" v-if="filteredInterfaces.length > 0">
        <div
          v-for="iface in filteredInterfaces"
          :key="iface.id || iface.config_name"
          class="iface-card"
          :class="{
            'status-error': iface.status === 'error' || iface.status === 'auth_failed',
            'status-disabled': iface.enabled === false
          }"
        >
          <div class="iface-card-header">
            <div class="iface-name">{{ iface.config_name || iface.name }}</div>
            <el-tag :type="iface.account_mode === 'real' ? 'danger' : 'warning'" size="small" effect="dark">
              {{ iface.account_mode === 'real' ? '🔴 实盘' : iface.account_mode === 'external_sim' ? '🟡 外部仿真' : '🏠 内置仿真' }}
            </el-tag>
          </div>
          <div class="iface-card-body">
            <div class="iface-info-row">
              <span class="label">接口类型:</span>
              <el-tag size="small" type="info">{{ iface.executor_type || iface.name }}</el-tag>
              <span v-if="iface.is_primary" class="role-badge primary">主接口</span>
              <span v-else class="role-badge backup">备用</span>
            </div>
            <div class="iface-info-row">
              <span class="label">支持市场:</span>
              <el-tag v-for="m in (iface.market_types || iface.markets || [])" :key="m" size="small" class="mr-4" type="info">{{ m }}</el-tag>
            </div>
            <div class="iface-info-row">
              <span class="label">连接状态:</span>
              <span class="status-dot" :class="getConnStatusClass(iface.status)"></span>
              <span>{{ getConnStatusText(iface.status) }}</span>
              <span v-if="iface.latency_ms" class="latency">{{ iface.latency_ms }}ms</span>
            </div>
            <div class="iface-info-row" v-if="iface.broker_id">
              <span class="label">BrokerID:</span> {{ iface.broker_id }}
            </div>
            <div class="iface-info-row" v-if="iface.active_orders !== undefined">
              <span class="label">活跃订单:</span> {{ iface.active_orders }}
              <span v-if="iface.associated_accounts !== undefined" class="ml-16">关联账户: {{ iface.associated_accounts }}</span>
            </div>
            <div class="iface-info-row" v-if="iface.last_active">
              <span class="label">最后活跃:</span> {{ iface.last_active }}
            </div>
          </div>
          <div class="iface-card-footer">
            <el-button link type="primary" size="small" @click="checkInterface(iface)"><el-icon><CircleCheck /></el-icon> 测试连接</el-button>
            <el-button link type="primary" size="small" @click="openEditDialog(iface)"><el-icon><Edit /></el-icon> 编辑</el-button>
            <el-button link type="warning" size="small" @click="toggleBackup(iface)">
              {{ iface.is_primary ? '设为备用' : '设为主' }}
            </el-button>
            <el-switch v-model="iface.enabled" size="small" @change="(v) => onToggle(iface, v)" />
            <el-button link type="danger" size="small" @click="onDelete(iface)"><el-icon><Delete /></el-icon> 删除</el-button>
          </div>
          <!-- 连接测试日志 -->
          <el-collapse v-if="iface.testLogs?.length">
            <el-collapse-item title="连接历史">
              <div class="test-log" v-for="log in iface.testLogs" :key="log.time">
                <span>{{ log.time }}</span>
                <el-tag :type="log.success ? 'success' : 'danger'" size="small">{{ log.success ? '成功' : '失败' }}</el-tag>
                <span v-if="log.latency">{{ log.latency }}ms</span>
                <span v-if="log.error" class="log-error">{{ log.error }}</span>
                <el-tag size="small" type="info">{{ log.auto ? '自动' : '手动' }}</el-tag>
              </div>
            </el-collapse-item>
          </el-collapse>
        </div>
      </div>
      <el-empty v-else-if="!loading" description="暂无交易接口配置" />
    </div>

    <!-- 降级策略配置 -->
    <el-card shadow="never">
      <template #header>
        <div class="card-header-bar">
          <span class="card-title"><el-icon><Sort /></el-icon> 降级策略配置</span>
          <el-button link type="primary" size="small" @click="resetDegradePriority">恢复默认</el-button>
        </div>
      </template>
      <el-tabs v-model="degradeTab" type="border-card" @tab-change="loadDegradeData">
        <el-tab-pane v-for="mkt in tradeMarkets" :key="mkt.key" :label="mkt.label" :name="mkt.key">
          <div class="degrade-list">
            <div v-for="(item, idx) in degradeList" :key="item.name" class="degrade-item">
              <el-icon class="drag-icon"><Rank /></el-icon>
              <span class="degrade-order">{{ idx + 1 }}</span>
              <span class="degrade-name">{{ item.name }}</span>
              <el-switch v-model="item.enabled" size="small" @change="saveDegrade" />
            </div>
          </div>
        </el-tab-pane>
      </el-tabs>
    </el-card>

    <!-- 添加/编辑弹窗 -->
    <el-dialog
      v-model="editDialog.visible"
      :title="editDialog.isNew ? '添加交易接口' : `编辑 - ${editDialog.configName}`"
      width="580px"
      destroy-on-close
      top="5vh"
    >
      <el-steps :active="editDialog.step" finish-status="success" simple style="margin-bottom:20px">
        <el-step title="基本配置" />
        <el-step title="接口参数" />
        <el-step title="测试保存" />
      </el-steps>

      <!-- Step 1 -->
      <div v-if="editDialog.step === 0">
        <el-form label-width="100px">
          <el-form-item label="配置名称" required>
            <el-input v-model="editDialog.configName" placeholder="如：CTP 实盘 - 中信期货" />
          </el-form-item>
          <el-form-item label="接口类型" required>
            <el-select v-model="editDialog.executorType" placeholder="选择接口类型" style="width:100%" filterable @change="onExecTypeSelect">
              <el-option v-for="t in executorTypes" :key="t" :label="t" :value="t" />
            </el-select>
          </el-form-item>
          <el-form-item label="账户模式" required>
            <el-radio-group v-model="editDialog.accountMode">
              <el-radio label="external_sim">🟡 外部仿真</el-radio>
              <el-radio label="real">🔴 实盘</el-radio>
            </el-radio-group>
          </el-form-item>
          <el-form-item label="主备角色">
            <el-radio-group v-model="editDialog.isPrimary">
              <el-radio :label="true">主接口</el-radio>
              <el-radio :label="false">备用接口</el-radio>
            </el-radio-group>
          </el-form-item>
        </el-form>
        <div class="footer-right">
          <el-button @click="editDialog.visible = false">取消</el-button>
          <el-button type="primary" @click="editDialog.step = 1">下一步</el-button>
        </div>
      </div>

      <!-- Step 2 -->
      <div v-if="editDialog.step === 1">
        <el-form label-width="100px">
          <el-form-item v-for="field in editDialog.configFields" :key="field.key" :label="field.label">
            <el-input
              v-if="!field.type || field.type === 'text'"
              v-model="editDialog.configData[field.key]"
              :placeholder="field.default || ''"
            />
            <el-input
              v-else-if="field.type === 'password'"
              v-model="editDialog.configData[field.key]"
              type="password" show-password
              :placeholder="field.default || ''"
            />
            <el-input
              v-else-if="field.type === 'textarea'"
              v-model="editDialog.configData[field.key]"
              type="textarea" :rows="3"
              :placeholder="field.default || ''"
            />
          </el-form-item>
          <el-form-item label="备注">
            <el-input v-model="editDialog.remark" type="textarea" :rows="2" />
          </el-form-item>
        </el-form>
        <el-empty v-if="editDialog.configFields.length === 0" description="此接口无需额外配置" />
        <div class="footer-right">
          <el-button @click="editDialog.step = 0">上一步</el-button>
          <el-button type="primary" @click="editDialog.step = 2">下一步</el-button>
        </div>
      </div>

      <!-- Step 3 -->
      <div v-if="editDialog.step === 2">
        <el-alert
          v-if="editDialog.testResult"
          :title="editDialog.testResult.message"
          :type="editDialog.testResult.success ? 'success' : 'error'"
          show-icon :closable="false"
          style="margin-bottom:16px"
        >
          <template v-if="editDialog.testResult.success">
            <div>延迟: {{ editDialog.testResult.latency_ms }}ms</div>
            <div v-if="editDialog.testResult.accountInfo">账户: {{ editDialog.testResult.accountInfo }}</div>
          </template>
        </el-alert>
        <div class="config-summary">
          <div><b>名称:</b> {{ editDialog.configName }}</div>
          <div><b>类型:</b> {{ editDialog.executorType }}</div>
          <div><b>模式:</b> {{ editDialog.accountMode === 'real' ? '实盘' : '外部仿真' }}</div>
          <div><b>角色:</b> {{ editDialog.isPrimary ? '主接口' : '备用' }}</div>
          <div v-for="field in editDialog.configFields" :key="'s-'+field.key">
            <b>{{ field.label }}:</b> {{ editDialog.configData[field.key] || '-' }}
          </div>
        </div>
        <div class="footer-right">
          <el-button @click="editDialog.step = 1">上一步</el-button>
          <el-button type="success" @click="testConnection" :loading="editDialog.testing">测试连接</el-button>
          <el-button type="primary" @click="saveConfig" :loading="editDialog.saving">保存</el-button>
        </div>
      </div>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted } from 'vue'
import {
  getTradingInterfaceList, checkTradingInterface, saveTradingInterfaceConfig,
  getTradingInterfaceConfigTemplate, getTradingInterfaceConfigs,
  createTradingInterfaceConfig, updateTradingInterfaceConfig, deleteTradingInterfaceConfig,
  getGatewayPriorities, saveGatewayPriorities, getGatewayRoutingStatus,
  getGatewayDefaultPriorities, resetGatewayPriorities
} from '../../api'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Connection, CircleCheck, Edit, Delete, Sort, Rank, Search, Warning } from '@element-plus/icons-vue'

const tradeMarkets = [
  { key: 'futures', label: '期货' },
  { key: 'stock', label: '股票' },
  { key: 'fund', label: '基金' },
  { key: 'option', label: '期权' },
]
const executorTypes = ['CTP', 'TqSdk', 'XtQuant', 'MyQuant', 'Futu', 'IB', 'Tiger', 'OES']

const loading = ref(false)
const routingLoading = ref(false)
const interfaces = ref([])
const tradingRoutes = ref({})
const searchText = ref('')
const degradeTab = ref('futures')
const degradeList = ref([])

const editDialog = reactive({
  visible: false, isNew: true, step: 0, configName: '', executorType: '',
  accountMode: 'external_sim', isPrimary: true, configFields: [], configData: {},
  remark: '', testResult: null, testing: false, saving: false,
})

const filteredInterfaces = computed(() => {
  if (!searchText.value) return interfaces.value
  const kw = searchText.value.toLowerCase()
  return interfaces.value.filter(i => {
    const name = (i.config_name || i.name || '').toLowerCase()
    const type = (i.executor_type || i.name || '').toLowerCase()
    return name.includes(kw) || type.includes(kw)
  })
})

const getConnStatusClass = (s) => {
  const m = { connected: 'healthy', disconnected: 'error', auth_failed: 'degraded', error: 'error', unknown: 'unknown' }
  return m[s] || 'unknown'
}
const getConnStatusText = (s) => {
  const m = { connected: '已连接', disconnected: '已断开', auth_failed: '认证失败', error: '异常', unknown: '未知' }
  return m[s] || s || '未知'
}
const getMktTagType = (name) => {
  if (!name || name === 'builtin') return 'info'
  if (name === 'none') return 'danger'
  return 'success'
}

const loadData = async () => {
  loading.value = true
  try {
    const [tiRes, configsRes] = await Promise.all([
      getTradingInterfaceList().catch(() => ({ data: { items: [] } })),
      getTradingInterfaceConfigs().catch(() => ({ data: { items: [] } }))
    ])
    const sysData = (tiRes?.data?.data || tiRes?.data || tiRes) || {}
    const sysList = sysData?.items || []
    const confData = (configsRes?.data?.data || configsRes?.data || configsRes) || {}
    const configs = confData?.items || []
    interfaces.value = [
      ...configs.map(c => ({
        ...c, id: c.id, config_name: c.config_name, executor_type: c.executor_type,
        account_mode: c.account_mode, market_types: c.market_types || [],
        is_primary: c.is_primary !== false, enabled: c.is_enabled !== false,
        status: c.status || 'disconnected', testLogs: [],
      })),
      ...sysList.filter(s => !configs.find(c => c.executor_type === s.name)).map(s => ({
        ...s, config_name: s.name, executor_type: s.name,
        account_mode: 'external_sim', markets: s.markets || [],
        is_primary: true, enabled: true, status: s.status || 'disconnected', testLogs: [],
      }))
    ]
  } catch (e) { /* ignore */ }
  loading.value = false
}
const loadRouting = async () => {
  routingLoading.value = true
  try {
    const res = await getGatewayRoutingStatus()
    tradingRoutes.value = res.data?.trading?.active_routes || {}
  } catch (e) { /* ignore */ }
  routingLoading.value = false
}
const checkInterface = async (iface) => {
  const name = iface.executor_type || iface.name
  try {
    const res = await checkTradingInterface(name)
    const data = res.data || res
    iface.status = 'connected'
    iface.latency_ms = data.latency_ms
    if (!iface.testLogs) iface.testLogs = []
    iface.testLogs.unshift({ time: new Date().toLocaleString(), success: true, latency: data.latency_ms, error: null, auto: false })
    ElMessage.success(`${name} 检测正常`)
    loadData()
  } catch (e) {
    iface.status = 'error'
    if (!iface.testLogs) iface.testLogs = []
    iface.testLogs.unshift({ time: new Date().toLocaleString(), success: false, error: e.message || '连接失败', auto: false })
    ElMessage.error(`${name} 检测失败`)
  }
}
const onToggle = async (iface, val) => {
  try {
    if (!iface.id) {
      ElMessage.info('此接口为系统注册接口，无法禁用')
      iface.enabled = !val
      return
    }
    await updateTradingInterfaceConfig(iface.id, { is_enabled: val ? 1 : 0 })
    ElMessage.success(val ? '已启用' : '已禁用')
  } catch (e) {
    iface.enabled = !val
    ElMessage.error('操作失败')
  }
}
const toggleBackup = async (iface) => {
  if (!iface.id) { ElMessage.info('系统注册接口无法修改角色'); return }
  try {
    await updateTradingInterfaceConfig(iface.id, { is_primary: !iface.is_primary ? 1 : 0 })
    iface.is_primary = !iface.is_primary
    ElMessage.success(`已切换为${iface.is_primary ? '主' : '备用'}接口`)
  } catch (e) { ElMessage.error('操作失败') }
}
const onDelete = async (iface) => {
  if (!iface.id) { ElMessage.info('系统注册接口无法删除'); return }
  try {
    await ElMessageBox.confirm(`确认删除 "${iface.config_name}"？如有关联账户将警告`, '确认删除', { type: 'warning' })
    await deleteTradingInterfaceConfig(iface.id)
    ElMessage.success('已删除')
    loadData()
  } catch (e) { if (e !== 'cancel') ElMessage.error('删除失败') }
}

// 添加/编辑弹窗
const openAddDialog = () => {
  Object.assign(editDialog, {
    visible: true, isNew: true, step: 0, configName: '', executorType: '',
    accountMode: 'external_sim', isPrimary: true, configFields: [], configData: {},
    remark: '', testResult: null, testing: false, saving: false,
  })
}
const openEditDialog = async (iface) => {
  editDialog.visible = true; editDialog.isNew = false; editDialog.step = 1
  editDialog.configName = iface.config_name || iface.name || ''
  editDialog.executorType = iface.executor_type || iface.name || ''
  editDialog.accountMode = iface.account_mode || 'external_sim'
  editDialog.isPrimary = iface.is_primary !== false
  editDialog.testResult = null; editDialog.testing = false; editDialog.saving = false
  try {
    const res = await getTradingInterfaceConfigTemplate(editDialog.executorType)
    editDialog.configFields = (res.data || res)?.fields || []
    editDialog.configData = {}
  } catch (e) { editDialog.configFields = []; editDialog.configData = {} }
}
const onExecTypeSelect = async (val) => {
  if (!val) { editDialog.configFields = []; editDialog.configData = {}; return }
  try {
    const res = await getTradingInterfaceConfigTemplate(val)
    editDialog.configFields = (res.data || res)?.fields || []
    editDialog.configData = {}
  } catch (e) { editDialog.configFields = []; editDialog.configData = {} }
}
const testConnection = async () => {
  editDialog.testing = true
  try {
    const res = await checkTradingInterface(editDialog.executorType)
    editDialog.testResult = { success: true, message: '连接成功', latency_ms: (res.data || res)?.latency_ms || 0 }
  } catch (e) {
    editDialog.testResult = { success: false, message: '连接失败: ' + (e.message || e) }
  }
  editDialog.testing = false
}
const saveConfig = async () => {
  editDialog.saving = true
  try {
    const payload = {
      config_name: editDialog.configName,
      executor_type: editDialog.executorType,
      account_mode: editDialog.accountMode,
      is_primary: editDialog.isPrimary ? 1 : 0,
      is_enabled: 1,
      ...editDialog.configData,
    }
    if (editDialog.isNew) {
      await createTradingInterfaceConfig(payload)
    }
    ElMessage.success('配置已保存')
    editDialog.visible = false
    loadData()
  } catch (e) { ElMessage.error('保存失败: ' + (e.message || e)) }
  editDialog.saving = false
}

// 降级策略
const loadDegradeData = async () => {
  try {
    const res = await getGatewayPriorities({ gateway_type: 'trading', market_type: degradeTab.value, usage_type: 'trade' })
    const data = res.data || res
    if (data?.items?.length) {
      degradeList.value = data.items.sort((a,b) => a.priority_order - b.priority_order)
        .map(i => ({ name: i.source_name, enabled: i.is_enabled === 1 }))
    } else {
      const defRes = await getGatewayDefaultPriorities({ gateway_type: 'trading' })
      const def = defRes.data || defRes
      degradeList.value = (def.trade || {})[degradeTab.value]?.map((n, i) => ({ name: n, enabled: true })) || []
    }
  } catch (e) { /* ignore */ }
}
const saveDegrade = async () => {
  try {
    await saveGatewayPriorities({
      gateway_type: 'trading', market_type: degradeTab.value, usage_type: 'trade',
      items: degradeList.value.map((item, idx) => ({
        source_name: item.name, priority_order: idx, is_enabled: item.enabled ? 1 : 0
      }))
    })
  } catch (e) { /* ignore */ }
}
const resetDegradePriority = async () => {
  try {
    await ElMessageBox.confirm('确认恢复默认降级策略？', '确认', { type: 'warning' })
    await resetGatewayPriorities({ gateway_type: 'trading', market_type: degradeTab.value, usage_type: 'trade' })
    ElMessage.success('已恢复')
    loadDegradeData()
  } catch (e) { if (e !== 'cancel') ElMessage.error('重置失败') }
}

onMounted(() => { loadData(); loadRouting(); loadDegradeData() })
</script>

<style scoped>
.trading-interface-page { display: flex; flex-direction: column; gap: 16px; padding: 4px; }
.mr-4 { margin-right: 4px; }
.ml-16 { margin-left: 16px; }
.card-header-bar { display: flex; justify-content: space-between; align-items: center; }
.card-title { font-size: 15px; font-weight: 600; display: flex; align-items: center; gap: 6px; }

.route-mini { text-align: center; padding: 4px 0; display: flex; flex-direction: column; align-items: center; gap: 4px; }
.route-mkt-name { font-size: 12px; color: #909399; }

.mode-explain { font-size: 13px; line-height: 1.8; }

.toolbar { display: flex; gap: 8px; align-items: center; }

.iface-cards { display: flex; flex-wrap: wrap; gap: 16px; }
.iface-card {
  width: calc(50% - 8px); min-width: 360px; border: 1px solid #ebeef5;
  border-radius: 8px; overflow: hidden; background: #fff; transition: box-shadow 0.2s;
}
.iface-card:hover { box-shadow: 0 2px 12px rgba(0,0,0,0.08); }
.iface-card.status-error { border-color: #fde2e2; }
.iface-card.status-disabled { opacity: 0.55; }
.iface-card-header {
  display: flex; justify-content: space-between; align-items: center;
  padding: 12px 16px; background: #fafafa; border-bottom: 1px solid #ebeef5;
}
.iface-name { font-size: 16px; font-weight: 600; color: #303133; }
.iface-card-body { padding: 12px 16px; }
.iface-info-row {
  font-size: 13px; color: #606266; margin-bottom: 6px; display: flex; align-items: center; gap: 6px; flex-wrap: wrap;
}
.iface-info-row .label { color: #909399; min-width: 64px; }
.status-dot { width: 8px; height: 8px; border-radius: 50%; display: inline-block; }
.status-dot.healthy { background: #67c23a; box-shadow: 0 0 4px #67c23a; }
.status-dot.degraded { background: #e6a23c; }
.status-dot.error { background: #f56c6c; }
.status-dot.unknown { background: #909399; }
.latency { color: #909399; font-size: 12px; }
.role-badge { font-size: 12px; padding: 1px 6px; border-radius: 4px; }
.role-badge.primary { background: #ecf5ff; color: #409EFF; }
.role-badge.backup { background: #fdf6ec; color: #e6a23c; }
.iface-card-footer {
  padding: 8px 16px; display: flex; gap: 4px; align-items: center; flex-wrap: wrap;
  border-top: 1px solid #ebeef5; background: #fafafa;
}
.test-log { display: flex; gap: 8px; align-items: center; font-size: 12px; padding: 3px 0; color: #606266; }
.log-error { color: #f56c6c; }

.degrade-list { display: flex; flex-direction: column; gap: 4px; max-height: 300px; overflow-y: auto; }
.degrade-item {
  display: flex; align-items: center; gap: 10px; padding: 7px 12px; border: 1px solid #ebeef5;
  border-radius: 6px; background: #fff; transition: background 0.2s;
}
.degrade-item:hover { background: #f5f7fa; }
.drag-icon { color: #c0c4cc; font-size: 16px; cursor: grab; }
.degrade-order {
  width: 22px; height: 22px; border-radius: 50%; background: #409EFF; color: #fff;
  font-size: 12px; display: flex; align-items: center; justify-content: center; flex-shrink: 0;
}
.degrade-name { flex: 1; font-size: 14px; font-weight: 500; }

.footer-right { display: flex; justify-content: flex-end; gap: 8px; margin-top: 16px; }
.config-summary { font-size: 13px; line-height: 2; color: #606266; }
</style>
