<template>
  <div class="trades-page">
    <div class="page-card">
      <div class="page-card-header">
        <span class="page-card-title">成交分析</span>
        <div class="btn-group">
          <el-date-picker v-model="dateRange" type="daterange" range-separator="~" start-placeholder="开始日期" end-placeholder="结束日期" size="small" />
        </div>
      </div>

      <el-row :gutter="16" style="margin-bottom: 16px">
        <el-col :span="6">
          <el-card shadow="hover">
            <el-statistic title="总交易次数" :value="stats.total_trades" />
          </el-card>
        </el-col>
        <el-col :span="6">
          <el-card shadow="hover">
            <el-statistic title="胜率" :value="stats.win_rate" suffix="%" />
          </el-card>
        </el-col>
        <el-col :span="6">
          <el-card shadow="hover">
            <el-statistic title="平均盈利" :value="stats.avg_win" prefix="+" suffix="%" />
          </el-card>
        </el-col>
        <el-col :span="6">
          <el-card shadow="hover">
            <el-statistic title="平均亏损" :value="stats.avg_loss" prefix="-" suffix="%" />
          </el-card>
        </el-col>
      </el-row>

      <el-table :data="tradeList" v-loading="loading" stripe>
        <el-table-column prop="date" label="日期" width="120" />
        <el-table-column prop="symbol" label="品种" width="100" />
        <el-table-column label="方向" width="80">
          <template #default="{ row }">
            <el-tag :type="row.direction === 'long' ? 'success' : 'danger'" size="small">
              {{ row.direction === 'long' ? '多' : '空' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="entry_price" label="入场价" width="100" />
        <el-table-column prop="exit_price" label="出场价" width="100" />
        <el-table-column label="盈亏" width="100">
          <template #default="{ row }">
            <span :class="row.pnl >= 0 ? 'price-up' : 'price-down'">
              {{ row.pnl >= 0 ? '+' : '' }}{{ row.pnl }}%
            </span>
          </template>
        </el-table-column>
        <el-table-column prop="hold_days" label="持仓天数" width="100" />
        <el-table-column prop="plan_id" label="归属计划" width="120" />
      </el-table>
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue'

const dateRange = ref([])
const loading = ref(false)
const stats = ref({ total_trades: 0, win_rate: 0, avg_win: 0, avg_loss: 0 })
const tradeList = ref([])
</script>

<style scoped>
.trades-page { animation: fadeIn 0.3s ease; }
@keyframes fadeIn { from { opacity: 0; transform: translateY(10px); } to { opacity: 1; transform: translateY(0); } }
</style>
