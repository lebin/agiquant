<!-- File: src/web/src/views/config/index.vue -->
<!--
  配置中心
  功能：
  1. 数据源配置（13个）
  2. 交易接口配置（8个）
  3. 第三方配置管理
  4. 健康检查
-->
<template>
  <div class="config-center-container">
    <el-tabs v-model="activeTab">
      <!-- 数据源 -->
      <el-tab-pane label="数据源配置" name="datasource">
        <el-card shadow="hover">
          <template #header>
            <div class="card-header"><span>数据源管理</span><el-button type="primary" @click="checkAllDataSources"><el-icon><Refresh /></el-icon>全部检查</el-button></div>
          </template>
          <el-table :data="dataSourceList" stripe>
            <el-table-column prop="name" label="数据源名称" width="150" />
            <el-table-column label="市场覆盖" min-width="200">
              <template #default="{ row }"><el-tag v-for="market in row.markets" :key="market" size="small" style="margin-right: 5px">{{ market }}</el-tag></template>
            </el-table-column>
            <el-table-column label="历史K线" width="100" align="center">
              <template #default="{ row }"><el-icon v-if="row.supports_history" color="#67c23a"><CircleCheck /></el-icon><el-icon v-else color="#909399"><CircleClose /></el-icon></template>
            </el-table-column>
            <el-table-column label="实时行情" width="100" align="center">
              <template #default="{ row }"><el-icon v-if="row.supports_realtime" color="#67c23a"><CircleCheck /></el-icon><el-icon v-else color="#909399"><CircleClose /></el-icon></template>
            </el-table-column>
            <el-table-column label="状态" width="120">
              <template #default="{ row }"><el-tag :type="getStatusType(row.status)">{{ getStatusText(row.status) }}</el-tag></template>
            </el-table-column>
            <el-table-column label="操作" width="200">
              <template #default="{ row }">
                <el-button link type="primary" size="small" @click="checkDataSource(row.name)">检查</el-button>
                <el-button link :type="row.enabled ? 'warning' : 'success'" size="small" @click="toggleDataSource(row)">{{ row.enabled ? '禁用' : '启用' }}</el-button>
              </template>
            </el-table-column>
          </el-table>
        </el-card>
      </el-tab-pane>

      <!-- 交易接口 -->
      <el-tab-pane label="交易接口" name="trading">
        <el-card shadow="hover">
          <template #header><span>交易接口管理</span></template>
          <el-table :data="tradingInterfaceList" stripe>
            <el-table-column prop="name" label="接口名称" width="150" />
            <el-table-column label="适用市场" min-width="200">
              <template #default="{ row }"><el-tag v-for="market in row.markets" :key="market" size="small" style="margin-right: 5px">{{ market }}</el-tag></template>
            </el-table-column>
            <el-table-column label="状态" width="120">
              <template #default="{ row }"><el-tag :type="getStatusType(row.status)">{{ getStatusText(row.status) }}</el-tag></template>
            </el-table-column>
            <el-table-column label="操作" width="150">
              <template #default="{ row }">
                <el-button link type="primary" size="small" @click="checkTradingInterface(row.name)">检查</el-button>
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

const getStatusType = (status: string) => ({ connected: 'success', disconnected: 'info', error: 'danger', not_configured: 'warning', disabled: '' }[status] || '')
const getStatusText = (status: string) => ({ connected: '连接正常', disconnected: '未连接', error: '连接错误', not_configured: '未配置', disabled: '未启用' }[status] || status)

const loadDataSources = async () => {
  try { const res = await getDataSources(); dataSourceList.value = res.items || [] }
  catch { console.error('加载数据源列表失败') }
}

const loadTradingInterfaces = async () => {
  try { const res = await getTradingInterfaces(); tradingInterfaceList.value = res.items || [] }
  catch { console.error('加载交易接口列表失败') }
}

const checkDataSource = async (name: string) => {
  try { ElMessage.info(`正在检查 ${name}...`); await checkDataSource(name); ElMessage.success(`${name} 检查完成`); loadDataSources() }
  catch { ElMessage.error(`检查 ${name} 失败`) }
}

const checkAllDataSources = async () => {
  ElMessage.info('正在检查所有数据源...')
  for (const ds of dataSourceList.value) {
    try { await checkDataSource(ds.name) } catch { console.error(`检查 ${ds.name} 失败`) }
  }
  loadDataSources(); ElMessage.success('所有数据源检查完成')
}

const checkTradingInterface = async (name: string) => {
  try { ElMessage.info(`正在检查 ${name}...`); await checkTradingInterface(name); ElMessage.success(`${name} 检查完成`); loadTradingInterfaces() }
  catch { ElMessage.error(`检查 ${name} 失败`) }
}

const toggleDataSource = async (row: any) => {
  try {
    if (row.enabled) { await disableDataSource(row.name) } else { await enableDataSource(row.name) }
    loadDataSources(); ElMessage.success(row.enabled ? '已禁用' : '已启用')
  } catch { ElMessage.error('操作失败') }
}

onMounted(() => { loadDataSources(); loadTradingInterfaces() })
</script>

<style scoped lang="scss">
.config-center-container { padding: 20px; }
.card-header { display: flex; justify-content: space-between; align-items: center; }
</style>