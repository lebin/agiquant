<template>
  <div class="sector-page">
    <div class="page-card">
      <div class="page-card-header">
        <span class="page-card-title">板块敞口</span>
        <el-tag type="info" size="small">上限20%</el-tag>
      </div>

      <el-row :gutter="16">
        <el-col :span="12">
          <el-card shadow="hover">
            <template #header><span>板块敞口分布</span></template>
            <div ref="sectorChart" style="height: 300px"></div>
          </el-card>
        </el-col>
        <el-col :span="12">
          <el-card shadow="hover">
            <template #header><span>备选池状态</span></template>
            <el-table :data="poolData" stripe max-height="300">
              <el-table-column prop="symbol" label="品种" width="100" />
              <el-table-column prop="score" label="综合得分" width="100" />
              <el-table-column prop="profit_ratio" label="盈亏比" width="80" />
              <el-table-column prop="pattern_score" label="形态分" width="80" />
              <el-table-column prop="status" label="状态" width="80">
                <template #default="{ row }">
                  <el-tag :type="row.status === 'active' ? 'success' : 'info'" size="small">
                    {{ row.status === 'active' ? '主攻' : '备选' }}
                  </el-tag>
                </template>
              </el-table-column>
            </el-table>
          </el-card>
        </el-col>
      </el-row>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'

const sectorChart = ref(null)
const poolData = ref([])

onMounted(() => {
  // 初始化板块敞口图表
})
</script>

<style scoped>
.sector-page { animation: fadeIn 0.3s ease; }
@keyframes fadeIn { from { opacity: 0; transform: translateY(10px); } to { opacity: 1; transform: translateY(0); } }
</style>
