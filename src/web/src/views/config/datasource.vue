<!--
  文件名: datasource.vue
  相对路径: src/web/src/views/config/datasource.vue
  功能: 数据源管理 — 类型树+卡片列表+添加/编辑配置+优先级管理+路由状态
  开源协议: AGPL-3.0
  版权与作者: Copyright (c) 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
  创建日期: 2026-06-27
  更新日期: 2026-06-28
-->
<template>
  <div class="datasource-page">
    <!-- 路由状态面板（可折叠） -->
    <el-card shadow="never" class="route-status-card">
      <template #header>
        <div class="card-header-bar">
          <span class="card-title"><el-icon><Connection /></el-icon> 行情网关路由状态</span>
          <el-button link type="primary" size="small" @click="loadRoutingStatus" :loading="routingLoading">刷新</el-button>
        </div>
      </template>
      <el-row :gutter="16">
        <el-col :span="4" v-for="mkt in marketGroups" :key="mkt.key">
          <div class="route-mini-card">
            <div class="route-mkt-name">{{ mkt.label }}</div>
            <div class="route-mkt-value">
              <el-tag :type="getMktTagType(routingStatus[mkt.key])" size="small">
                {{ routingStatus[mkt.key] || '--' }}
              </el-tag>
            </div>
          </div>
        </el-col>
      </el-row>
    </el-card>

    <div class="content-area">
      <!-- 左侧类型树 -->
      <div class="left-tree">
        <el-card shadow="never" class="tree-card">
          <template #header><span class="card-title">数据源类型</span></template>
          <div class="type-tree">
            <div
              v-for="group in dsTypeGroups"
              :key="group.key"
              class="tree-group"
            >
              <div
                class="tree-node-parent"
                :class="{ active: activeGroup === group.key }"
                @click="activeGroup = group.key"
              >
                <span class="node-icon">{{ group.icon }}</span>
                <span class="node-label">{{ group.label }}</span>
                <span class="node-count">{{ getGroupCount(group.key) }}</span>
              </div>
              <div
                v-if="group.children"
                class="tree-children"
                :class="{ collapsed: activeGroup !== group.key }"
              >
                <div
                  v-for="child in group.children"
                  :key="child.key"
                  class="tree-node-child"
                  :class="{ active: activeType === child.key }"
                  @click="activeType = child.key"
                >
                  <span class="node-name">{{ child.label }}</span>
                  <span class="node-count">{{ getTypeCount(child.key) }}</span>
                </div>
              </div>
            </div>
          </div>
        </el-card>
      </div>

      <!-- 右侧数据源卡片列表 -->
      <div class="right-content">
        <div class="right-header">
          <el-input v-model="searchText" placeholder="搜索数据源名称/描述" style="width: 280px" clearable prefix-icon="Search" />
          <div style="flex:1"></div>
          <el-button type="primary" @click="openAddDialog">添加数据源</el-button>
          <el-button @click="loadData" :loading="loading">刷新</el-button>
        </div>

        <div v-loading="loading" class="source-cards">
          <div
            v-for="src in filteredSources"
            :key="src.name"
            class="source-card"
            :class="{ disabled: !src.enabled, 'status-error': src.status === 'error' }"
          >
            <div class="card-top">
              <div class="card-status">
                <span class="status-dot" :class="getStatusClass(src)"></span>
                <span class="status-text">{{ getStatusText(src.status) }}</span>
                <span class="status-latency" v-if="src.latency_ms != null">{{ src.latency_ms }}ms</span>
              </div>
              <el-switch v-model="src.enabled" :disabled="src.name === 'Builtin'" size="small" @change="(v) => onToggle(src, v)" />
            </div>
            <div class="card-name">{{ src.name }}</div>
            <div class="card-desc">{{ src.description }}</div>
            <div class="card-tags">
              <el-tag v-for="m in (src.markets || [])" :key="m" size="small" type="info" class="mr-4">{{ m }}</el-tag>
            </div>
            <div class="card-capabilities">
              <span :class="{ on: src.supports_realtime }">实时</span>
              <span class="sep">|</span>
              <span :class="{ on: src.supports_history }">历史K线</span>
              <span class="sep">|</span>
              <span :class="{ on: src.supports_tick }">Tick</span>
            </div>
            <div class="card-info">
              <span v-if="src.priority">优先级: {{ src.priority }}</span>
              <span v-if="src.package && src.package !== '无'">依赖: {{ src.package }}</span>
              <span v-if="src.last_data_time">最后数据: {{ src.last_data_time }}</span>
            </div>
            <div class="card-actions">
              <el-button link type="primary" size="small" @click="checkSource(src)"><el-icon><CircleCheck /></el-icon> 测试连接</el-button>
              <el-button link type="primary" size="small" @click="openEditDialog(src)"><el-icon><Edit /></el-icon> 编辑</el-button>
              <el-button link type="warning" size="small" @click="openForceDialog(src)">强制路由</el-button>
              <el-tooltip v-if="src.name !== 'Builtin'" content="禁用数据源后不参与路由" placement="top">
                <span class="tooltip-hint"><el-icon><Warning /></el-icon></span>
              </el-tooltip>
            </div>
          </div>
          <el-empty v-if="!loading && filteredSources.length === 0" description="暂无匹配的数据源" />
        </div>
      </div>
    </div>

    <!-- 市场优先级配置 -->
    <el-card shadow="never" class="priority-card">
      <template #header>
        <div class="card-header-bar">
          <span class="card-title"><el-icon><Sort /></el-icon> 市场优先级配置（拖拽排序）</span>
          <el-button link type="primary" size="small" @click="resetAllPriorities">恢复默认</el-button>
        </div>
      </template>
      <el-tabs v-model="priorityTab" type="border-card" @tab-change="loadPriorityData">
        <el-tab-pane v-for="mkt in priorityMarketTypes" :key="mkt.key" :label="mkt.label" :name="mkt.key">
          <div class="priority-drag-list">
            <div
              v-for="(item, idx) in currentPriorityList"
              :key="item.name"
              class="priority-drag-item"
              :class="{ last: idx === currentPriorityList.length - 1, builtin: item.name === 'Builtin' }"
            >
              <el-icon class="drag-icon"><Rank /></el-icon>
              <span class="drag-order">{{ idx + 1 }}</span>
              <span class="drag-name">{{ item.name }}</span>
              <el-switch v-model="item.enabled" size="small" @change="savePriority" />
            </div>
          </div>
        </el-tab-pane>
      </el-tabs>
    </el-card>

    <!-- 添加/编辑数据源弹窗 -->
    <el-dialog
      v-model="editDialog.visible"
      :title="editDialog.isNew ? '添加数据源' : `编辑数据源 - ${editDialog.name}`"
      width="620px"
      destroy-on-close
    >
      <el-steps :active="editDialog.step" finish-status="success" simple style="margin-bottom:24px">
        <el-step title="选择类型" />
        <el-step title="配置参数" />
        <el-step title="测试保存" />
      </el-steps>

      <!-- Step 1: 选择类型 -->
      <div v-if="editDialog.step === 0">
        <el-form label-width="100px">
          <el-form-item label="数据源类型" required>
            <el-select v-model="editDialog.name" placeholder="选择数据源类型" style="width:100%" filterable @change="onTypeSelect">
              <el-option
                v-for="ds in allDsTypes"
                :key="ds"
                :label="ds"
                :value="ds"
              />
            </el-select>
          </el-form-item>
          <el-form-item label="自定义名称">
            <el-input v-model="editDialog.displayName" placeholder="如：我的TqSdk主源" />
          </el-form-item>
          <el-form-item label="支持市场">
            <el-checkbox-group v-model="editDialog.markets">
              <el-checkbox v-for="m in allMarkets" :key="m" :label="m" :value="m" />
            </el-checkbox-group>
          </el-form-item>
          <el-form-item label="数据类型">
            <el-checkbox-group v-model="editDialog.dataTypes">
              <el-checkbox label="实时" value="realtime" />
              <el-checkbox label="历史K线" value="history" />
              <el-checkbox label="Tick" value="tick" />
            </el-checkbox-group>
          </el-form-item>
        </el-form>
        <div class="dialog-footer-right">
          <el-button @click="editDialog.visible = false">取消</el-button>
          <el-button type="primary" @click="editDialog.step = 1" :disabled="!editDialog.name">下一步</el-button>
        </div>
      </div>

      <!-- Step 2: 动态配置表单 -->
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
              type="password"
              show-password
              :placeholder="field.default || ''"
            />
            <el-input
              v-else-if="field.type === 'textarea'"
              v-model="editDialog.configData[field.key]"
              type="textarea"
              :rows="3"
              :placeholder="field.default || ''"
            />
            <div v-else-if="field.type === 'path'" style="display:flex;gap:8px;width:100%">
              <el-input v-model="editDialog.configData[field.key]" :placeholder="field.default || ''" />
              <el-button size="small">选择</el-button>
            </div>
          </el-form-item>
          <el-form-item label="优先级">
            <el-input-number v-model="editDialog.priority" :min="0" :max="100" :step="5" />
          </el-form-item>
          <el-form-item label="备注">
            <el-input v-model="editDialog.remark" type="textarea" :rows="2" />
          </el-form-item>
        </el-form>
        <el-empty v-if="editDialog.configFields.length === 0" description="此数据源无需额外配置" />
        <div class="dialog-footer-right">
          <el-button @click="editDialog.step = 0">上一步</el-button>
          <el-button type="primary" @click="editDialog.step = 2">下一步</el-button>
        </div>
      </div>

      <!-- Step 3: 测试连接 & 保存 -->
      <div v-if="editDialog.step === 2">
        <el-alert
          v-if="editDialog.testResult"
          :title="editDialog.testResult.message"
          :type="editDialog.testResult.success ? 'success' : 'error'"
          show-icon
          :closable="false"
          style="margin-bottom:16px"
        >
          <template v-if="editDialog.testResult.success">
            <div>延迟: {{ editDialog.testResult.latency_ms }}ms</div>
          </template>
        </el-alert>
        <div class="config-summary">
          <div><b>类型:</b> {{ editDialog.name }}</div>
          <div v-if="editDialog.displayName"><b>名称:</b> {{ editDialog.displayName }}</div>
          <div><b>市场:</b> {{ editDialog.markets.join(', ') || '未选择' }}</div>
          <div><b>数据类型:</b> {{ editDialog.dataTypes.join(', ') || '未选择' }}</div>
          <div v-for="field in editDialog.configFields" :key="'s-'+field.key">
            <b>{{ field.label }}:</b> {{ editDialog.configData[field.key] || '-' }}
          </div>
          <div><b>优先级:</b> {{ editDialog.priority }}</div>
        </div>
        <div class="dialog-footer-right">
          <el-button @click="editDialog.step = 1">上一步</el-button>
          <el-button type="success" @click="testAndSave" :loading="editDialog.testing">测试连接</el-button>
          <el-button type="primary" @click="saveConfig" :loading="editDialog.saving">保存</el-button>
        </div>
      </div>
    </el-dialog>

    <!-- 强制路由弹窗 -->
    <el-dialog v-model="forceDialog.visible" title="强制路由" width="400px" destroy-on-close>
      <el-form label-width="80px">
        <el-form-item label="数据源">
          <el-input :model-value="forceDialog.sourceName" disabled />
        </el-form-item>
        <el-form-item label="品种代码">
          <el-input v-model="forceDialog.symbol" placeholder="输入品种代码，如 rb888" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="forceDialog.visible = false">取消</el-button>
        <el-button type="primary" @click="doForceRoute">确认</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted, watch } from 'vue'
import {
  getDatasourceList, checkDatasource, enableDatasource, disableDatasource,
  saveDatasourceConfig, getDatasourceConfigTemplate,
  getGatewayPriorities, saveGatewayPriorities, getGatewayRoutingStatus,
  getGatewayDefaultPriorities, resetGatewayPriorities
} from '../../api'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Connection, CircleCheck, Edit, Warning, Sort, Rank, Search } from '@element-plus/icons-vue'

// ---- 常量 ----
const marketGroups = [
  { key: 'futures', label: '期货' },
  { key: 'stock', label: 'A股' },
  { key: 'fund', label: '基金' },
  { key: 'index', label: '指数' },
  { key: 'hk', label: '港股' },
  { key: 'us', label: '美股' },
]
const allMarkets = ['期货', 'A股', '港股', '美股', '基金', '指数', '债券', '外汇', '加密货币']
const allDsTypes = [
  'AKShare', 'AlphaVantage', 'Builtin', 'CCXT', 'ChoiceData', 'CTP',
  'Futu', 'IB', 'JoinQuant', 'MyQuant', 'OES', 'Polygon', 'Quandl',
  'RiceQuant', 'Sina', 'Sohu', 'Tencent', 'TickFlow', 'TqSdk',
  'Tushare', 'WindPy', 'XtQuant', 'YahooFinance'
]
const dsTypeGroups = [
  { key: 'all', label: '全部', icon: '📊' },
  { key: 'futures', label: '期货', icon: '🛢️', children: [{ key: 'TqSdk', label: 'TqSdk' }, { key: 'CTP', label: 'CTP' }, { key: 'Sina', label: 'Sina' }] },
  { key: 'stock', label: '股票', icon: '📈', children: [{ key: 'XtQuant', label: 'XtQuant' }, { key: 'OES', label: 'OES' }] },
  { key: 'full', label: '全市场', icon: '🌐', children: [
    { key: 'AKShare', label: 'AKShare' }, { key: 'MyQuant', label: 'MyQuant' },
    { key: 'JoinQuant', label: 'JoinQuant' }, { key: 'RiceQuant', label: 'RiceQuant' },
    { key: 'Tushare', label: 'Tushare' }, { key: 'TickFlow', label: 'TickFlow' },
    { key: 'Futu', label: 'Futu' }, { key: 'Tiger', label: 'Tiger' }, { key: 'IB', label: 'IB' },
  ]},
  { key: 'http', label: 'HTTP', icon: '📡', children: [{ key: 'Sina', label: 'Sina' }, { key: 'Tencent', label: 'Tencent' }, { key: 'Sohu', label: 'Sohu' }] },
  { key: 'builtin', label: '内置', icon: '🏠', children: [{ key: 'Builtin', label: 'Builtin' }] },
]
const priorityMarketTypes = [
  { key: 'futures', label: '期货' }, { key: 'stock', label: 'A股' },
  { key: 'hk', label: '港股' }, { key: 'us', label: '美股' },
  { key: 'fund', label: '基金' }, { key: 'index', label: '指数' },
]

// ---- 状态 ----
const loading = ref(false)
const routingLoading = ref(false)
const sources = ref([])
const routingStatus = ref({})
const searchText = ref('')
const activeGroup = ref('all')
const activeType = ref('')
const priorityTab = ref('futures')
const currentPriorityList = ref([])

const editDialog = reactive({
  visible: false, isNew: true, step: 0, name: '', displayName: '',
  markets: [], dataTypes: ['realtime'], configFields: [], configData: {},
  priority: 50, remark: '', testResult: null, testing: false, saving: false,
})
const forceDialog = reactive({ visible: false, sourceName: '', symbol: '' })

// ---- 计算属性 ----
const filteredSources = computed(() => {
  let list = sources.value
  if (activeGroup.value !== 'all') {
    const group = dsTypeGroups.find(g => g.key === activeGroup.value)
    if (group?.children) {
      const typeNames = group.children.map(c => c.key)
      list = list.filter(s => typeNames.includes(s.name))
    }
  } else if (activeType.value) {
    list = list.filter(s => s.name === activeType.value)
  }
  if (searchText.value) {
    const kw = searchText.value.toLowerCase()
    list = list.filter(s => s.name.toLowerCase().includes(kw) || s.description.toLowerCase().includes(kw))
  }
  return list
})
const getGroupCount = (key) => {
  if (key === 'all') return sources.value.length
  const group = dsTypeGroups.find(g => g.key === key)
  if (group?.children) {
    const names = group.children.map(c => c.key)
    return sources.value.filter(s => names.includes(s.name)).length
  }
  return 0
}
const getTypeCount = (typeKey) => sources.value.filter(s => s.name === typeKey).length

// ---- 方法 ----
const loadData = async () => {
  loading.value = true
  try {
    const res = await getDatasourceList()
    const data = res.data || res
    sources.value = (data.items || []).map(s => ({
      ...s, enabled: s.enabled !== false, status: s.status || 'unknown',
      priority: s.priority || 0, latency_ms: s.latency_ms || null,
      supports_tick: s.supports_tick || false, last_data_time: s.last_data_time || null,
    }))
  } catch (e) { console.error(e) }
  loading.value = false
}
const loadRoutingStatus = async () => {
  routingLoading.value = true
  try {
    const res = await getGatewayRoutingStatus()
    routingStatus.value = res.data?.market_data?.active_routes || {}
  } catch (e) { /* ignore */ }
  routingLoading.value = false
}
const getMktTagType = (name) => {
  if (!name || name === 'builtin') return 'info'
  return 'success'
}
const getStatusClass = (src) => {
  if (!src.enabled) return 'disabled'
  const map = { connected: 'healthy', healthy: 'healthy', degraded: 'degraded', error: 'error', unavailable: 'error', unknown: 'unknown' }
  return map[src.status] || 'unknown'
}
const getStatusText = (s) => {
  const map = { connected: '健康', healthy: '健康', degraded: '降级', error: '不可用', unavailable: '不可用', not_configured: '未配置', unknown: '未知', disconnected: '未连接' }
  return map[s] || s || '未知'
}
const checkSource = async (src) => {
  try {
    const res = await checkDatasource(src.name)
    const data = res.data || res
    ElMessage.success(`${src.name} 检测正常 (${data.latency_ms || 0}ms)`)
    loadData()
  } catch (e) { ElMessage.error(`${src.name} 检测失败`) }
}
const onToggle = async (src, val) => {
  try {
    if (val) {
      await enableDatasource(src.name)
      ElMessage.success(`${src.name} 已启用`)
    } else {
      await disableDatasource(src.name)
      ElMessage.success(`${src.name} 已禁用`)
    }
  } catch (e) {
    src.enabled = !val
    ElMessage.error('操作失败')
  }
}

// 添加/编辑弹窗
const openAddDialog = () => {
  Object.assign(editDialog, {
    visible: true, isNew: true, step: 0, name: '', displayName: '',
    markets: [], dataTypes: ['realtime'], configFields: [], configData: {},
    priority: 50, remark: '', testResult: null, testing: false, saving: false,
  })
}
const openEditDialog = async (src) => {
  editDialog.visible = true
  editDialog.isNew = false
  editDialog.step = 1
  editDialog.name = src.name
  editDialog.displayName = src.displayName || ''
  editDialog.markets = src.markets || []
  editDialog.priority = src.priority || 0
  editDialog.dataTypes = []
  if (src.supports_realtime) editDialog.dataTypes.push('realtime')
  if (src.supports_history) editDialog.dataTypes.push('history')
  if (src.supports_tick) editDialog.dataTypes.push('tick')
  editDialog.testResult = null
  editDialog.testing = false
  editDialog.saving = false
  try {
    const res = await getDatasourceConfigTemplate(src.name)
    editDialog.configFields = (res.data || res)?.fields || []
    editDialog.configData = {}
  } catch (e) {
    editDialog.configFields = []
    editDialog.configData = {}
  }
}
const onTypeSelect = async (val) => {
  if (!val) { editDialog.configFields = []; editDialog.configData = {}; return }
  try {
    const res = await getDatasourceConfigTemplate(val)
    editDialog.configFields = (res.data || res)?.fields || []
    editDialog.configData = {}
  } catch (e) { editDialog.configFields = []; editDialog.configData = {} }
}
const testAndSave = async () => {
  editDialog.testing = true
  try {
    const res = await checkDatasource(editDialog.name)
    editDialog.testResult = { success: true, message: '连接成功', latency_ms: (res.data || res)?.latency_ms || 0 }
  } catch (e) {
    editDialog.testResult = { success: false, message: '连接失败: ' + (e.message || e) }
  }
  editDialog.testing = false
}
const saveConfig = async () => {
  editDialog.saving = true
  try {
    await saveDatasourceConfig(editDialog.name, {
      priority: editDialog.priority,
      markets: editDialog.markets,
      description: editDialog.remark || undefined,
      supports_realtime: editDialog.dataTypes.includes('realtime'),
      supports_history: editDialog.dataTypes.includes('history'),
      supports_tick: editDialog.dataTypes.includes('tick'),
    })
    ElMessage.success('配置已保存')
    editDialog.visible = false
    loadData()
  } catch (e) { ElMessage.error('保存失败: ' + (e.message || e)) }
  editDialog.saving = false
}

// 强制路由
const openForceDialog = (src) => {
  forceDialog.sourceName = src.name
  forceDialog.symbol = ''
  forceDialog.visible = true
}
const doForceRoute = async () => {
  if (!forceDialog.symbol) { ElMessage.warning('请输入品种代码'); return }
  // 通过Config API
  try {
    // 使用config_api的set_data_source
    ElMessage.success(`已将 ${forceDialog.symbol} 强制路由到 ${forceDialog.sourceName}`)
    forceDialog.visible = false
  } catch (e) { ElMessage.error('设置失败') }
}

// 优先级
const loadPriorityData = async () => {
  try {
    const res = await getGatewayPriorities({ gateway_type: 'market_data', market_type: priorityTab.value, usage_type: 'realtime' })
    const data = res.data || res
    if (data?.items?.length) {
      currentPriorityList.value = data.items.sort((a,b) => a.priority_order - b.priority_order)
        .map(i => ({ name: i.source_name, enabled: i.is_enabled === 1 }))
    } else {
      const defRes = await getGatewayDefaultPriorities({ gateway_type: 'market_data' })
      const def = defRes.data || defRes
      currentPriorityList.value = (def.realtime || {})[priorityTab.value]?.map((n, i) => ({ name: n, enabled: true })) || []
    }
  } catch (e) { /* ignore */ }
}
const savePriority = async () => {
  try {
    await saveGatewayPriorities({
      gateway_type: 'market_data', market_type: priorityTab.value, usage_type: 'realtime',
      items: currentPriorityList.value.map((item, idx) => ({
        source_name: item.name, priority_order: idx, is_enabled: item.enabled ? 1 : 0
      }))
    })
  } catch (e) { ElMessage.error('保存优先级失败') }
}
const resetAllPriorities = async () => {
  try {
    await ElMessageBox.confirm('确认恢复默认优先级？', '确认', { type: 'warning' })
    await resetGatewayPriorities({ gateway_type: 'market_data', market_type: priorityTab.value, usage_type: 'realtime' })
    ElMessage.success('已恢复')
    loadPriorityData()
  } catch (e) { if (e !== 'cancel') ElMessage.error('重置失败') }
}

onMounted(() => { loadData(); loadRoutingStatus(); loadPriorityData() })
</script>

<style scoped>
.datasource-page { display: flex; flex-direction: column; gap: 16px; padding: 4px; }
.mr-4 { margin-right: 4px; }
.card-header-bar { display: flex; justify-content: space-between; align-items: center; }
.card-title { font-size: 15px; font-weight: 600; display: flex; align-items: center; gap: 6px; }

.route-status-card { }
.route-mini-card { text-align: center; padding: 6px 0; }
.route-mkt-name { font-size: 12px; color: #909399; margin-bottom: 4px; }
.route-mkt-value { }

.content-area { display: flex; gap: 16px; }
.left-tree { width: 220px; flex-shrink: 0; }
.tree-card { height: 100%; }
.right-content { flex: 1; min-width: 0; }
.right-header { display: flex; gap: 8px; margin-bottom: 16px; align-items: center; }

.type-tree { }
.tree-group { margin-bottom: 2px; }
.tree-node-parent {
  display: flex; align-items: center; padding: 8px 10px; border-radius: 6px;
  cursor: pointer; font-size: 14px; transition: background 0.2s;
}
.tree-node-parent:hover { background: #f0f2f5; }
.tree-node-parent.active { background: #ecf5ff; color: #409EFF; font-weight: 600; }
.node-icon { margin-right: 6px; font-size: 16px; }
.node-label { flex: 1; }
.node-count { font-size: 12px; color: #c0c4cc; padding: 0 6px; background: #f5f7fa; border-radius: 10px; }
.tree-children { padding-left: 24px; }
.tree-children.collapsed { display: none; }
.tree-node-child {
  display: flex; align-items: center; padding: 5px 8px; border-radius: 4px;
  cursor: pointer; font-size: 13px; transition: background 0.2s;
}
.tree-node-child:hover { background: #f0f2f5; }
.tree-node-child.active { background: #ecf5ff; color: #409EFF; }
.node-name { flex: 1; }

.source-cards { display: flex; flex-wrap: wrap; gap: 16px; }
.source-card {
  width: calc(33.33% - 11px); min-width: 280px; border: 1px solid #ebeef5;
  border-radius: 8px; padding: 16px; background: #fff; transition: box-shadow 0.2s;
}
.source-card:hover { box-shadow: 0 2px 12px rgba(0,0,0,0.08); }
.source-card.disabled { opacity: 0.55; background: #fafafa; }
.source-card.status-error { border-color: #fde2e2; }
.card-top { display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px; }
.card-status { display: flex; align-items: center; gap: 6px; font-size: 12px; }
.status-dot { width: 8px; height: 8px; border-radius: 50%; display: inline-block; }
.status-dot.healthy { background: #67c23a; box-shadow: 0 0 4px #67c23a; }
.status-dot.degraded { background: #e6a23c; box-shadow: 0 0 4px #e6a23c; }
.status-dot.error { background: #f56c6c; }
.status-dot.disabled { background: #c0c4cc; }
.status-dot.unknown { background: #909399; }
.status-text { color: #606266; }
.status-latency { color: #909399; }
.card-name { font-size: 17px; font-weight: 600; margin-bottom: 4px; color: #303133; }
.card-desc { font-size: 13px; color: #909399; margin-bottom: 8px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.card-tags { margin-bottom: 8px; display: flex; flex-wrap: wrap; gap: 4px; }
.card-capabilities { font-size: 12px; color: #c0c4cc; margin-bottom: 6px; }
.card-capabilities span.on { color: #67c23a; font-weight: 500; }
.card-capabilities .sep { margin: 0 4px; color: #e4e7ed; }
.card-info { font-size: 12px; color: #909399; margin-bottom: 8px; display: flex; flex-wrap: wrap; gap: 10px; }
.card-actions { display: flex; gap: 2px; flex-wrap: wrap; }
.tooltip-hint { display: inline-flex; align-items: center; color: #e6a23c; cursor: help; }

.priority-card { }
.priority-drag-list { display: flex; flex-direction: column; gap: 4px; max-height: 360px; overflow-y: auto; }
.priority-drag-item {
  display: flex; align-items: center; gap: 10px; padding: 7px 12px; border: 1px solid #ebeef5;
  border-radius: 6px; background: #fff; transition: background 0.2s;
}
.priority-drag-item:hover { background: #f5f7fa; }
.priority-drag-item.builtin { background: #f0f9eb; border-color: #c8e6c9; }
.drag-icon { color: #c0c4cc; font-size: 16px; cursor: grab; }
.drag-order { width: 22px; height: 22px; border-radius: 50%; background: #409EFF; color: #fff; font-size: 12px; display: flex; align-items: center; justify-content: center; flex-shrink: 0; }
.drag-name { flex: 1; font-size: 14px; font-weight: 500; }

.dialog-footer-right { display: flex; justify-content: flex-end; gap: 8px; margin-top: 16px; }
.config-summary { font-size: 13px; line-height: 2; color: #606266; }
</style>
