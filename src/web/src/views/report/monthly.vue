<template>
  <div class="monthly-page">
    <div class="page-card">
      <div class="page-card-header">
        <span class="page-card-title">月度报告</span>
        <div class="btn-group">
          <el-date-picker v-model="selectedMonth" type="month" placeholder="选择月份" size="small" />
        </div>
      </div>

      <el-row :gutter="16" style="margin-bottom: 16px">
        <el-col :span="6">
          <el-card shadow="hover">
            <el-statistic title="月度盈亏" :value="monthlyStats.pnl" prefix="+" suffix="%" />
          </el-card>
        </el-col>
        <el-col :span="6">
          <el-card shadow="hover">
            <el-statistic title="交易次数" :value="monthlyStats.trades" />
          </el-card>
        </el-col>
        <el-col :span="6">
          <el-card shadow="hover">
            <el-statistic title="胜率" :value="monthlyStats.win_rate" suffix="%" />
          </el-card>
        </el-col>
        <el-col :span="6">
          <el-card shadow="hover">
            <el-statistic title="提现金额" :value="monthlyStats.withdrawal" prefix="¥" />
          </el-card>
        </el-col>
      </el-row>

      <el-card shadow="hover">
        <template #header><span>月度交易记录</span></template>
        <el-table :data="monthlyTrades" stripe>
          <el-table-column prop="date" label="日期" width="120" />
          <el-table-column prop="symbol" label="品种" width="100" />
          <el-table-column prop="direction" label="方向" width="80" />
          <el-table-column prop="pnl" label="盈亏" width="100" />
          <el-table-column prop="plan_id" label="归属计划" width="120" />
        </el-table>
      </el-card>
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue'

const selectedMonth = ref(new Date())
const monthlyStats = ref({ pnl: 0, trades: 0, win_rate: 0, withdrawal: 0 })
const monthlyTrades = ref([])
</script>

<style scoped>
.monthly-page { animation: fadeIn 0.3s ease; }
@keyframes fadeIn { from { opacity: 0; transform: translateY(10px); } to { opacity: 1; transform: translateY(0); } }
</style>
