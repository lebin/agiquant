<!--
  文件名: trading-interface.vue
  相对路径: src/web/src/views/config/trading-interface.vue
  功能: 交易接口管理 — 列表、健康检测、优先级调整、网关路由状态
  开源协议: AGPL-3.0
  版权与作者: Copyright (c) 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
  创建日期: 2026-06-28
-->
<template>
  <div class="trading-interface-page">
    <!-- 交易网关路由状态卡片 -->
    <el-card header="交易网关路由状态" class="mb-16">
      <el-row :gutter="20">
        <el-col :span="8" v-for="mkt in tradeMarketTypes" :key="mkt.key">
          <el-card shadow="hover" class="route-card">
            <template #header>
              <span class="route-title">{{ mkt.label }}</span>
            </template>
            <div class="route-info">
              <div class="route-row">
                <span class="route-label">活跃接口:</span>
                <el-tag :type="getRouteTagType(tradingRoutes[mkt.key])" size="small">
                  {{ tradingRoutes[mkt.key] || '--' }}
                </el-tag>
              </div>
            </div>
          </el-card>
        </el-col>
      </el-row>
    </el-card>

    <!-- 交易接口列表 -->
    <el-card header="交易接口管理">
      <template #header>
        <div class="card-header">
          <span>交易接口列表</span>
          <el-button type="primary" size="small" @click="loadData" :loading="loading">刷新</el-button>
        </div>
      </template>
      <el-table :data="interfaces" v-loading="loading" stripe>
        <el-table-column prop="name" label="名称" width="110" />
        <el-table-column prop="description" label="描述" min-width="200" show-overflow-tooltip />
        <el-table-column prop="markets" label="支持市场" width="160">
          <template #default="{ row }">
            <el-tag v-for="m in (row.markets || [])" :key="m" size="small" class="mr-4">{{ m }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="功能" width="200">
          <template #default="{ row }">
            <el-tag v-if="row.can_order" size="small" type="success" class="mr-4">下单</el-tag>
            <el-tag v-if="row.can_cancel" size="small" type="warning" class="mr-4">撤单</el-tag>
            <el-tag v-if="row.can_query_position" size="small" class="mr-4">持仓</el-tag>
            <el-tag v-if="row.can_query_account" size="small">账户</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="穿透式" width="80" align="center">
          <template #default="{ row }">
            <el-tag :type="row.need_penetration ? 'warning' : 'info'" size="small">
              {{ row.need_penetration ? '需要' : '无需' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="status" label="状态" width="100" align="center">
          <template #default="{ row }">
            <el-tag :type="getStatusTagType(row.status)" size="small">{{ getStatusText(row.status) }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="180" align="center">
          <template #default="{ row }">
            <el-button link type="primary" size="small" @click="check(row.name)">检测</el-button>
            <el-button link type="warning" size="small" @click="openPriorityDialog(row)">优先级</el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <!-- 优先级配置对话框 -->
    <el-dialog v-model="priorityDialog.visible" title="交易接口优先级配置" width="600px" destroy-on-close>
      <el-form label-width="80px">
        <el-form-item label="市场类型">
          <el-select v-model="priorityDialog.currentMarket" placeholder="选择市场" @change="onMarketChange">
            <el-option v-for="m in tradeMarketTypes" :key="m.key" :label="m.label" :value="m.key" />
          </el-select>
        </el-form-item>
      </el-form>
      <PriorityList
        :items="priorityDialog.items"
        @update:items="priorityDialog.items = $event"
      />
      <template #footer>
        <el-button @click="resetPriorityDialog">恢复默认</el-button>
        <el-button @click="priorityDialog.visible = false">取消</el-button>
        <el-button type="primary" @click="savePriorityDialog" :loading="priorityDialog.saving">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import {
  getTradingInterfaceList, checkTradingInterface,
  getGatewayPriorities, saveGatewayPriorities, getGatewayRoutingStatus,
  getGatewayDefaultPriorities, resetGatewayPriorities,
  getTradingInterfaceConfigs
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

const tradeMarketTypes = [
  { key: 'futures', label: '期货' },
  { key: 'stock', label: '股票' },
  { key: 'fund', label: '基金' },
  { key: 'option', label: '期权' },
  { key: 'forex', label: '外汇' }
]

const loading = ref(false)
const interfaces = ref([])
const tradingRoutes = ref({})

const priorityDialog = reactive({
  visible: false,
  currentMarket: 'futures',
  items: [],
  saving: false
})

// ---- 数据加载 ----
const loadData = async () => {
  loading.value = true
  try {
    const [tiRes, routeRes] = await Promise.all([
      getTradingInterfaceList(),
      getGatewayRoutingStatus()
    ])
    const data = tiRes.data || tiRes
    interfaces.value = (data.items || data || []).map(s => ({
      ...s,
      status: s.status || 'disconnected'
    }))
    if (routeRes.data?.trading?.active_routes) {
      tradingRoutes.value = routeRes.data.trading.active_routes
    }
  } catch (e) { /* ignore */ }
  loading.value = false
}

// ---- 健康检测 ----
const check = async (name) => {
  try {
    await checkTradingInterface(name)
    ElMessage.success(`${name} 检测正常`)
    loadData()
  } catch (e) {
    ElMessage.error(`${name} 检测失败`)
  }
}

// ---- 优先级配置对话框 ----
const openPriorityDialog = async (row) => {
  priorityDialog.currentMarket = 'futures'
  priorityDialog.saving = false
  await loadPriorityData()
  priorityDialog.visible = true
}

const onMarketChange = () => {
  loadPriorityData()
}

const loadPriorityData = async () => {
  try {
    const [dbRes, defaultRes] = await Promise.all([
      getGatewayPriorities({ gateway_type: 'trading', market_type: priorityDialog.currentMarket, usage_type: 'trade' }),
      getGatewayDefaultPriorities({ gateway_type: 'trading' })
    ])
    const dbData = dbRes.data || dbRes
    const defaults = defaultRes.data || defaultRes

    if (dbData?.items?.length) {
      priorityDialog.items = dbData.items
        .sort((a, b) => a.priority_order - b.priority_order)
        .map(i => ({ name: i.source_name, enabled: i.is_enabled === 1, order: i.priority_order }))
    } else {
      const mkt = priorityDialog.currentMarket
      priorityDialog.items = (defaults.trade || {})[mkt]?.map((name, idx) => ({ name, enabled: true, order: idx })) || []
    }
  } catch (e) {
    ElMessage.warning('无法加载优先级配置')
  }
}

const resetPriorityDialog = async () => {
  try {
    await ElMessageBox.confirm('确认恢复为默认优先级配置？', '确认', { type: 'warning' })
    await resetGatewayPriorities({
      gateway_type: 'trading',
      market_type: priorityDialog.currentMarket,
      usage_type: 'trade'
    })
    ElMessage.success('已恢复默认优先级')
    const defaultRes = await getGatewayDefaultPriorities({ gateway_type: 'trading' })
    const defaults = defaultRes.data || defaultRes
    const mkt = priorityDialog.currentMarket
    priorityDialog.items = (defaults.trade || {})[mkt]?.map((name, idx) => ({ name, enabled: true, order: idx })) || []
  } catch (e) {
    if (e !== 'cancel') ElMessage.error('重置失败')
  }
}

const savePriorityDialog = async () => {
  priorityDialog.saving = true
  try {
    await saveGatewayPriorities({
      gateway_type: 'trading',
      market_type: priorityDialog.currentMarket,
      usage_type: 'trade',
      items: priorityDialog.items.map((item, idx) => ({
        source_name: item.name,
        priority_order: idx,
        is_enabled: item.enabled ? 1 : 0
      }))
    })
    ElMessage.success('优先级配置已保存，下次交易请求生效')
    priorityDialog.visible = false
    loadData()
  } catch (e) {
    ElMessage.error('保存失败: ' + (e.message || e))
  }
  priorityDialog.saving = false
}

// ---- 辅助方法 ----
const getStatusTagType = (status) => {
  const map = { connected: 'success', disconnected: 'warning', error: 'danger', unknown: 'info' }
  return map[status] || 'info'
}
const getStatusText = (status) => {
  const map = { connected: '已连接', disconnected: '未连接', error: '异常', unknown: '未知' }
  return map[status] || status || '未知'
}
const getRouteTagType = (name) => {
  if (!name || name === 'builtin') return 'info'
  if (name === 'none') return 'danger'
  return 'success'
}

onMounted(loadData)
</script>

<style scoped>
.trading-interface-page { display: flex; flex-direction: column; gap: 16px; }
.mb-16 { margin-bottom: 16px; }
.mr-4 { margin-right: 4px; }

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.route-card { text-align: center; }
.route-title { font-size: 15px; font-weight: 600; }
.route-info { display: flex; flex-direction: column; gap: 10px; }
.route-row { display: flex; justify-content: space-between; align-items: center; }
.route-label { font-size: 13px; color: #909399; }

.priority-list {
  display: flex;
  flex-direction: column;
  gap: 6px;
  max-height: 350px;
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
