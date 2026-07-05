<template>
  <div class="simulation-page">
    <div class="page-card">
      <div class="page-card-header">
        <span class="page-card-title">仿真验证</span>
        <el-tag type="info" size="small">二级账号验证</el-tag>
      </div>

      <el-alert type="info" :closable="false" style="margin-bottom: 16px">
        <template #title>
          仿真验证用于在真实Tick行情下验证回测选出的最优参数，至少运行3个月且最大回撤 < 15%方可转入实盘。
        </template>
      </el-alert>

      <el-form :model="form" label-width="120px">
        <el-form-item label="策略实例">
          <el-select v-model="form.instance_id" placeholder="选择已回测通过的策略实例" style="width: 100%">
            <el-option v-for="item in instances" :key="item.id" :label="item.name" :value="item.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="运行周期">
          <el-input-number v-model="form.months" :min="3" :max="12" />
          <span style="margin-left: 8px; color: #909399">最少3个月</span>
        </el-form-item>
        <el-form-item label="最大回撤阈值">
          <el-input-number v-model="form.max_drawdown" :min="5" :max="20" :step="1" />
          <span style="margin-left: 8px; color: #909399">%</span>
        </el-form-item>
        <el-form-item>
          <el-button type="primary" @click="startSimulation">启动仿真</el-button>
        </el-form-item>
      </el-form>
    </div>

    <div class="page-card" v-if="results.length > 0">
      <div class="page-card-header">
        <span class="page-card-title">仿真结果</span>
      </div>
      <el-table :data="results" stripe>
        <el-table-column prop="instance_name" label="策略实例" min-width="150" />
        <el-table-column prop="duration" label="运行时长" width="100" />
        <el-table-column prop="return_rate" label="收益率" width="100">
          <template #default="{ row }">
            <span :class="row.return_rate >= 0 ? 'price-up' : 'price-down'">
              {{ row.return_rate >= 0 ? '+' : '' }}{{ row.return_rate }}%
            </span>
          </template>
        </el-table-column>
        <el-table-column prop="max_drawdown" label="最大回撤" width="100" />
        <el-table-column prop="status" label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="row.status === 'passed' ? 'success' : row.status === 'failed' ? 'danger' : 'warning'" size="small">
              {{ row.status === 'passed' ? '通过' : row.status === 'failed' ? '未通过' : '运行中' }}
            </el-tag>
          </template>
        </el-table-column>
      </el-table>
    </div>
  </div>
</template>

<script setup>
import { ref, reactive } from 'vue'

const form = reactive({
  instance_id: null,
  months: 3,
  max_drawdown: 15
})

const instances = ref([])
const results = ref([])

const startSimulation = () => {
  ElMessage.info('仿真验证功能开发中')
}
</script>

<style scoped>
.simulation-page { animation: fadeIn 0.3s ease; }
@keyframes fadeIn { from { opacity: 0; transform: translateY(10px); } to { opacity: 1; transform: translateY(0); } }
</style>
