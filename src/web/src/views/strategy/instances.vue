<!-- File: src/web/src/views/strategy/instances.vue -->

<template>
  <div class="strategy-instance-container">
    <el-card shadow="hover">
      <template #header>
        <div class="card-header">
          <span>策略实例管理</span>
          <el-button type="primary" @click="handleCreate">
            <el-icon><Plus /></el-icon>
            新建实例
          </el-button>
        </div>
      </template>

      <!-- 筛选条件 -->
      <el-form :inline="true" class="filter-form">
        <el-form-item label="状态">
          <el-select v-model="filterStatus" placeholder="全部" clearable style="width: 120px">
            <el-option label="激活" value="active" />
            <el-option label="停用" value="inactive" />
          </el-select>
        </el-form-item>
        <el-form-item label="策略">
          <el-select v-model="filterStrategy" placeholder="全部" clearable style="width: 150px">
            <el-option v-for="s in strategyPlugins" :key="s.code" :label="s.name" :value="s.code" />
          </el-select>
        </el-form-item>
        <el-form-item>
          <el-button type="primary" @click="loadInstances">搜索</el-button>
        </el-form-item>
      </el-form>

      <!-- 实例列表 -->
      <el-table v-loading="loading" :data="instanceList" stripe border>
        <el-table-column prop="id" label="ID" width="80" />
        <el-table-column prop="name" label="实例名称" min-width="150" />
        <el-table-column prop="strategy_code" label="策略" width="150" />
        <el-table-column label="品种" min-width="200">
          <template #default="{ row }">
            <el-tag v-for="symbol in row.symbols" :key="symbol" size="small" style="margin-right: 5px">
              {{ symbol }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="initial_capital" label="初始资金" width="120">
          <template #default="{ row }">
            ¥{{ row.initial_capital?.toLocaleString() }}
          </template>
        </el-table-column>
        <el-table-column prop="status" label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="row.status === 'active' ? 'success' : 'info'">
              {{ row.status === 'active' ? '激活' : '停用' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="280" fixed="right">
          <template #default="{ row }">
            <el-button link type="primary" size="small" @click="handleEdit(row)">编辑</el-button>
            <el-button 
              link 
              :type="row.status === 'active' ? 'warning' : 'success'" 
              size="small" 
              @click="handleToggleStatus(row)"
            >
              {{ row.status === 'active' ? '停用' : '激活' }}
            </el-button>
            <el-button link type="success" size="small" @click="handleBacktest(row)">回测</el-button>
            <el-button link type="danger" size="small" @click="handleDelete(row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>

      <el-pagination
        v-model:current-page="currentPage"
        v-model:page-size="pageSize"
        :total="total"
        :page-sizes="[10, 20, 50]"
        layout="total, sizes, prev, pager, next"
        @size-change="loadInstances"
        @current-change="loadInstances"
        class="pagination"
      />
    </el-card>

    <!-- 新建/编辑对话框 -->
    <el-dialog v-model="dialogVisible" :title="dialogTitle" width="700px">
      <el-form :model="formData" label-width="120px">
        <el-form-item label="实例名称" required>
          <el-input v-model="formData.name" placeholder="请输入实例名称" />
        </el-form-item>
        <el-form-item label="选择策略" required>
          <el-select v-model="formData.strategy_code" placeholder="请选择策略" style="width: 100%">
            <el-option v-for="s in strategyPlugins" :key="s.code" :label="s.name" :value="s.code">
              <span>{{ s.name }}</span>
              <span style="float: right; color: #8492a6; font-size: 13px">{{ s.description }}</span>
            </el-option>
          </el-select>
        </el-form-item>
        <el-form-item label="交易品种" required>
          <el-select v-model="formData.symbols" multiple placeholder="请选择品种" style="width: 100%">
            <el-option label="SHFE.rb2401" value="SHFE.rb2401" />
            <el-option label="SHFE.au2406" value="SHFE.au2406" />
            <el-option label="DCE.i2405" value="DCE.i2405" />
            <el-option label="CZCE.MA405" value="CZCE.MA405" />
          </el-select>
        </el-form-item>
        <el-form-item label="初始资金">
          <el-input-number v-model="formData.initial_capital" :min="10000" :step="10000" />
        </el-form-item>
        <el-form-item label="回测周期">
          <el-date-picker
            v-model="dateRange"
            type="daterange"
            range-separator="至"
            start-placeholder="开始日期"
            end-placeholder="结束日期"
            style="width: 100%"
          />
        </el-form-item>
        <el-form-item label="描述">
          <el-input v-model="formData.description" type="textarea" :rows="3" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" @click="handleSubmit">确定</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Plus } from '@element-plus/icons-vue'
import { getStrategyPlugins, createStrategyInstance, updateStrategyInstance, deleteStrategyInstance, activateStrategyInstance, deactivateStrategyInstance, runStrategyBacktest } from '@/api/strategy'

const loading = ref(false)
const instanceList = ref<any[]>([])
const total = ref(0)
const currentPage = ref(1)
const pageSize = ref(20)
const filterStatus = ref('')
const filterStrategy = ref('')
const dialogVisible = ref(false)
const dialogTitle = ref('新建策略实例')
const isEdit = ref(false)
const currentId = ref<number | null>(null)
const strategyPlugins = ref<any[]>([])
const dateRange = ref<[Date, Date] | null>(null)

const formData = reactive({
  name: '',
  strategy_code: '',
  symbols: [] as string[],
  initial_capital: 100000,
  description: ''
})

// 加载策略插件列表
const loadStrategyPlugins = async () => {
  try {
    const res = await getStrategyPlugins()
    strategyPlugins.value = res.data || []
  } catch (error) {
    console.error('加载策略插件失败', error)
  }
}

// 加载实例列表
const loadInstances = async () => {
  loading.value = true
  try {
    const params: any = {
      page: currentPage.value,
      page_size: pageSize.value
    }
    if (filterStatus.value) params.status = filterStatus.value
    if (filterStrategy.value) params.strategy_code = filterStrategy.value
    
    const res = await getStrategyInstances(params)
    instanceList.value = res.data?.items || []
    total.value = res.data?.total || 0
  } catch (error) {
    ElMessage.error('加载策略实例列表失败')
  } finally {
    loading.value = false
  }
}

// 新建
const handleCreate = () => {
  isEdit.value = false
  dialogTitle.value = '新建策略实例'
  resetForm()
  dialogVisible.value = true
}

// 编辑
const handleEdit = (row: any) => {
  isEdit.value = true
  dialogTitle.value = '编辑策略实例'
  currentId.value = row.id
  formData.name = row.name
  formData.strategy_code = row.strategy_code
  formData.symbols = row.symbols || []
  formData.initial_capital = row.initial_capital
  formData.description = row.description || ''
  dialogVisible.value = true
}

// 提交
const handleSubmit = async () => {
  if (!formData.name || !formData.strategy_code || formData.symbols.length === 0) {
    ElMessage.warning('请填写必填项')
    return
  }
  
  try {
    const data: any = {
      ...formData,
      start_date: dateRange.value?.[0]?.toISOString().split('T')[0],
      end_date: dateRange.value?.[1]?.toISOString().split('T')[0]
    }
    
    if (isEdit.value && currentId.value) {
      await updateStrategyInstance(currentId.value, data)
      ElMessage.success('更新成功')
    } else {
      await createStrategyInstance(data)
      ElMessage.success('创建成功')
    }
    
    dialogVisible.value = false
    loadInstances()
  } catch (error) {
    ElMessage.error(isEdit.value ? '更新失败' : '创建失败')
  }
}

// 切换状态
const handleToggleStatus = async (row: any) => {
  try {
    if (row.status === 'active') {
      await deactivateStrategyInstance(row.id)
      ElMessage.success('已停用')
    } else {
      await activateStrategyInstance(row.id)
      ElMessage.success('已激活')
    }
    loadInstances()
  } catch (error) {
    ElMessage.error('操作失败')
  }
}

// 回测
const handleBacktest = async (row: any) => {
  try {
    await runStrategyBacktest(row.id)
    ElMessage.success('回测任务已提交')
  } catch (error) {
    ElMessage.error('提交回测失败')
  }
}

// 删除
const handleDelete = (row: any) => {
  ElMessageBox.confirm(`确定要删除策略实例 "${row.name}" 吗？`, '警告', {
    confirmButtonText: '确定',
    cancelButtonText: '取消',
    type: 'warning'
  }).then(async () => {
    try {
      await deleteStrategyInstance(row.id)
      ElMessage.success('删除成功')
      loadInstances()
    } catch (error) {
      ElMessage.error('删除失败')
    }
  })
}

// 重置表单
const resetForm = () => {
  formData.name = ''
  formData.strategy_code = ''
  formData.symbols = []
  formData.initial_capital = 100000
  formData.description = ''
  dateRange.value = null
  currentId.value = null
}

onMounted(() => {
  loadStrategyPlugins()
  loadInstances()
})
</script>

<style scoped lang="scss">
.strategy-instance-container {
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

.pagination {
  margin-top: 20px;
  justify-content: flex-end;
}
</style>
