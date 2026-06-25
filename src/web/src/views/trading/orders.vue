<!-- File: src/web/src/views/trading/orders.vue -->
<!--
  订单管理
  功能：
  1. 订单列表（全部/进行中/已完成）
  2. 新建订单（限价/市价）
  3. 撤单
  4. 订单详情
-->
<template>
  <div class="order-management">
    <el-card shadow="hover">
      <template #header>
        <div class="card-header">
          <span>订单管理</span>
          <el-button type="primary" @click="showCreateDialog"><el-icon><Plus /></el-icon>新建订单</el-button>
        </div>
      </template>

      <!-- 筛选 -->
      <el-form :inline="true" class="filter-form">
        <el-form-item label="状态">
          <el-select v-model="filterStatus" placeholder="全部" clearable>
            <el-option label="全部" value="" />
            <el-option label="待成交" value="pending" />
            <el-option label="部分成交" value="partial" />
            <el-option label="已成交" value="filled" />
            <el-option label="已撤销" value="cancelled" />
          </el-select>
        </el-form-item>
        <el-form-item>
          <el-button type="primary" @click="loadOrders">查询</el-button>
          <el-button @click="filterStatus = ''; loadOrders()">重置</el-button>
        </el-form-item>
      </el-form>

      <!-- 订单列表 -->
      <el-table :data="orders" v-loading="loading">
        <el-table-column prop="order_id" label="订单号" width="180" />
        <el-table-column prop="symbol" label="品种" width="120" />
        <el-table-column label="方向" width="80">
          <template #default="{ row }"><el-tag :type="row.side === 'buy' ? 'success' : 'danger'">{{ row.side === 'buy' ? '买入' : '卖出' }}</el-tag></template>
        </el-table-column>
        <el-table-column prop="quantity" label="数量" width="100" />
        <el-table-column label="价格" width="100">
          <template #default="{ row }">{{ row.price || '-' }}</template>
        </el-table-column>
        <el-table-column label="状态" width="100">
          <template #default="{ row }"><el-tag :type="getStatusType(row.status)">{{ getStatusText(row.status) }}</el-tag></template>
        </el-table-column>
        <el-table-column prop="created_at" label="创建时间" width="180" />
        <el-table-column label="操作" width="150" fixed="right">
          <template #default="{ row }">
            <el-button v-if="canCancel(row)" link type="warning" size="small" @click="cancelOrder(row)">撤单</el-button>
            <el-button link type="primary" size="small" @click="viewDetail(row)">详情</el-button>
          </template>
        </el-table-column>
      </el-table>

      <el-pagination v-model:current-page="currentPage" v-model:page-size="pageSize" :total="total" layout="total, prev, pager, next" @current-change="loadOrders" class="pagination" />
    </el-card>

    <!-- 新建订单对话框 -->
    <el-dialog v-model="createDialogVisible" title="新建订单" width="600px">
      <el-form :model="orderForm" label-width="100px">
        <el-form-item label="交易品种" required><el-input v-model="orderForm.symbol" placeholder="如 rb2501.SHFE" /></el-form-item>
        <el-form-item label="买卖方向" required>
          <el-radio-group v-model="orderForm.side"><el-radio label="buy">买入</el-radio><el-radio label="sell">卖出</el-radio></el-radio-group>
        </el-form-item>
        <el-form-item label="订单类型" required>
          <el-radio-group v-model="orderForm.type"><el-radio label="limit">限价</el-radio><el-radio label="market">市价</el-radio></el-radio-group>
        </el-form-item>
        <el-form-item label="数量" required><el-input-number v-model="orderForm.quantity" :min="0.01" :precision="2" /></el-form-item>
        <el-form-item v-if="orderForm.type === 'limit'" label="价格" required><el-input-number v-model="orderForm.price" :min="0.01" :precision="2" /></el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="createDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="submitOrder">提交</el-button>
      </template>
    </el-dialog>

    <!-- 详情对话框 -->
    <el-dialog v-model="detailDialogVisible" title="订单详情" width="700px">
      <el-descriptions :column="2" border v-if="currentOrder">
        <el-descriptions-item label="订单号">{{ currentOrder.order_id }}</el-descriptions-item>
        <el-descriptions-item label="品种">{{ currentOrder.symbol }}</el-descriptions-item>
        <el-descriptions-item label="方向"><el-tag :type="currentOrder.side === 'buy' ? 'success' : 'danger'">{{ currentOrder.side === 'buy' ? '买入' : '卖出' }}</el-tag></el-descriptions-item>
        <el-descriptions-item label="类型">{{ currentOrder.type === 'limit' ? '限价' : '市价' }}</el-descriptions-item>
        <el-descriptions-item label="数量">{{ currentOrder.quantity }}</el-descriptions-item>
        <el-descriptions-item label="价格">{{ currentOrder.price || '-' }}</el-descriptions-item>
        <el-descriptions-item label="状态"><el-tag :type="getStatusType(currentOrder.status)">{{ getStatusText(currentOrder.status) }}</el-tag></el-descriptions-item>
        <el-descriptions-item label="创建时间">{{ currentOrder.created_at }}</el-descriptions-item>
      </el-descriptions>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Plus } from '@element-plus/icons-vue'
import { getOrderList, createOrder, cancelOrder as cancelOrderApi, getOrderDetail } from '@/api/trading'

const loading = ref(false)
const orders = ref<any[]>([])
const total = ref(0)
const currentPage = ref(1)
const pageSize = ref(20)
const filterStatus = ref('')
const createDialogVisible = ref(false)
const detailDialogVisible = ref(false)
const currentOrder = ref<any>(null)

const orderForm = reactive({ symbol: '', side: 'buy', type: 'limit', quantity: 1, price: 0 })

const loadOrders = async () => {
  loading.value = true
  try {
    const res = await getOrderList(currentPage.value, pageSize.value, undefined, filterStatus.value || undefined)
    orders.value = res.items || []
    total.value = res.total || 0
  } catch { ElMessage.error('加载订单列表失败') }
  finally { loading.value = false }
}

const showCreateDialog = () => { Object.assign(orderForm, { symbol: '', side: 'buy', type: 'limit', quantity: 1, price: 0 }); createDialogVisible.value = true }

const submitOrder = async () => {
  if (!orderForm.symbol || !orderForm.quantity) { ElMessage.warning('请填写完整'); return }
  if (orderForm.type === 'limit' && !orderForm.price) { ElMessage.warning('限价单需填写价格'); return }
  try {
    await createOrder(orderForm); ElMessage.success('订单创建成功'); createDialogVisible.value = false; loadOrders()
  } catch { ElMessage.error('创建失败') }
}

const cancelOrder = (row: any) => {
  ElMessageBox.confirm('确定撤销该订单？').then(async () => {
    try { await cancelOrderApi(row.id); ElMessage.success('已撤销'); loadOrders() }
    catch { ElMessage.error('撤单失败') }
  })
}

const viewDetail = async (row: any) => {
  try { currentOrder.value = await getOrderDetail(row.id); detailDialogVisible.value = true }
  catch { ElMessage.error('获取详情失败') }
}

const canCancel = (order: any) => ['pending', 'partial'].includes(order.status)
const getStatusType = (status: string) => ({ pending: 'warning', partial: 'info', filled: 'success', cancelled: '', rejected: 'danger' }[status] || '')
const getStatusText = (status: string) => ({ pending: '待成交', partial: '部分成交', filled: '已成交', cancelled: '已撤销', rejected: '已拒绝' }[status] || status)

onMounted(() => loadOrders())
</script>

<style scoped lang="scss">
.order-management { padding: 20px; }
.card-header { display: flex; justify-content: space-between; align-items: center; }
.filter-form { margin-bottom: 20px; }
.pagination { margin-top: 20px; justify-content: flex-end; }
</style>