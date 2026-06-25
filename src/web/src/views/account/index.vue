<!-- File: src/web/src/views/account/index.vue -->
<!--
  账户管理
  功能：
  1. 账户列表
  2. 创建/编辑/删除账户
  3. 同步余额/持仓
  4. 资金曲线
-->
<template>
  <div class="account-container">
    <!-- 统计 -->
    <el-row :gutter="20" class="stats-row">
      <el-col :xs="24" :sm="12" :md="6" v-for="item in stats" :key="item.label">
        <el-card shadow="hover">
          <div class="stat-item">
            <div class="stat-label">{{ item.label }}</div>
            <div class="stat-value">{{ item.value }}</div>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <!-- 账户列表 -->
    <el-card shadow="hover">
      <template #header>
        <div class="card-header">
          <span>交易账户列表</span>
          <el-button type="primary" @click="handleCreate"><el-icon><Plus /></el-icon>新建账户</el-button>
        </div>
      </template>
      <el-table :data="accountList" v-loading="loading">
        <el-table-column prop="name" label="账户名称" min-width="150" />
        <el-table-column prop="broker" label="券商" width="150" />
        <el-table-column prop="account_type" label="类型" width="100">
          <template #default="{ row }"><el-tag :type="getTypeColor(row.account_type)">{{ getTypeName(row.account_type) }}</el-tag></template>
        </el-table-column>
        <el-table-column label="总资产" width="130" align="right">
          <template #default="{ row }">¥{{ formatMoney(row.balance) }}</template>
        </el-table-column>
        <el-table-column label="可用" width="130" align="right">
          <template #default="{ row }">¥{{ formatMoney(row.available) }}</template>
        </el-table-column>
        <el-table-column prop="status" label="状态" width="100">
          <template #default="{ row }"><el-tag :type="row.status === 'active' ? 'success' : 'info'">{{ row.status === 'active' ? '正常' : '禁用' }}</el-tag></template>
        </el-table-column>
        <el-table-column label="操作" width="280" fixed="right">
          <template #default="{ row }">
            <el-button link type="primary" size="small" @click="handleSyncBalance(row)">同步余额</el-button>
            <el-button link type="success" size="small" @click="handleSyncPositions(row)">同步持仓</el-button>
            <el-button link type="warning" size="small" @click="handleEdit(row)">编辑</el-button>
            <el-button link type="danger" size="small" @click="handleDelete(row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>
      <el-pagination v-model:current-page="currentPage" v-model:page-size="pageSize" :total="total" layout="total, prev, pager, next" @current-change="loadAccounts" class="pagination" />
    </el-card>

    <!-- 编辑对话框 -->
    <el-dialog v-model="dialogVisible" :title="dialogTitle" width="600px">
      <el-form :model="formData" label-width="120px">
        <el-form-item label="账户名称" required><el-input v-model="formData.name" /></el-form-item>
        <el-form-item label="券商" required>
          <el-select v-model="formData.broker" style="width: 100%">
            <el-option label="CTP期货" value="ctp" />
            <el-option label="东方财富" value="eastmoney" />
          </el-select>
        </el-form-item>
        <el-form-item label="账户类型" required>
          <el-select v-model="formData.account_type" style="width: 100%">
            <el-option label="股票" value="stock" />
            <el-option label="期货" value="futures" />
          </el-select>
        </el-form-item>
        <el-form-item label="初始资金">
          <el-input-number v-model="formData.balance" :min="0" :step="10000" style="width: 100%" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" @click="handleSubmit">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Plus } from '@element-plus/icons-vue'
import { getAccounts, createAccount, updateAccount, deleteAccount, syncAccountBalance, syncAccountPositions } from '@/api/account'

const loading = ref(false)
const accountList = ref<any[]>([])
const total = ref(0)
const currentPage = ref(1)
const pageSize = ref(10)
const dialogVisible = ref(false)
const dialogTitle = ref('新建账户')
const isEdit = ref(false)
const editId = ref('')

const stats = ref([
  { label: '账户总数', value: 0 },
  { label: '活跃账户', value: 0 },
  { label: '总资金', value: '¥0' },
  { label: '可用资金', value: '¥0' }
])

const formData = reactive({ name: '', broker: '', account_type: '', balance: 100000 })

const loadAccounts = async () => {
  loading.value = true
  try {
    const res = await getAccounts({ page: currentPage.value, page_size: pageSize.value })
    accountList.value = res.items || []
    total.value = res.total || 0
    updateStats()
  } catch { ElMessage.error('加载失败') }
  finally { loading.value = false }
}

const updateStats = () => {
  stats.value[0].value = accountList.value.length
  stats.value[1].value = accountList.value.filter(a => a.status === 'active').length
  stats.value[2].value = '¥' + accountList.value.reduce((s, a) => s + (a.balance || 0), 0).toFixed(2)
  stats.value[3].value = '¥' + accountList.value.reduce((s, a) => s + (a.available || 0), 0).toFixed(2)
}

const handleCreate = () => { isEdit.value = false; dialogTitle.value = '新建账户'; resetForm(); dialogVisible.value = true }
const handleEdit = (row: any) => { isEdit.value = true; dialogTitle.value = '编辑账户'; editId.value = row.id; Object.assign(formData, row); dialogVisible.value = true }

const handleSubmit = async () => {
  if (!formData.name || !formData.broker || !formData.account_type) { ElMessage.warning('请填写完整'); return }
  try {
    if (isEdit.value) { await updateAccount(editId.value, formData); ElMessage.success('更新成功') }
    else { await createAccount(formData); ElMessage.success('创建成功') }
    dialogVisible.value = false; loadAccounts()
  } catch { ElMessage.error(isEdit.value ? '更新失败' : '创建失败') }
}

const handleSyncBalance = async (row: any) => {
  try { await syncAccountBalance(row.id); ElMessage.success('余额同步成功'); loadAccounts() }
  catch { ElMessage.error('同步失败') }
}

const handleSyncPositions = async (row: any) => {
  try { await syncAccountPositions(row.id); ElMessage.success('持仓同步成功'); loadAccounts() }
  catch { ElMessage.error('同步失败') }
}

const handleDelete = (row: any) => {
  ElMessageBox.confirm(`确定删除 "${row.name}" 吗？`).then(async () => {
    try { await deleteAccount(row.id); ElMessage.success('删除成功'); loadAccounts() }
    catch { ElMessage.error('删除失败') }
  })
}

const resetForm = () => { Object.assign(formData, { name: '', broker: '', account_type: '', balance: 100000 }); editId.value = '' }
const formatMoney = (amount: number) => amount?.toLocaleString('zh-CN', { minimumFractionDigits: 2 }) || '0.00'
const getTypeColor = (type: string) => ({ stock: '', futures: 'warning' }[type] || '')
const getTypeName = (type: string) => ({ stock: '股票', futures: '期货' }[type] || type)

onMounted(() => loadAccounts())
</script>

<style scoped lang="scss">
.account-container { padding: 20px; }
.stats-row { margin-bottom: 20px; }
.stat-item { text-align: center;
  .stat-label { font-size: 14px; color: #909399; margin-bottom: 8px; }
  .stat-value { font-size: 24px; font-weight: bold; }
}
.card-header { display: flex; justify-content: space-between; align-items: center; }
.pagination { margin-top: 20px; display: flex; justify-content: flex-end; }
</style>