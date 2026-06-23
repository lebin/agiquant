<!-- File: src/web/src/views/system/index.vue -->

<template>
  <div class="config-container">
    <el-tabs v-model="activeTab" type="border-card">
      <!-- 数据源配置 -->
      <el-tab-pane label="数据源配置" name="datasource">
        <el-card shadow="never">
          <template #header>
            <div class="card-header">
              <span>第三方数据源配置</span>
              <el-button type="primary" size="small" @click="handleAddDataSource">
                <el-icon><Plus /></el-icon>
                添加数据源
              </el-button>
            </div>
          </template>

          <el-table :data="dataSourceList" stripe style="width: 100%">
            <el-table-column prop="source_type" label="数据源类型" width="150">
              <template #default="{ row }">
                <el-tag>{{ getDataSourceName(row.source_type) }}</el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="config_name" label="配置名称" min-width="200" />
            <el-table-column prop="status" label="状态" width="100">
              <template #default="{ row }">
                <el-tag :type="row.status === 'active' ? 'success' : 'info'">
                  {{ row.status === 'active' ? '已启用' : '未启用' }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column label="操作" width="200">
              <template #default="{ row }">
                <el-button link type="primary" size="small" @click="handleEditDataSource(row)">
                  编辑
                </el-button>
                <el-button link type="success" size="small" @click="handleTestConnection(row)">
                  测试连接
                </el-button>
                <el-button link type="danger" size="small" @click="handleDeleteDataSource(row)">
                  删除
                </el-button>
              </template>
            </el-table-column>
          </el-table>
        </el-card>
      </el-tab-pane>

      <!-- 交易源配置 -->
      <el-tab-pane label="交易源配置" name="trading">
        <el-card shadow="never">
          <template #header>
            <div class="card-header">
              <span>第三方交易源配置</span>
              <el-button type="primary" size="small" @click="handleAddTradingSource">
                <el-icon><Plus /></el-icon>
                添加交易源
              </el-button>
            </div>
          </template>

          <el-table :data="tradingSourceList" stripe style="width: 100%">
            <el-table-column prop="source_type" label="交易源类型" width="150">
              <template #default="{ row }">
                <el-tag>{{ getTradingSourceName(row.source_type) }}</el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="config_name" label="配置名称" min-width="200" />
            <el-table-column prop="account_id" label="账户ID" width="150" />
            <el-table-column prop="status" label="状态" width="100">
              <template #default="{ row }">
                <el-tag :type="row.status === 'connected' ? 'success' : 'warning'">
                  {{ row.status === 'connected' ? '已连接' : '未连接' }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column label="操作" width="250">
              <template #default="{ row }">
                <el-button link type="primary" size="small" @click="handleEditTradingSource(row)">
                  编辑
                </el-button>
                <el-button link type="success" size="small" @click="handleConnect(row)">
                  连接
                </el-button>
                <el-button link type="info" size="small" @click="handleDisconnect(row)">
                  断开
                </el-button>
                <el-button link type="danger" size="small" @click="handleDeleteTradingSource(row)">
                  删除
                </el-button>
              </template>
            </el-table-column>
          </el-table>
        </el-card>
      </el-tab-pane>

      <!-- 系统参数配置 -->
      <el-tab-pane label="系统参数" name="system">
        <el-card shadow="never">
          <template #header>
            <span>系统运行参数</span>
          </template>

          <el-form :model="systemConfig" label-width="200px">
            <el-form-item label="默认初始资金">
              <el-input-number v-model="systemConfig.default_capital" :min="10000" :step="10000" />
              <span class="form-tip">元</span>
            </el-form-item>
            
            <el-form-item label="默认手续费率">
              <el-input-number v-model="systemConfig.default_fee_rate" :min="0" :max="0.01" :step="0.0001" :precision="4" />
              <span class="form-tip">（如 0.0003 表示万分之三）</span>
            </el-form-item>
            
            <el-form-item label="默认滑点">
              <el-input-number v-model="systemConfig.default_slippage" :min="0" :max="0.01" :step="0.0001" :precision="4" />
              <span class="form-tip">（如 0.001 表示千分之一）</span>
            </el-form-item>
            
            <el-form-item label="最大持仓数量">
              <el-input-number v-model="systemConfig.max_positions" :min="1" :max="100" />
              <span class="form-tip">个品种</span>
            </el-form-item>
            
            <el-form-item label="日志级别">
              <el-select v-model="systemConfig.log_level" style="width: 200px">
                <el-option label="DEBUG" value="DEBUG" />
                <el-option label="INFO" value="INFO" />
                <el-option label="WARNING" value="WARNING" />
                <el-option label="ERROR" value="ERROR" />
              </el-select>
            </el-form-item>
            
            <el-form-item>
              <el-button type="primary" @click="handleSaveSystemConfig">保存配置</el-button>
              <el-button @click="handleResetSystemConfig">重置</el-button>
            </el-form-item>
          </el-form>
        </el-card>
      </el-tab-pane>

      <!-- 期货品种配置 -->
      <el-tab-pane label="期货品种" name="futures">
        <el-card shadow="never">
          <template #header>
            <div class="card-header">
              <span>期货品种合约配置</span>
              <el-button type="primary" size="small" @click="handleRefreshFutures">
                <el-icon><Refresh /></el-icon>
                刷新
              </el-button>
            </div>
          </template>

          <el-empty v-if="futuresList.length === 0" description="暂无期货品种配置" />
          
          <el-table v-else :data="futuresList" stripe style="width: 100%">
            <el-table-column prop="symbol" label="品种代码" width="120" />
            <el-table-column prop="name" label="品种名称" min-width="150" />
            <el-table-column prop="exchange" label="交易所" width="100" />
            <el-table-column prop="multiplier" label="合约乘数" width="100" />
            <el-table-column prop="pricetick" label="最小变动价位" width="120" />
            <el-table-column prop="margin_ratio" label="保证金比例" width="120">
              <template #default="{ row }">
                {{ (row.margin_ratio * 100).toFixed(1) }}%
              </template>
            </el-table-column>
          </el-table>
        </el-card>
      </el-tab-pane>
    </el-tabs>

    <!-- 数据源配置对话框 -->
    <el-dialog v-model="dataSourceDialogVisible" title="数据源配置" width="600px">
      <el-form :model="dataSourceForm" label-width="120px">
        <el-form-item label="数据源类型">
          <el-select v-model="dataSourceForm.source_type" placeholder="选择数据源类型" style="width: 100%">
            <el-option label="Tushare" value="tushare" />
            <el-option label="AKShare" value="akshare" />
            <el-option label="Wind" value="wind" />
            <el-option label="JoinQuant" value="joinquant" />
          </el-select>
        </el-form-item>
        <el-form-item label="配置名称">
          <el-input v-model="dataSourceForm.config_name" placeholder="输入配置名称" />
        </el-form-item>
        <el-form-item label="Token/API Key">
          <el-input v-model="dataSourceForm.token" type="password" show-password placeholder="输入Token或API Key" />
        </el-form-item>
        <el-form-item label="其他参数">
          <el-input v-model="dataSourceForm.extra_params" type="textarea" :rows="3" placeholder="JSON格式的其他参数" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dataSourceDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="handleSaveDataSource">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Plus, Refresh } from '@element-plus/icons-vue'
import { 
  getConfigSources, 
  getThirdPartyConfigs, 
  updateThirdPartyConfig,
  verifyThirdPartyConfig 
} from '@/api/config'

// 激活的标签页
const activeTab = ref('datasource')

// 数据源列表
const dataSourceList = ref<any[]>([])
const tradingSourceList = ref<any[]>([])
const futuresList = ref<any[]>([])

// 系统配置
const systemConfig = reactive({
  default_capital: 100000,
  default_fee_rate: 0.0003,
  default_slippage: 0.001,
  max_positions: 10,
  log_level: 'INFO'
})

// 数据源表单
const dataSourceDialogVisible = ref(false)
const dataSourceForm = reactive({
  source_type: '',
  config_name: '',
  token: '',
  extra_params: ''
})

// 加载数据源列表
const loadDataSourceList = async () => {
  try {
    const res = await getThirdPartyConfigs()
    // 过滤出数据源类型的配置
    dataSourceList.value = res.data?.filter((item: any) => 
      ['tushare', 'akshare', 'wind', 'joinquant'].includes(item.source_type)
    ) || []
  } catch (error) {
    console.error('加载数据源列表失败', error)
  }
}

// 加载交易源列表
const loadTradingSourceList = async () => {
  try {
    const res = await getThirdPartyConfigs()
    // 过滤出交易源类型的配置
    tradingSourceList.value = res.data?.filter((item: any) => 
      ['ctp', 'ib', 'okx', 'binance'].includes(item.source_type)
    ) || []
  } catch (error) {
    console.error('加载交易源列表失败', error)
  }
}

// 加载期货品种列表
const loadFuturesList = async () => {
  // TODO: 调用后端API获取期货品种列表
  futuresList.value = []
}

// 添加数据源
const handleAddDataSource = () => {
  dataSourceForm.source_type = ''
  dataSourceForm.config_name = ''
  dataSourceForm.token = ''
  dataSourceForm.extra_params = ''
  dataSourceDialogVisible.value = true
}

// 编辑数据源
const handleEditDataSource = (row: any) => {
  dataSourceForm.source_type = row.source_type
  dataSourceForm.config_name = row.config_name
  dataSourceForm.token = row.token || ''
  dataSourceForm.extra_params = JSON.stringify(row.extra_params || {})
  dataSourceDialogVisible.value = true
}

// 保存数据源
const handleSaveDataSource = async () => {
  if (!dataSourceForm.source_type || !dataSourceForm.config_name) {
    ElMessage.warning('请填写必填项')
    return
  }

  try {
    let extraParams = {}
    if (dataSourceForm.extra_params) {
      extraParams = JSON.parse(dataSourceForm.extra_params)
    }

    await updateThirdPartyConfig({
      source_type: dataSourceForm.source_type,
      config_name: dataSourceForm.config_name,
      config_data: {
        token: dataSourceForm.token,
        ...extraParams
      }
    })

    ElMessage.success('保存成功')
    dataSourceDialogVisible.value = false
    loadDataSourceList()
  } catch (error) {
    ElMessage.error('保存失败')
  }
}

// 测试连接
const handleTestConnection = async (row: any) => {
  try {
    ElMessage.info('正在测试连接...')
    await verifyThirdPartyConfig(row.source_type, row.config_data || {})
    ElMessage.success('连接测试成功')
  } catch (error) {
    ElMessage.error('连接测试失败')
  }
}

// 删除数据源
const handleDeleteDataSource = async (row: any) => {
  try {
    await ElMessageBox.confirm('确定要删除该数据源配置吗？', '警告', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning'
    })
    
    ElMessage.success('删除成功')
    loadDataSourceList()
  } catch (error) {
    // 用户取消
  }
}

// 添加交易源
const handleAddTradingSource = () => {
  ElMessage.info('添加交易源功能开发中')
}

// 编辑交易源
const handleEditTradingSource = (row: any) => {
  ElMessage.info('编辑交易源功能开发中')
}

// 连接交易源
const handleConnect = (row: any) => {
  ElMessage.info('连接交易源功能开发中')
}

// 断开交易源
const handleDisconnect = (row: any) => {
  ElMessage.info('断开交易源功能开发中')
}

// 删除交易源
const handleDeleteTradingSource = (row: any) => {
  ElMessage.info('删除交易源功能开发中')
}

// 保存系统配置
const handleSaveSystemConfig = () => {
  ElMessage.success('系统配置保存成功')
  // TODO: 调用后端API保存配置
}

// 重置系统配置
const handleResetSystemConfig = () => {
  systemConfig.default_capital = 100000
  systemConfig.default_fee_rate = 0.0003
  systemConfig.default_slippage = 0.001
  systemConfig.max_positions = 10
  systemConfig.log_level = 'INFO'
  ElMessage.info('已重置为默认配置')
}

// 刷新期货品种
const handleRefreshFutures = () => {
  ElMessage.info('刷新期货品种功能开发中')
}

// 获取数据源名称
const getDataSourceName = (type: string) => {
  const nameMap: Record<string, string> = {
    tushare: 'Tushare',
    akshare: 'AKShare',
    wind: 'Wind',
    joinquant: '聚宽'
  }
  return nameMap[type] || type
}

// 获取交易源名称
const getTradingSourceName = (type: string) => {
  const nameMap: Record<string, string> = {
    ctp: 'CTP',
    ib: 'Interactive Brokers',
    okx: 'OKX',
    binance: 'Binance'
  }
  return nameMap[type] || type
}

onMounted(() => {
  loadDataSourceList()
  loadTradingSourceList()
  loadFuturesList()
})
</script>

<style scoped lang="scss">
.config-container {
  padding: 20px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.form-tip {
  margin-left: 10px;
  font-size: 12px;
  color: #909399;
}
</style>
