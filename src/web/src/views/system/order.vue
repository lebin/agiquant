<!--
  文件名: order.vue
  相对路径: src/web/src/views/system/order.vue
  功能: 订单管理 - 手动下单+条件单+订单状态流+订单列表
  开源协议: AGPL-3.0
  版权与作者: Copyright (c) 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
  创建日期: 2026-06-27
-->
<template>
  <div class="order-page">
    <!-- 统计卡片 -->
    <div class="stat-grid">
      <div class="stat-card info">
        <div class="stat-label">今日订单</div>
        <div class="stat-value">{{ todayOrders }}</div>
      </div>
      <div class="stat-card success">
        <div class="stat-label">已成交</div>
        <div class="stat-value">{{ filledOrders }}</div>
      </div>
      <div class="stat-card warning">
        <div class="stat-label">部分成交</div>
        <div class="stat-value">{{ partialOrders }}</div>
      </div>
      <div class="stat-card danger">
        <div class="stat-label">已取消</div>
        <div class="stat-value">{{ cancelledOrders }}</div>
      </div>
    </div>

    <!-- 操作栏 -->
    <div class="page-card">
      <div class="page-card-header">
        <span class="page-card-title">下单操作</span>
      </div>
      <div class="btn-group">
        <el-button type="primary" @click="openManualOrderDialog">
          <el-icon><Plus /></el-icon> 手动下单
        </el-button>
        <el-button type="warning" @click="openConditionOrderDialog">
          <el-icon><Clock /></el-icon> 条件单
        </el-button>
        <el-button @click="loadOrders">
          <el-icon><Refresh /></el-icon> 刷新
        </el-button>
      </div>
    </div>

    <!-- 订单状态流转 -->
    <div class="page-card">
      <div class="page-card-header">
        <span class="page-card-title">订单状态流转</span>
      </div>
      <el-steps :active="statusFlowActive" finish-status="success" align-center style="margin-top: 8px">
        <el-step title="待提交" description="订单已创建" />
        <el-step title="已提交" description="已发送至柜台" />
        <el-step title="部分成交" description="部分数量成交" />
        <el-step title="全部成交" description="订单执行完毕" />
      </el-steps>
      <div style="margin-top: 12px; text-align: center">
        <el-tag type="danger" size="small">已取消 / 已拒绝 为终态</el-tag>
      </div>
    </div>

    <!-- 条件单列表 -->
    <div v-if="conditionOrders.length" class="page-card">
      <div class="page-card-header">
        <span class="page-card-title">条件单</span>
        <el-tag size="small" type="warning">{{ conditionOrders.length }} 条待触发</el-tag>
      </div>
      <el-table :data="conditionOrders" stripe size="small">
        <el-table-column prop="cond_id" label="条件单号" width="160" />
        <el-table-column prop="symbol" label="品种" width="120" />
        <el-table-column label="触发类型" width="110">
          <template #default="{ row }">
            <el-tag :type="row.trigger_type === 'price' ? 'warning' : 'info'" size="small">
              {{ row.trigger_type === 'price' ? '价格触发' : '时间触发' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="trigger_value" label="触发条件" width="120" />
        <el-table-column prop="order_desc" label="订单描述" min-width="160" />
        <el-table-column label="操作" width="100">
          <template #default="{ row }">
            <el-button link type="danger" size="small" @click="cancelCondition(row.cond_id)">取消</el-button>
          </template>
        </el-table-column>
      </el-table>
    </div>

    <!-- 订单列表 -->
    <div class="page-card">
      <div class="page-card-header">
        <span class="page-card-title">订单列表</span>
      </div>
      <el-table :data="items" v-loading="loading" stripe>
        <el-table-column prop="order_id" label="订单号" width="160" />
        <el-table-column prop="symbol" label="品种" width="120" />
        <el-table-column label="方向" width="80">
          <template #default="{ row }">
            <el-tag :type="row.side === 'buy' ? 'success' : 'danger'" size="small">
              {{ row.side === 'buy' ? '买' : '卖' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="类型" width="80">
          <template #default="{ row }">
            <el-tag size="small" effect="plain">{{ row.order_type === 'market' ? '市价' : '限价' }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="quantity" label="数量" width="80" align="right" />
        <el-table-column prop="price" label="价格" width="100" align="right" />
        <el-table-column prop="filled_qty" label="已成交" width="80" align="right" />
        <el-table-column label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="statusTagType(row.status)" size="small">{{ statusLabel(row.status) }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="created_at" label="时间" width="170" />
        <el-table-column label="操作" width="100" fixed="right">
          <template #default="{ row }">
            <el-button v-if="row.status === 'pending' || row.status === 'submitted'" link type="danger" size="small" @click="cancelOrder(row.order_id)">撤单</el-button>
          </template>
        </el-table-column>
      </el-table>
    </div>

    <!-- 手动下单弹窗 -->
    <el-dialog v-model="manualDialogVisible" title="手动下单" width="500px" destroy-on-close>
      <el-form :model="manualForm" label-width="80px">
        <el-form-item label="品种代码">
          <el-input v-model="manualForm.symbol" placeholder="例如: rb2501.SHFE" />
        </el-form-item>
        <el-form-item label="方向">
          <el-radio-group v-model="manualForm.side">
            <el-radio value="buy">买入</el-radio>
            <el-radio value="sell">卖出</el-radio>
          </el-radio-group>
        </el-form-item>
        <el-form-item label="订单类型">
          <el-radio-group v-model="manualForm.order_type">
            <el-radio value="market">市价单</el-radio>
            <el-radio value="limit">限价单</el-radio>
          </el-radio-group>
        </el-form-item>
        <el-form-item label="数量">
          <el-input-number v-model="manualForm.quantity" :min="1" :step="1" style="width: 100%" />
        </el-form-item>
        <el-form-item v-if="manualForm.order_type === 'limit'" label="限价">
          <el-input-number v-model="manualForm.price" :min="0.01" :step="0.01" :precision="2" style="width: 100%" />
        </el-form-item>
        <el-form-item label="止损价">
          <el-input-number v-model="manualForm.stop_loss" :min="0" :step="0.01" :precision="2" style="width: 100%" placeholder="可选" />
        </el-form-item>
        <el-form-item label="止盈价">
          <el-input-number v-model="manualForm.take_profit" :min="0" :step="0.01" :precision="2" style="width: 100%" placeholder="可选" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="manualDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="submitManualOrder">确认下单</el-button>
      </template>
    </el-dialog>

    <!-- 条件单弹窗 -->
    <el-dialog v-model="condDialogVisible" title="条件单" width="500px" destroy-on-close>
      <el-form :model="condForm" label-width="80px">
        <el-form-item label="品种代码">
          <el-input v-model="condForm.symbol" />
        </el-form-item>
        <el-form-item label="触发类型">
          <el-radio-group v-model="condForm.trigger_type">
            <el-radio value="price">价格触发</el-radio>
            <el-radio value="time">时间触发</el-radio>
          </el-radio-group>
        </el-form-item>
        <el-form-item v-if="condForm.trigger_type === 'price'" label="触发价格">
          <el-input-number v-model="condForm.trigger_value" :min="0.01" :step="0.01" :precision="2" style="width: 100%" />
        </el-form-item>
        <el-form-item v-else label="触发时间">
          <el-date-picker v-model="condForm.trigger_time" type="datetime" placeholder="选择触发时间" style="width: 100%" />
        </el-form-item>
        <el-form-item label="方向">
          <el-radio-group v-model="condForm.side">
            <el-radio value="buy">买入</el-radio>
            <el-radio value="sell">卖出</el-radio>
          </el-radio-group>
        </el-form-item>
        <el-form-item label="数量">
          <el-input-number v-model="condForm.quantity" :min="1" :step="1" style="width: 100%" />
        </el-form-item>
        <el-form-item label="价格">
          <el-input-number v-model="condForm.price" :min="0.01" :step="0.01" :precision="2" style="width: 100%" placeholder="市价填0" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="condDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="submitConditionOrder">创建条件单</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted } from 'vue'
import { getOrderList } from '../../api'
import { ElMessage } from 'element-plus'
import { Plus, Clock, Refresh } from '@element-plus/icons-vue'

const loading = ref(false)
const items = ref([])
const conditionOrders = ref([])
const manualDialogVisible = ref(false)
const condDialogVisible = ref(false)

const manualForm = reactive({ symbol: '', side: 'buy', order_type: 'market', quantity: 1, price: 0, stop_loss: null, take_profit: null })
const condForm = reactive({ symbol: '', trigger_type: 'price', trigger_value: 0, trigger_time: null, side: 'buy', quantity: 1, price: 0 })

const statusFlowActive = 0

const statusMap = { pending: '待提交', submitted: '已提交', partial: '部分成交', filled: '全部成交', cancelled: '已取消', rejected: '已拒绝' }
const statusTagMap = { pending: 'info', submitted: 'warning', partial: 'warning', filled: 'success', cancelled: 'danger', rejected: 'danger' }
const statusLabel = (s) => statusMap[s] || s
const statusTagType = (s) => statusTagMap[s] || 'info'

const todayOrders = computed(() => items.value.length)
const filledOrders = computed(() => items.value.filter((i) => i.status === 'filled').length)
const partialOrders = computed(() => items.value.filter((i) => i.status === 'partial').length)
const cancelledOrders = computed(() => items.value.filter((i) => i.status === 'cancelled').length)

const loadOrders = async () => {
  loading.value = true
  try {
    const res = await getOrderList({ page: 1, page_size: 50 })
    items.value = res.data?.items || []
  } catch (e) { console.error(e) }
  loading.value = false
}

const openManualOrderDialog = () => {
  Object.assign(manualForm, { symbol: '', side: 'buy', order_type: 'market', quantity: 1, price: 0, stop_loss: null, take_profit: null })
  manualDialogVisible.value = true
}

const submitManualOrder = () => {
  if (!manualForm.symbol) { ElMessage.warning('请输入品种代码'); return }
  items.value.unshift({
    order_id: 'ORD' + Date.now(),
    symbol: manualForm.symbol,
    side: manualForm.side,
    order_type: manualForm.order_type,
    quantity: manualForm.quantity,
    price: manualForm.price || 0,
    filled_qty: 0,
    status: 'pending',
    created_at: new Date().toISOString().replace('T', ' ').slice(0, 19)
  })
  ElMessage.success('下单成功')
  manualDialogVisible.value = false
}

const openConditionOrderDialog = () => {
  condDialogVisible.value = true
}

const submitConditionOrder = () => {
  if (!condForm.symbol) { ElMessage.warning('请输入品种代码'); return }
  conditionOrders.value.push({
    cond_id: 'COND' + Date.now(),
    ...condForm,
    order_desc: `${condForm.side === 'buy' ? '买入' : '卖出'} ${condForm.symbol} ${condForm.quantity}手`,
    status: 'active'
  })
  ElMessage.success('条件单已创建')
  condDialogVisible.value = false
}

const cancelOrder = (orderId) => {
  const idx = items.value.findIndex((i) => i.order_id === orderId)
  if (idx >= 0) items.value[idx].status = 'cancelled'
  ElMessage.success('已撤单')
}

const cancelCondition = (condId) => {
  conditionOrders.value = conditionOrders.value.filter((c) => c.cond_id !== condId)
  ElMessage.success('条件单已取消')
}

onMounted(loadOrders)
</script>

<style scoped>
.order-page {
  display: flex;
  flex-direction: column;
  gap: 16px;
}
</style>
