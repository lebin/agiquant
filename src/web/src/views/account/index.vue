<!-- File: src/web/src/views/account/index.vue -->

<template>
  <div class="account-container">
    <!-- 统计卡片 -->
    <el-row :gutter="20" class="stats-row">
      <el-col :xs="24" :sm="12" :md="6">
        <el-card shadow="hover">
          <div class="stat-item">
            <div class="stat-label">账户总数</div>
            <div class="stat-value">{{ accountStats.total }}</div>
          </div>
        </el-card>
      </el-col>
      <el-col :xs="24" :sm="12" :md="6">
        <el-card shadow="hover">
          <div class="stat-item">
            <div class="stat-label">活跃账户</div>
            <div class="stat-value success">{{ accountStats.active }}</div>
          </div>
        </el-card>
      </el-col>
      <el-col :xs="24" :sm="12" :md="6">
        <el-card shadow="hover">
          <div class="stat-item">
            <div class="stat-label">总资金</div>
            <div class="stat-value primary">¥{{ formatMoney(accountStats.total_balance) }}</div>
          </div>
        </el-card>
      </el-col>
      <el-col :xs="24" :sm="12" :md="6">
        <el-card shadow="hover">
          <div class="stat-item">
            <div class="stat-label">可用资金</div>
            <div class="stat-value warning">¥{{ formatMoney(accountStats.total_available) }}</div>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <!-- 账户列表 -->
    <el-card shadow="hover">
      <template #header>
        <div class="card-header">
          <span>交易账户列表</span>
          <el-button type="primary" @click="handleCreate">
            <el-icon><Plus /></el-icon>
            新建账户
          </el-button>
        </div>
      </template>

      <el-table v-loading="loading" :data="accountList" stripe border style="width: 100%">
        <el-table-column prop="id" label="ID" width="80" />
        <el-table-column prop="name" label="账户名称" min-width="150" />
        <el-table-column prop="broker" label="券商/交易所" width="150" />
        <el-table-column prop="account_type" label="账户类型" width="120">
          <template #default="{ row }">
            <el-tag :type="getAccountTypeColor(row.account_type)">
              {{ getAccountTypeName(row.account_type) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="balance" label="总资产" width="130" align="right">
          <template #default="{ row }">
            ¥{{ formatMoney(row.balance) }}
          </template>
        </el-table-column>
        <el-table-column prop="available" label="可用资金" width="130" align="right">
          <template #default="{ row }">
            ¥{{ formatMoney(row.available) }}
          </template>
        </el-table-column>
        <el-table-column prop="position_value" label="持仓市值" width="130" align="right">
          <template #default="{ row }">
            ¥{{ formatMoney(row.position_value || 0) }}
          </template>
        </el-table-column>
        <el-table-column prop="status" label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="row.status === 'active' ? 'success' : 'info'">
              {{ row.status === 'active' ? '正常' : '禁用' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="last_sync" label="最后同步" width="180">
          <template #default="{ row }">
            {{ row.last_sync || '-' }}
          </template>
        </el-table-column>
        <el-table-column label="操作" width="280" fixed="right">
          <template #default="{ row }">
            <el-button link type="primary" size="small" @click="handleView(row)">详情</el-button>
            <el-button link type="success" size="small" @click="handleSyncBalance(row)">同步余额</el-button>
            <el-button link type="warning" size="small" @click="handleSyncPositions(row)">同步持仓</el-button>
            <el-button link type="danger" size="small" @click="handleDelete(row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>

      <el-pagination
        v-model:current-page="currentPage"
        v-model:page-size="pageSize"
        :total="total"
        :page-sizes="[10, 20, 50]"
        layout="total, sizes, prev, pager, next, jumper"
        @size-change="handleSizeChange"
        @current-change="handleCurrentChange"
        class="pagination"
      />
    </el-card>

    <!-- 账户详情对话框 -->
    <el-dialog v-model="detailDialogVisible" title="账户详情" width="700px">
      <el-descriptions :column="2" border v-if="currentAccount">
        <el-descriptions-item label="账户ID">{{ currentAccount.id }}</el-descriptions-item>
        <el-descriptions-item label="账户名称">{{ currentAccount.name }}</el-descriptions-item>
        <el-descriptions-item label="券商/交易所">{{ currentAccount.broker }}</el-descriptions-item>
        <el-descriptions-item label="账户类型">{{ getAccountTypeName(currentAccount.account_type) }}</el-descriptions-item>
        <el-descriptions-item label="总资产">¥{{ formatMoney(currentAccount.balance) }}</el-descriptions-item>
        <el-descriptions-item label="可用资金">¥{{ formatMoney(currentAccount.available) }}</el-descriptions-item>
        <el-descriptions-item label="持仓市值">¥{{ formatMoney(currentAccount.position_value || 0) }}</el-descriptions-item>
        <el-descriptions-item label="冻结资金">¥{{ formatMoney(currentAccount.frozen || 0) }}</el-descriptions-item>
        <el-descriptions-item label="状态">
          <el-tag :type="currentAccount.status === 'active' ? 'success' : 'info'">
            {{ currentAccount.status === 'active' ? '正常' : '禁用' }}
          </el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="最后同步">{{ currentAccount.last_sync || '-' }}</el-descriptions-item>
        <el-descriptions-item label="创建时间">{{ currentAccount.created_at }}</el-descriptions-item>
        <el-descriptions-item label="更新时间">{{ currentAccount.updated_at }}</el-descriptions-item>
      </el-descriptions>
    </el-dialog>

    <!-- 新建/编辑账户对话框 -->
    <el-dialog v-model="editDialogVisible" :title="editMode === 'create' ? '新建账户' : '编辑账户'" width="600px">
      <el-form :model="accountForm" label-width="120px">
        <el-form-item label="账户名称" required>
          <el-input v-model="accountForm.name" placeholder="输入账户名称" />
        </el-form-item>
        <el-form-item label="券商/交易所" required>
          <el-select v-model="accountForm.broker" placeholder="选择券商" style="width: 100%">
            <el-option label="CTP期货" value="ctp" />
            <el-option label="东方财富" value="eastmoney" />
            <el-option label="华泰证券" value="huatai" />
            <el-option label="中信证券" value="citics" />
            <el-option label="OKX" value="okx" />
            <el-option label="Binance" value="binance" />
          </el-select>
        </el-form-item>
        <el-form-item label="账户类型" required>
          <el-select v-model="accountForm.account_type" placeholder="选择类型" style="width: 100%">
            <el-option label="股票账户" value="stock" />
            <el-option label="期货账户" value="futures" />
            <el-option label="期权账户" value="option" />
            <el-option label="数字货币" value="crypto" />
          </el-select>
        </el-form-item>
        <el-form-item label="初始资金">
          <el-input-number v-model="accountForm.initial_capital" :min="0" :step="10000" style="width: 100%" />
        </el-form-item>
        <el-form-item label="备注">
          <el-input v-model="accountForm.remark" type="textarea" :rows="3" placeholder="输入备注信息" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="editDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="handleSaveAccount">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Plus } from '@element-plus/icons-vue'
import { getAccounts, createAccount, updateAccount, deleteAccount, syncAccountBalance, syncAccountPositions } from '@/api/account'

// 统计数据
const accountStats = ref({
  total: 0,
  active: 0,
  total_balance: 0,
  total_available: 0
})

// 表格数据
const loading = ref(false)
const accountList = ref<any[]>([])
const total = ref(0)
const currentPage = ref(1)
const pageSize = ref(10)

// 详情对话框
const detailDialogVisible = ref(false)
const currentAccount = ref<any>(null)

// 编辑对话框
const editDialogVisible = ref(false)
const editMode = ref<'create' | 'edit'>('create')
const accountForm = reactive({
  id: '',
  name: '',
  broker: '',
  account_type: '',
  initial_capital: 100000,
  remark: ''
})

// 加载账户列表
const loadAccounts = async () => {
  loading.value = true
  try {
    const res = await getAccounts({
      page: currentPage.value,
      page_size: pageSize.value
    })
    accountList.value = res.data?.items || []
    total.value = res.data?.total || 0
    
    // 更新统计
    updateStats()
  } catch (error) {
    console.error('加载账户列表失败', error)
    ElMessage.error('加载账户列表失败')
  } finally {
    loading.value = false
  }
}

// 更新统计数据
const updateStats = () => {
  accountStats.value.total = accountList.value.length
  accountStats.value.active = accountList.value.filter(a => a.status === 'active').length
  accountStats.value.total_balance = accountList.value.reduce((sum, a) => sum + (a.balance || 0), 0)
  accountStats.value.total_available = accountList.value.reduce((sum, a) => sum + (a.available || 0), 0)
}

// 查看详情
const handleView = (row: any) => {
  currentAccount.value = row
  detailDialogVisible.value = true
}

// 新建账户
const handleCreate = () => {
  editMode.value = 'create'
  Object.assign(accountForm, {
    id: '',
    name: '',
    broker: '',
    account_type: '',
    initial_capital: 100000,
    remark: ''
  })
  editDialogVisible.value = true
}

// 编辑账户
const handleEdit = (row: any) => {
  editMode.value = 'edit'
  Object.assign(accountForm, row)
  editDialogVisible.value = true
}

// 保存账户
const handleSaveAccount = async () => {
  if (!accountForm.name || !accountForm.broker || !accountForm.account_type) {
    ElMessage.warning('请填写必填项')
    return
  }

  try {
    if (editMode.value === 'create') {
      await createAccount(accountForm)
      ElMessage.success('创建成功')
    } else {
      await updateAccount(accountForm.id, accountForm)
      ElMessage.success('更新成功')
    }
    
    editDialogVisible.value = false
    loadAccounts()
  } catch (error) {
    ElMessage.error(editMode.value === 'create' ? '创建失败' : '更新失败')
  }
}

// 同步余额
const handleSyncBalance = async (row: any) => {
  try {
    ElMessage.info('正在同步余额...')
    await syncAccountBalance(row.id)
    ElMessage.success('余额同步成功')
    loadAccounts()
  } catch (error) {
    ElMessage.error('余额同步失败')
  }
}

// 同步持仓
const handleSyncPositions = async (row: any) => {
  try {
    ElMessage.info('正在同步持仓...')
    await syncAccountPositions(row.id)
    ElMessage.success('持仓同步成功')
    loadAccounts()
  } catch (error) {
    ElMessage.error('持仓同步失败')
  }
}

// 删除账户
const handleDelete = async (row: any) => {
  try {
    await ElMessageBox.confirm(`确定要删除账户 "${row.name}" 吗？`, '警告', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning'
    })
    
    await deleteAccount(row.id)
    ElMessage.success('删除成功')
    loadAccounts()
  } catch (error) {
    // 用户取消
  }
}

// 分页大小变化
const handleSizeChange = () => {
  loadAccounts()
}

// 页码变化
const handleCurrentChange = () => {
  loadAccounts()
}

// 格式化金额
const formatMoney = (amount: number) => {
  return amount.toLocaleString('zh-CN', { minimumFractionDigits: 2, maximumFractionDigits: 2 })
}

// 获取账户类型颜色
const getAccountTypeColor = (type: string) => {
  const colorMap: Record<string, string> = {
    stock: '',
    futures: 'warning',
    option: 'success',
    crypto: 'danger'
  }
  return colorMap[type] || ''
}

// 获取账户类型名称
const getAccountTypeName = (type: string) => {
  const nameMap: Record<string, string> = {
    stock: '股票',
    futures: '期货',
    option: '期权',
    crypto: '数字货币'
  }
  return nameMap[type] || type
}

onMounted(() => {
  loadAccounts()
})
</script>

<style scoped lang="scss">
.account-container {
  padding: 20px;
}

.stats-row {
  margin-bottom: 20px;
}

.stat-item {
  text-align: center;
  
  .stat-label {
    font-size: 14px;
    color: #909399;
    margin-bottom: 8px;
  }
  
  .stat-value {
    font-size: 24px;
    font-weight: bold;
    
    &.success {
      color: #67C23A;
    }
    
    &.primary {
      color: #409EFF;
    }
    
    &.warning {
      color: #E6A23C;
    }
  }
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.pagination {
  margin-top: 20px;
  display: flex;
  justify-content: flex-end;
}
</style>
