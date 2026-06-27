<!--
  文件名: index.vue
  相对路径: src/web/src/views/optimizer/index.vue
  功能: 参数优化，Optuna优化+历史记录
  开源协议: AGPL-3.0
  版权与作者: Copyright (c) 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
  创建日期: 2026-06-27
-->
<template>
  <el-card header="参数优化">
    <el-form :model="form" label-width="100px" style="max-width: 600px; margin-bottom: 20px">
      <el-form-item label="策略"><el-input v-model="form.strategy_code" /></el-form-item>
      <el-form-item label="品种"><el-input v-model="form.symbol" /></el-form-item>
      <el-form-item label="优化目标"><el-select v-model="form.objective"><el-option label="最大收益" value="max_return" /><el-option label="夏普比率" value="sharpe" /></el-select></el-form-item>
      <el-form-item label="迭代次数"><el-input-number v-model="form.n_trials" :min="10" :max="1000" /></el-form-item>
      <el-form-item><el-button type="primary" :loading="running" @click="run">执行优化</el-button></el-form-item>
    </el-form>
    <el-table :data="history" stripe>
      <el-table-column prop="id" label="ID" width="80" />
      <el-table-column prop="symbol" label="品种" />
      <el-table-column prop="best_score" label="最优得分" />
      <el-table-column prop="created_at" label="时间" />
    </el-table>
  </el-card>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { runOptimizer, getOptimizerHistory } from '../../api'
import { ElMessage } from 'element-plus'

const running = ref(false)
const history = ref([])
const form = reactive({ strategy_code: '', symbol: '', objective: 'sharpe', n_trials: 100 })

const loadData = async () => { try { const res = await getOptimizerHistory({ limit: 20 }); history.value = res.data || [] } catch (e) {} }
const run = async () => {
  running.value = true
  try { await runOptimizer(form); ElMessage.success('优化已提交'); loadData() } catch (e) { ElMessage.error('提交失败') }
  running.value = false
}
onMounted(loadData)
</script>
