<template>
  <div class="stop-loss-page">
    <div class="page-card">
      <div class="page-card-header">
        <span class="page-card-title">止损监控</span>
        <div class="btn-group">
          <el-radio-group v-model="stopLossType" size="small">
            <el-radio-button value="initial">初始止损</el-radio-button>
            <el-radio-button value="breakeven">保本止损</el-radio-button>
            <el-radio-button value="trailing">追踪止损</el-radio-button>
            <el-radio-button value="weekly">周级防守</el-radio-button>
          </el-radio-group>
        </div>
      </div>

      <el-table :data="stopLossData" v-loading="loading" stripe>
        <el-table-column prop="symbol" label="品种" width="120" />
        <el-table-column label="方向" width="80">
          <template #default="{ row }">
            <el-tag :type="row.direction === 'long' ? 'success' : 'danger'" size="small">
              {{ row.direction === 'long' ? '多' : '空' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="entry_price" label="入场价" width="100" />
        <el-table-column prop="current_price" label="当前价" width="100" />
        <el-table-column prop="stop_loss" label="止损价" width="100" />
        <el-table-column label="止损距离" width="100">
          <template #default="{ row }">
            {{ row.stop_distance }} 点
          </template>
        </el-table-column>
        <el-table-column label="浮盈" width="100">
          <template #default="{ row }">
            <span :class="row.unrealized_pnl >= 0 ? 'price-up' : 'price-down'">
              {{ row.unrealized_pnl >= 0 ? '+' : '' }}{{ row.unrealized_pnl }}%
            </span>
          </template>
        </el-table-column>
        <el-table-column label="止损状态" width="120">
          <template #default="{ row }">
            <el-tag :type="row.pnl_pct > 0 ? 'success' : row.pnl_pct > -3 ? 'warning' : 'danger'" size="small">
              {{ row.pnl_pct > 0 ? '保本止损' : row.pnl_pct > -3 ? '追踪中' : '接近止损' }}
            </el-tag>
          </template>
        </el-table-column>
      </el-table>
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue'

const stopLossType = ref('initial')
const loading = ref(false)
const stopLossData = ref([])
</script>

<style scoped>
.stop-loss-page { animation: fadeIn 0.3s ease; }
@keyframes fadeIn { from { opacity: 0; transform: translateY(10px); } to { opacity: 1; transform: translateY(0); } }
</style>
