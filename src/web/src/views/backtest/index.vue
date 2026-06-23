<!-- File: src/web/src/views/backtest/index.vue -->

<template>
  <div class="backtest-container">
    <el-card shadow="hover">
      <template #header>
        <div class="card-header">
          <span>回测分析</span>
          <el-button type="primary" @click="handleCreate">
            <el-icon><Plus /></el-icon>
            新建回测
          </el-button>
        </div>
      </template>

      <el-table v-loading="loading" :data="backtestList" stripe border>
        <el-table-column prop="name" label="回测名称" min-width="150" />
        <el-table-column prop="strategy" label="策略" width="120" />
        <el-table-column prop="period" label="回测周期" width="180" />
        <el-table-column prop="profit" label="收益率" width="100">
          <template #default="{ row }">
            <span :class="row.profit >= 0 ? 'text-success' : 'text-danger'">
              {{ row.profit >= 0 ? '+' : '' }}{{ row.profit }}%
            </span>
          </template>
        </el-table-column>
        <el-table-column prop="status" label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="row.status === 'completed' ? 'success' : 'warning'">
              {{ row.status === 'completed' ? '已完成' : '运行中' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="180" fixed="right">
          <template #default="{ row }">
            <el-button type="primary" size="small" @click="handleView(row)">查看</el-button>
            <el-button type="danger" size="small" @click="handleDelete(row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { getBacktests } from '@/api/backtest'

const backtestList = ref<any[]>([])
const loading = ref(false)

const loadBacktests = async () => {
  loading.value = true
  try {
    const res = await getBacktests()
    backtestList.value = res.data || []
  } catch (error) {
    console.error('加载失败:', error)
  } finally {
    loading.value = false
  }
}

const handleCreate = () => {
  ElMessage.info('新建回测功能开发中')
}

const handleView = (row: any) => {
  ElMessage.info(`查看回测: ${row.name}`)
}

const handleDelete = (row: any) => {
  ElMessage.info(`删除回测: ${row.name}`)
}

onMounted(() => {
  loadBacktests()
})
</script>

<style scoped lang="scss">
.backtest-container {
  .card-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
  }
  
  .text-success { color: #67C23A; }
  .text-danger { color: #F56C6C; }
}
</style>
