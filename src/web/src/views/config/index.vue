<!-- File: src/web/src/views/config/index.vue -->

<template>
  <div class="config-center-container">
    <el-tabs v-model="activeTab">
      <!-- 数据源配置 -->
      <el-tab-pane label="数据源配置" name="datasource">
        <el-card shadow="hover">
          <template #header>
            <div class="card-header">
              <span>数据源管理</span>
              <el-button type="primary" @click="checkAllDataSources">
                <el-icon><Refresh /></el-icon>
                全部健康检查
              </el-button>
            </div>
          </template>

          <el-table :data="dataSourceList" stripe border>
            <el-table-column prop="name" label="数据源名称" width="150" />
            <el-table-column label="市场覆盖" min-width="200">
              <template #default="{ row }">
                <el-tag v-for="market in row.markets" :key="market" size="small" style="margin-right: 5px">
                  {{ market }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column label="历史K线" width="100" align="center">
              <template #default="{ row }">
                <el-icon v-if="row.supports_history" color="#67c23a"><CircleCheck /></el-icon>
                <el-icon v-else color="#909399"><CircleClose /></el-icon>
              </template>
            </el-table-column>
            <el-table-column label="实时行情" width="100" align="center">
              <template #default="{ row }">
                <el-icon v-if="row.supports_realtime" color="#67c23a"><CircleCheck /></el-icon>
                <el-icon v-else color="#909399"><CircleClose /></el-icon>
              </template>
            </el-table-column>
            <el-table-column label="状态" width="120">
              <template #default="{ row }">
                <el-tag :type="getStatusType(row.status)">
                  {{ getStatusText(row.status) }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column label="依赖包" width="150">
              <template #default="{ row }">
                <el-tag v-if="row.installed" type="success" size="small">已安装</el-tag>
                <el-tag v-else type="info" size="small">{{ row.package }}</el-tag>
              </template>
            </el-table-column>
            <el-table-column label="操作" width="200" fixed="right">
              <template #default="{ row }">
                <el-button link type="primary" size="small" @click="checkDataSource(row.name)">
                  检查
                </el-button>
                <el-button 
                  link 
                  :type="row.enabled ? 'warning' : 'success'" 
                  size="small" 
                  @click="toggleDataSource(row)"
                >
                  {{ row.enabled ? '禁用' : '启用' }}
                </el-button>
                <el-button link type="primary" size="small" @click="editDataSource(row)">
                  配置
                </el-button>
              </template>
            </el-table-column>
          </el-table>
        </el-card>
      </el-tab-pane>

      <!-- 交易接口配置 -->
      <el-tab-pane label="交易接口" name="trading">
        <el-card shadow="hover">
          <template #header>
            <div class="card-header">
              <span>交易接口管理</span>
              <el-button type="primary" @click="checkAllTradingInterfaces">
                <el-icon><Refresh /></el-icon>
                全部健康检查
              </el-button>
            </div>
          </template>

          <el-table :data="tradingInterfaceList" stripe border>
            <el-table-column prop="name" label="接口名称" width="150" />
            <el-table-column label="适用市场" min-width="200">
              <template #default="{ row }">
                <el-tag v-for="market in row.markets" :key="market" size="small" style="margin-right: 5px">
                  {{ market }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column label="下单" width="80" align="center">
              <template #default="{ row }">
                <el-icon v-if="row.can_order" color="#67c23a"><CircleCheck /></el-icon>
                <el-icon v-else color="#909399"><CircleClose /></el-icon>
              </template>
            </el-table-column>
            <el-table-column label="撤单" width="80" align="center">
              <template #default="{ row }">
                <el-icon v-if="row.can_cancel" color="#67c23a"><CircleCheck /></el-icon>
                <el-icon v-else color="#909399"><CircleClose /></el-icon>
              </template>
            </el-table-column>
            <el-table-column label="持仓查询" width="100" align="center">
              <template #default="{ row }">
                <el-icon v-if="row.can_query_position" color="#67c23a"><CircleCheck /></el-icon>
                <el-icon v-else color="#909399"><CircleClose /></el-icon>
              </template>
            </el-table-column>
            <el-table-column label="资金查询" width="100" align="center">
              <template #default="{ row }">
                <el-icon v-if="row.can_query_account" color="#67c23a"><CircleCheck /></el-icon>
                <el-icon v-else color="#909399"><CircleClose /></el-icon>
              </template>
            </el-table-column>
            <el-table-column label="穿透式监管" width="120" align="center">
              <template #default="{ row }">
                <el-tag v-if="row.need_penetration" type="warning" size="small">需要</el-tag>
                <el-tag v-else type="info" size="small">不需要</el-tag>
              </template>
            </el-table-column>
            <el-table-column label="状态" width="120">
              <template #default="{ row }">
                <el-tag :type="getStatusType(row.status)">
                  {{ getStatusText(row.status) }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column label="操作" width="200" fixed="right">
              <template #default="{ row }">
                <el-button link type="primary" size="small" @click="checkTradingInterface(row.name)">
                  检查
                </el-button>
                <el-button link type="primary" size="small" @click="editTradingInterface(row)">
                  配置
                </el-button>
              </template>
            </el-table-column>
          </el-table>
        </el-card>
      </el-tab-pane>
    </el-tabs>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { Refresh, CircleCheck, CircleClose } from '@element-plus/icons-vue'
import { getDataSources, checkDataSource, enableDataSource, disableDataSource, getTradingInterfaces, checkTradingInterface } from '@/api/config'

const activeTab = ref('datasource')
const dataSourceList = ref<any[]>([])
const tradingInterfaceList = ref<any[]>([])

// 获取状态类型
const getStatusType = (status: string) => {
  const map: Record<string, any> = {
    'connected': 'success',
    'disconnected': 'info',
    'error': 'danger',
    'not_configured': 'warning',
    'disabled': ''
  }
  return map[status] || ''
}

// 获取状态文本
const getStatusText = (status: string) => {
  const map: Record<string, string> = {
    'connected': '连接正常',
    'disconnected': '未连接',
    'error': '连接错误',
    'not_configured': '未配置',
    'disabled': '未启用'
  }
  return map[status] || status
}

// 加载数据源列表
const loadDataSources = async () => {
  try {
    const res = await getDataSources()
    dataSourceList.value = res.items || []
  } catch (error) {
    console.error('加载数据源列表失败:', error)
  }
}

// 加载交易接口列表
const loadTradingInterfaces = async () => {
  try {
    const res = await getTradingInterfaces()
    tradingInterfaceList.value = res.items || []
  } catch (error) {
    console.error('加载交易接口列表失败:', error)
  }
}

// 健康检查
const checkDataSource = async (name: string) => {
  try {
    ElMessage.info(`正在检查 ${name}...`)
    await checkDataSource(name)
    ElMessage.success(`${name} 检查完成`)
    loadDataSources()
  } catch (error) {
    ElMessage.error(`检查 ${name} 失败`)
  }
}

const checkAllDataSources = async () => {
  ElMessage.info('正在检查所有数据源...')
  for (const ds of dataSourceList.value) {
    try {
      await checkDataSource(ds.name)
    } catch (error) {
      console.error(`检查 ${ds.name} 失败`, error)
    }
  }
  loadDataSources()
  ElMessage.success('所有数据源检查完成')
}

const checkTradingInterface = async (name: string) => {
  try {
    ElMessage.info(`正在检查 ${name}...`)
    await checkTradingInterface(name)
    ElMessage.success(`${name} 检查完成`)
    loadTradingInterfaces()
  } catch (error) {
    ElMessage.error(`检查 ${name} 失败`)
  }
}

const checkAllTradingInterfaces = async () => {
  ElMessage.info('正在检查所有交易接口...')
  for (const ti of tradingInterfaceList.value) {
    try {
      await checkTradingInterface(ti.name)
    } catch (error) {
      console.error(`检查 ${ti.name} 失败`, error)
    }
  }
  loadTradingInterfaces()
  ElMessage.success('所有交易接口检查完成')
}

// 切换启用/禁用
const toggleDataSource = async (row: any) => {
  try {
    if (row.enabled) {
      await disableDataSource(row.name)
    } else {
      await enableDataSource(row.name)
    }
    loadDataSources()
    ElMessage.success(row.enabled ? '已禁用' : '已启用')
  } catch (error) {
    ElMessage.error(row.enabled ? '禁用失败' : '启用失败')
  }
}

// 编辑配置
const editDataSource = (row: any) => {
  ElMessage.info(`配置 ${row.name} 功能开发中`)
}

const editTradingInterface = (row: any) => {
  ElMessage.info(`配置 ${row.name} 功能开发中`)
}

onMounted(() => {
  loadDataSources()
  loadTradingInterfaces()
})
</script>

<style scoped lang="scss">
.config-center-container {
  padding: 20px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}
</style>
