<!--
  文件名: datasource.vue
  相对路径: src/web/src/views/config/datasource.vue
  功能: 数据源管理 — 列表、健康检测、启用/禁用、优先级调整、网关路由状态
  开源协议: AGPL-3.0
  版权与作者: Copyright (c) 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
  创建日期: 2026-06-27
  更新日期: 2026-06-28
-->
<template>
  <div class="datasource-page">
    <!-- 网关路由状态卡片 -->
    <el-card header="行情网关路由状态" class="mb-16">
      <el-row :gutter="20">
        <el-col :span="8" v-for="mkt in marketTypes" :key="mkt.key">
          <el-card shadow="hover" class="route-card">
            <template #header>
              <span class="route-title">{{ mkt.label }}</span>
            </template>
            <div class="route-info">
              <div class="route-row">
                <span class="route-label">实时行情:</span>
                <el-tag :type="getRouteTagType(routingStatus[mkt.key]?.realtime)" size="small">
                  {{ routingStatus[mkt.key]?.realtime || '--' }}
                </el-tag>
              </div>
              <div class="route-row">
                <span class="route-label">历史数据:</span>
                <el-tag :type="getRouteTagType(routingStatus[mkt.key]?.history)" size="small">
                  {{ routingStatus[mkt.key]?.history || '--' }}
                </el-tag>
              </div>
            </div>
          </el-card>
        </el-col>
      </el-row>
    </el-card>

    <!-- 数据源列表 -->
    <el-card header="数据源管理">
      <template #header>
        <div class="card-header">
          <span>数据源列表</span>
          <el-button type="primary" size="small" @click="loadData" :loading="loading">刷新</el-button>
        </div>
      </template>
      <el-table :data="sources" v-loading="loading" stripe>
        <el-table-column prop="name" label="名称" width="110" />
        <el-table-column prop="description" label="描述" min-width="200" show-overflow-tooltip />
        <el-table-column prop="markets" label="支持市场" width="160">
          <template #default="{ row }">
            <el-tag v-for="m in (row.markets || [])" :key="m" size="small" class="mr-4">{{ m }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="实时/历史" width="100" align="center">
          <template #default="{ row }">
            <span :style="{ color: row.supports_realtime ? '#67c23a' : '#c0c4cc' }">实</span>
            <span class="mx-4">/</span>
            <span :style="{ color: row.supports_history ? '#67c23a' : '#c0c4cc' }">历</span>
          </template>
        </el-table-column>
        <el-table-column label="优先级" width="140" align="center">
          <template #default="{ row }">
            <el-input-number
              v-model="row.priority"
              :min="0"
              :max="100"
              :step="5"
              size="small"
              controls-position="right"
              style="width: 100px"
              @change="(val) => onPriorityChange(row, val)"
            />
          </template>
        </el-table-column>
        <el-table-column prop="status" label="状态" width="110" align="center">
          <template #default="{ row }">
            <el-tag :type="getStatusTagType(row.status)" size="small">{{ getStatusText(row.status) }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="启用" width="70" align="center">
          <template #default="{ row }">
            <el-switch
              v-model="row.enabled"
              :disabled="row.name === 'Builtin'"
              size="small"
              @change="(val) => onToggle(row, val)"
            />
          </template>
        </el-table-column>
        <el-table-column label="操作" width="140" align="center">
          <template #default="{ row }">
            <el-button link type="primary" size="small" @click="check(row.name)">检测</el-button>
            <el-button link type="warning" size="small" @click="openPriorityDialog(row)">优先级</el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <!-- 优先级配置对话框 -->
    <el-dialog v-model="priorityDialog.visible" title="数据源优先级配置" width="700px" destroy-on-close>
      <el-tabs v-model="priorityDialog.tab" type="border-card">
        <el-tab-pane label="实时行情" name="realtime">
          <PriorityList
            :items="priorityDialog.realtimeList"
            @update:items="priorityDialog.realtimeList = $event"
          />
        </el-tab-pane>
        <el-tab-pane label="历史数据" name="history">
          <PriorityList
            :items="priorityDialog.historyList"
            @update:items="priorityDialog.historyList = $event"
          />
        </el-tab-pane>
      </el-tabs>
      <template #footer>
        <el-button @click="resetPriorityDialog">恢复默认</el-button>
        <el-button @click="priorityDialog.visible = false">取消</el-button>
        <el-button type="primary" @click="savePriorityDialog" :loading="priorityDialog.saving">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted, computed } from 'vue'
import {
  getDatasourceList, checkDatasource, enableDatasource, disableDatasource,
  getGatewayPriorities, saveGatewayPriorities, getGatewayRoutingStatus,
  getGatewayDefaultPriorities, resetGatewayPriorities
} from '../../api'
import { ElMessage, ElMessageBox } from 'element-plus'

// ---- 可拖拽排序的优先级列表组件 ----
const PriorityList = {
  props: ['items'],
  emits: ['update:items'],
  template: `
    <div class="priority-list">
      <div
        v-for="(item, index) in items"
        :key="item.name"
        class="priority-item"
        :class="{ disabled: !item.enabled }"
      >
        <el-icon class="drag-handle"><Rank /></el-icon>
        <span class="order-badge">{{ index + 1 }}</span>
        <span class="item-name">{{ item.name }}</span>
        <el-switch v-model="item.enabled" size="small" @change="emitUpdate" />
        <div class="item-actions">
          <el-button link size="small" :disabled="index === 0" @click="moveUp(index)">↑</el-button>
          <el-button link size="small" :disabled="index === items.length - 1" @click="moveDown(index)">↓</el-button>
        </div>
      </div>
    </div>
  `,
  methods: {
    emitUpdate() { this.$emit('update:items', [...this.items]) },
    moveUp(idx) {
      if (idx === 0) return
      const arr = [...this.items];
      [arr[idx - 1], arr[idx]] = [arr[idx], arr[idx - 1]]
      this.$emit('update:items', arr)
    },
    moveDown(idx) {
      if (idx >= this.items.length - 1) return
      const arr = [...this.items];
      [arr[idx], arr[idx + 1]] = [arr[idx + 1], arr[idx]]
      this.$emit('update:items', arr)
    }
  }
}

const marketTypes = [
  { key: 'futures', label: '期货' },
  { key: 'stock', label: '股票' },
  { key: 'fund', label: '基金' },
  { key: 'index', label: '指数' },
  { key: 'option', label: '期权' }
]

const loading = ref(false)
const sources = ref([])
const routingStatus = ref({})

const priorityDialog = reactive({
  visible: false,
  tab: 'realtime',
  currentSource: null,
  currentMarket: 'futures',
  realtimeList: [],
  historyList: [],
  saving: false
})

// ---- 数据加载 ----
const loadData = async () => {
  loading.value = true
  try {
    const [dsRes, routeRes] = await Promise.all([
      getDatasourceList(),
      getGatewayRoutingStatus()
    ])
    const data = dsRes.data || dsRes
    sources.value = (data.items || data || []).map(s => ({
      ...s,
      priority: s.priority || 0,
      enabled: s.enabled !== false,
      status: s.status || 'unknown'
    }))
    if (routeRes.data?.market_data?.active_routes) {
      routingStatus.value = routeRes.data.market_data.active_routes
    }
  } catch (e) {
    // fallback: 数据源列表可能嵌入在响应中
  }
  loading.value = false
}

// ---- 健康检测 ----
const check = async (name) => {
  try {
    await checkDatasource(name)
    ElMessage.success(`${name} 检测正常`)
    loadData()
  } catch (e) {
    ElMessage.error(`${name} 检测失败`)
  }
}

// ---- 启用/禁用 ----
const onToggle = async (row, val) => {
  try {
    if (val) {
      await enableDatasource(row.name)
      ElMessage.success(`${row.name} 已启用`)
    } else {
      await disableDatasource(row.name)
      ElMessage.success(`${row.name} 已禁用`)
    }
  } catch (e) {
    row.enabled = !val // 回滚
    ElMessage.error('操作失败')
  }
}

// ---- 优先级调整（单数据源） ----
const onPriorityChange = async (row, val) => {
  // 单个优先级的调整通过优先级对话框统一保存
  // 这里仅更新本地值，提示用户到对话框统一管理
}

// ---- 优先级配置对话框 ----
const openPriorityDialog = async (row) => {
  priorityDialog.currentSource = row
  // 默认打开期货的优先级配置，也可以扩展为按市场
  priorityDialog.currentMarket = 'futures'
  priorityDialog.tab = 'realtime'
  priorityDialog.saving = false

  try {
    const [rtRes, histRes, defaultRes] = await Promise.all([
      getGatewayPriorities({ gateway_type: 'market_data', market_type: priorityDialog.currentMarket, usage_type: 'realtime' }),
      getGatewayPriorities({ gateway_type: 'market_data', market_type: priorityDialog.currentMarket, usage_type: 'history' }),
      getGatewayDefaultPriorities({ gateway_type: 'market_data' })
    ])

    const rtData = rtRes.data || rtRes
    const histData = histRes.data || histRes
    const defaults = defaultRes.data || defaultRes

    const buildList = (dbItems, defaultList, mkt) => {
      if (dbItems?.items?.length) {
        return dbItems.items.map(i => ({
          name: i.source_name,
          enabled: i.is_enabled === 1,
          order: i.priority_order
        })).sort((a, b) => a.order - b.order)
      }
      // 使用默认配置
      return (defaultList[mkt] || []).map((name, idx) => ({
        name,
        enabled: true,
        order: idx
      }))
    }

    priorityDialog.realtimeList = buildList(rtData, defaults.realtime || {}, priorityDialog.currentMarket)
    priorityDialog.historyList = buildList(histData, defaults.history || {}, priorityDialog.currentMarket)
  } catch (e) {
    ElMessage.warning('无法加载优先级配置，将使用默认值')
  }

  priorityDialog.visible = true
}

const resetPriorityDialog = async () => {
  try {
    await ElMessageBox.confirm('确认恢复为默认优先级配置？', '确认', { type: 'warning' })
    await resetGatewayPriorities({
      gateway_type: 'market_data',
      market_type: priorityDialog.currentMarket,
      usage_type: priorityDialog.tab === 'realtime' ? 'realtime' : 'history'
    })
    ElMessage.success('已恢复默认优先级')
    // 重新加载
    const defaultRes = await getGatewayDefaultPriorities({ gateway_type: 'market_data' })
    const defaults = defaultRes.data || defaultRes
    const mkt = priorityDialog.currentMarket
    if (priorityDialog.tab === 'realtime') {
      priorityDialog.realtimeList = (defaults.realtime || {})[mkt]?.map((name, idx) => ({ name, enabled: true, order: idx })) || []
    } else {
      priorityDialog.historyList = (defaults.history || {})[mkt]?.map((name, idx) => ({ name, enabled: true, order: idx })) || []
    }
  } catch (e) {
    if (e !== 'cancel') ElMessage.error('重置失败')
  }
}

const savePriorityDialog = async () => {
  priorityDialog.saving = true
  try {
    const buildPayload = (list, usageType) =>
      list.map((item, idx) => ({
        source_name: item.name,
        priority_order: idx,
        is_enabled: item.enabled ? 1 : 0
      }))

    // 同时保存实时和历史
    await Promise.all([
      saveGatewayPriorities({
        gateway_type: 'market_data',
        market_type: priorityDialog.currentMarket,
        usage_type: 'realtime',
        items: buildPayload(priorityDialog.realtimeList, 'realtime')
      }),
      saveGatewayPriorities({
        gateway_type: 'market_data',
        market_type: priorityDialog.currentMarket,
        usage_type: 'history',
        items: buildPayload(priorityDialog.historyList, 'history')
      })
    ])

    ElMessage.success('优先级配置已保存，下次数据请求生效')
    priorityDialog.visible = false
    loadData()
  } catch (e) {
    ElMessage.error('保存失败: ' + (e.message || e))
  }
  priorityDialog.saving = false
}

// ---- 辅助方法 ----
const getStatusTagType = (status) => {
  const map = { connected: 'success', healthy: 'success', disconnected: 'warning', error: 'danger', not_configured: 'info', unknown: 'info' }
  return map[status] || 'info'
}
const getStatusText = (status) => {
  const map = { connected: '已连接', healthy: '正常', disconnected: '未连接', error: '异常', not_configured: '未配置', unknown: '未知' }
  return map[status] || status || '未知'
}
const getRouteTagType = (name) => {
  if (!name || name === 'builtin') return 'info'
  return 'success'
}

onMounted(loadData)
</script>

<style scoped>
.datasource-page { display: flex; flex-direction: column; gap: 16px; }
.mb-16 { margin-bottom: 16px; }
.mr-4 { margin-right: 4px; }
.mx-4 { margin: 0 4px; color: #c0c4cc; }

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.route-card {
  text-align: center;
}
.route-title {
  font-size: 15px;
  font-weight: 600;
}
.route-info {
  display: flex;
  flex-direction: column;
  gap: 10px;
}
.route-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
}
.route-label {
  font-size: 13px;
  color: #909399;
}

.priority-list {
  display: flex;
  flex-direction: column;
  gap: 6px;
  max-height: 400px;
  overflow-y: auto;
}
.priority-item {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 8px 12px;
  border: 1px solid #ebeef5;
  border-radius: 6px;
  background: #fff;
  transition: background 0.2s;
}
.priority-item:hover { background: #f5f7fa; }
.priority-item.disabled { opacity: 0.5; }
.drag-handle { cursor: grab; color: #c0c4cc; font-size: 16px; }
.order-badge {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 22px;
  height: 22px;
  border-radius: 50%;
  background: #409EFF;
  color: #fff;
  font-size: 12px;
  font-weight: 600;
  flex-shrink: 0;
}
.item-name { flex: 1; font-size: 14px; font-weight: 500; }
.item-actions { display: flex; gap: 2px; }
</style>
