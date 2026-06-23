<!-- File: src/web/src/views/portfolio/index.vue -->

<template>
  <div class="portfolio-container">
    <el-card shadow="hover">
      <template #header>
        <div class="card-header">
          <span>投资组合</span>
          <el-button type="primary" @click="handleCreate">
            <el-icon><Plus /></el-icon>
            新建组合
          </el-button>
        </div>
      </template>

      <el-table v-loading="loading" :data="portfolioList" stripe border>
        <el-table-column prop="name" label="组合名称" min-width="150" />
        <el-table-column prop="totalValue" label="总市值" width="120" />
        <el-table-column prop="profit" label="收益" width="100">
          <template #default="{ row }">
            <span :class="row.profit >= 0 ? 'text-success' : 'text-danger'">
              {{ row.profit >= 0 ? '+' : '' }}{{ row.profit }}%
            </span>
          </template>
        </el-table-column>
        <el-table-column prop="strategyCount" label="策略数" width="80" />
        <el-table-column prop="createTime" label="创建时间" width="160" />
        <el-table-column label="操作" width="180" fixed="right">
          <template #default="{ row }">
            <el-button type="primary" size="small" @click="handleView(row)">详情</el-button>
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
import { getPortfolios } from '@/api/portfolio'

const portfolioList = ref<any[]>([])
const loading = ref(false)

const loadPortfolios = async () => {
  loading.value = true
  try {
    const res = await getPortfolios()
    portfolioList.value = res.data || []
  } catch (error) {
    console.error('加载失败:', error)
  } finally {
    loading.value = false
  }
}

const handleCreate = () => {
  ElMessage.info('新建组合功能开发中')
}

const handleView = (row: any) => {
  ElMessage.info(`查看组合: ${row.name}`)
}

const handleDelete = (row: any) => {
  ElMessage.info(`删除组合: ${row.name}`)
}

onMounted(() => {
  loadPortfolios()
})
</script>

<style scoped lang="scss">
.portfolio-container {
  .card-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
  }
  
  .text-success { color: #67C23A; }
  .text-danger { color: #F56C6C; }
}
</style>
