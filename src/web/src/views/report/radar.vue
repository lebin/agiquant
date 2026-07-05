<template>
  <div class="radar-page">
    <div class="page-card">
      <div class="page-card-header">
        <span class="page-card-title">绩效雷达图</span>
        <el-tag type="info" size="small">五维评估</el-tag>
      </div>

      <el-row :gutter="16">
        <el-col :span="12">
          <el-card shadow="hover">
            <template #header><span>五维雷达图</span></template>
            <div ref="radarChart" style="height: 400px"></div>
          </el-card>
        </el-col>
        <el-col :span="12">
          <el-card shadow="hover">
            <template #header><span>计划评分列表</span></template>
            <el-table :data="planScores" stripe>
              <el-table-column prop="plan_name" label="计划" min-width="120" />
              <el-table-column prop="total_score" label="总分" width="80" />
              <el-table-column prop="win_rate_score" label="胜率" width="80" />
              <el-table-column prop="profit_ratio_score" label="盈亏比" width="80" />
              <el-table-column prop="drawdown_score" label="回撤" width="80" />
              <el-table-column prop="frequency_score" label="频率" width="80" />
              <el-table-column prop="withdrawal_score" label="提现" width="80" />
              <el-table-column label="状态" width="80">
                <template #default="{ row }">
                  <el-tag :type="row.total_score >= 60 ? 'success' : 'danger'" size="small">
                    {{ row.total_score >= 60 ? '正常' : '休眠' }}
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

const radarChart = ref(null)
const planScores = ref([])

onMounted(() => {
  // 初始化雷达图
})
</script>

<style scoped>
.radar-page { animation: fadeIn 0.3s ease; }
@keyframes fadeIn { from { opacity: 0; transform: translateY(10px); } to { opacity: 1; transform: translateY(0); } }
</style>
