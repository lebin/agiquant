<template>
  <div class="order-management">
    <el-card shadow="hover">
      <template #header>
        <div class="card-header">
          <span>订单管理</span>
          <el-button type="primary" @click="showCreateDialog">
            <el-icon><Plus /></el-icon>
            新建订单
          </el-button>
        </div>
      </template>

      <!-- 筛选条件 -->
      <el-form :inline="true" class="filter-form">
        <el-form-item label="账户">
          <el-select v-model="filters.account_id" placeholder="选择账户" clearable>
            <el-option label="全部" :value="null" />
            <el-option v-for="acc in accounts" :key="acc.id" :label="acc.name" :value="acc.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="状态">
          <el-select v-model="filters.status" placeholder="选择状态" clearable>
            <el-option label="全部" value="" />
            <el-option label="待成交" value="pending" />
            <el-option label="部分成交" value="partially_filled" />
            <el-option label="已成交" value="filled" />
            <el-option label="已撤销" value="cancelled" />
            <el-option label="已拒绝" value="rejected" />
          </el-select>
        </el-form-item>
        <el-form-item>
          <el-button type="primary" @click="loadOrders">查询</el-button>
          <el-button @click="resetFilters">重置</el-button>
        </el-form-item>
      </el-form>

      <!-- 订单列表 -->
      <el-table :data="orders" stripe border v-loading="loading">
        <el-table-column prop="order_id" label="订单号" width="180" />
        <el-table-column prop="symbol" label="品种" width="120" />
        <el-table-column label="方向" width="80">
          <template #default="{ row }">
            <el-tag :type="row.side === 'buy' ? 'success' : 'danger'">
              {{ row.side === 'buy' ? '买入' : '卖出' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="类型" width="80">
          <template #default="{ row }">
            <el-tag size="small">{{ row.type === 'limit' ? '限价' : '市价' }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="quantity" label="数量" width="100" />
        <el-table-column prop="price" label="价格" width="100">
          <template #default="{ row }">
            {{ row.price || '-' }}
          </template>
        </el-table-column>
        <el-table-column prop="filled_quantity" label="成交数量" width="100" />
        <el-table-column label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="getStatusType(row.status)">
              {{ getStatusText(row.status) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="created_at" label="创建时间" width="180">
          <template #default="{ row }">
            {{ formatTime(row.created_at) }}
          </template>
        </el-table-column>
        <el-table-column label="操作" width="150" fixed="right">
          <template #default="{ row }">
            <el-button 
              v-if="canCancel(row)" 
              link 
              type="warning" 
              size="small" 
              @click="cancelOrder(row)"
            >
              撤单
            </el-button>
            <el-button link type="primary" size="small" @click="viewDetail(row)">
              详情
            </el-button>
          </template>
        </el-table-column>
      </el-table>

      <!-- 分页 -->
      <el-pagination
        v-model:current-page="pagination.page"
        v-model:page-size="pagination.page_size"
        :total="pagination.total"
        layout="total, prev, pager, next"
        @current-change="loadOrders"
        style="margin-top: 20px; justify-content: flex-end"
      />
    </el-card>

    <!-- 新建订单对话框 -->
    <el-dialog v-model="createDialogVisible" title="新建订单" width="600px">
      <el-form :model="orderForm" label-width="100px">
        <el-form-item label="账户" required>
          <el-select v-model="orderForm.account_id" placeholder="选择账户">
            <el-option v-for="acc in accounts" :key="acc.id" :label="acc.name" :value="acc.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="交易品种" required>
          <el-input v-model="orderForm.symbol" placeholder="如：SHFE.rb2401" />
        </el-form-item>
        <el-form-item label="买卖方向" required>
          <el-radio-group v-model="orderForm.side">
            <el-radio label="buy">买入</el-radio>
            <el-radio label="sell">卖出</el-radio>
          </el-radio-group>
        </el-form-item>
        <el-form-item label="订单类型" required>
          <el-radio-group v-model="orderForm.type">
            <el-radio label="limit">限价单</el-radio>
            <el-radio label="market">市价单</el-radio>
          </el-radio-group>
        </el-form-item>
        <el-form-item label="数量" required>
          <el-input-number v-model="orderForm.quantity" :min="0.01" :precision="2" />
        </el-form-item>
        <el-form-item v-if="orderForm.type === 'limit'" label="价格" required>
          <el-input-number v-model="orderForm.price" :min="0.01" :precision="2" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="createDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="submitOrder" :loading="submitting">提交</el-button>
      </template>
    </el-dialog>

    <!-- 订单详情对话框 -->
    <el-dialog v-model="detailDialogVisible" title="订单详情" width="700px">
      <el-descriptions :column="2" border v-if="currentOrder">
        <el-descriptions-item label="订单号">{{ currentOrder.order_id }}</el-descriptions-item>
        <el-descriptions-item label="账户ID">{{ currentOrder.account_id }}</el-descriptions-item>
        <el-descriptions-item label="交易品种">{{ currentOrder.symbol }}</el-descriptions-item>
        <el-descriptions-item label="方向">
          <el-tag :type="currentOrder.side === 'buy' ? 'success' : 'danger'">
            {{ currentOrder.side === 'buy' ? '买入' : '卖出' }}
          </el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="类型">{{ currentOrder.type === 'limit' ? '限价' : '市价' }}</el-descriptions-item>
        <el-descriptions-item label="数量">{{ currentOrder.quantity }}</el-descriptions-item>
        <el-descriptions-item label="价格">{{ currentOrder.price || '-' }}</el-descriptions-item>
        <el-descriptions-item label="成交数量">{{ currentOrder.filled_quantity }}</el-descriptions-item>
        <el-descriptions-item label="状态">
          <el-tag :type="getStatusType(currentOrder.status)">
            {{ getStatusText(currentOrder.status) }}
          </el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="手续费">{{ currentOrder.commission || 0 }}</el-descriptions-item>
        <el-descriptions-item label="创建时间" :span="2">{{ formatTime(currentOrder.created_at) }}</el-descriptions-item>
        <el-descriptions-item label="更新时间" :span="2">{{ formatTime(currentOrder.updated_at) }}</el-descriptions-item>
      </el-descriptions>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Plus } from '@element-plus/icons-vue'

const loading = ref(false)
const createDialogVisible = ref(false)
const detailDialogVisible = ref(false)
const submitting = ref(false)
const orders = ref<any[]>([])
const accounts = ref<any[]>([])
const currentOrder = ref<any>(null)

const filters = reactive({
  account_id: null as number | null,
  status: ''
})

const pagination = reactive({
  page: 1,
  page_size: 20,
  total: 0
})

const orderForm = reactive({
  account_id: null as number | null,
  symbol: '',
  side: 'buy',
  type: 'limit',
  quantity: 1,
  price: 0
})

// 加载订单列表
const loadOrders = async () => {
  loading.value = true
  try {
    // TODO: 调用真实API
    // const res = await getOrderList(pagination.page, pagination.page_size, filters.account_id, filters.status)
    
    // 模拟数据
    orders.value = [
      {
        id: 1,
        order_id: 'ORD20260623140001A1B2C3',
        account_id: 1,
        symbol: 'SHFE.rb2401',
        side: 'buy',
        type: 'limit',
        quantity: 10,
        price: 3500,
        filled_quantity: 0,
        status: 'pending',
        commission: 0,
        created_at: new Date().toISOString(),
        updated_at: new Date().toISOString()
      }
    ]
    pagination.total = 1
  } catch (error) {
    ElMessage.error('加载订单列表失败')
  } finally {
    loading.value = false
  }
}

// 加载账户列表
const loadAccounts = async () => {
  try {
    // TODO: 调用真实API
    accounts.value = [
      { id: 1, name: '测试账户1' },
      { id: 2, name: '测试账户2' }
    ]
  } catch (error) {
    console.error('加载账户失败', error)
  }
}

// 显示新建订单对话框
const showCreateDialog = () => {
  orderForm.account_id = accounts.value[0]?.id || null
  orderForm.symbol = ''
  orderForm.side = 'buy'
  orderForm.type = 'limit'
  orderForm.quantity = 1
  orderForm.price = 0
  createDialogVisible.value = true
}

// 提交订单
const submitOrder = async () => {
  if (!orderForm.account_id || !orderForm.symbol || !orderForm.quantity) {
    ElMessage.warning('请填写完整信息')
    return
  }
  
  if (orderForm.type === 'limit' && !orderForm.price) {
    ElMessage.warning('限价单必须填写价格')
    return
  }
  
  submitting.value = true
  try {
    // TODO: 调用真实API
    // await createOrder(orderForm)
    
    ElMessage.success('订单创建成功')
    createDialogVisible.value = false
    loadOrders()
  } catch (error) {
    ElMessage.error('订单创建失败')
  } finally {
    submitting.value = false
  }
}

// 撤销订单
const cancelOrder = async (order: any) => {
  try {
    await ElMessageBox.confirm('确定要撤销该订单吗？', '提示', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning'
    })
    
    // TODO: 调用真实API
    // await cancelOrderApi(order.id)
    
    ElMessage.success('订单已撤销')
    loadOrders()
  } catch (error) {
    if (error !== 'cancel') {
      ElMessage.error('撤单失败')
    }
  }
}

// 查看详情
const viewDetail = (order: any) => {
  currentOrder.value = order
  detailDialogVisible.value = true
}

// 重置筛选
const resetFilters = () => {
  filters.account_id = null
  filters.status = ''
  loadOrders()
}

// 判断是否可以撤单
const canCancel = (order: any) => {
  return ['pending', 'partially_filled'].includes(order.status)
}

// 获取状态类型
const getStatusType = (status: string) => {
  const map: Record<string, any> = {
    'pending': 'warning',
    'partially_filled': 'info',
    'filled': 'success',
    'cancelled': '',
    'rejected': 'danger'
  }
  return map[status] || ''
}

// 获取状态文本
const getStatusText = (status: string) => {
  const map: Record<string, string> = {
    'pending': '待成交',
    'partially_filled': '部分成交',
    'filled': '已成交',
    'cancelled': '已撤销',
    'rejected': '已拒绝'
  }
  return map[status] || status
}

// 格式化时间
const formatTime = (time: string) => {
  if (!time) return '-'
  return new Date(time).toLocaleString('zh-CN')
}

onMounted(() => {
  loadAccounts()
  loadOrders()
})
</script>

<style scoped lang="scss">
.order-management {
  padding: 20px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.filter-form {
  margin-bottom: 20px;
}
</style>
