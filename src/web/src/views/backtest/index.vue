<!--
  文件名: index.vue
  相对路径: src/web/src/views/backtest/index.vue
  功能: 回测分析，参数配置+任务列表
  开源协议: AGPL-3.0
  版权与作者: Copyright (c) 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
  创建日期: 2026-06-27
-->
<template>
  <el-card header="回测分析">
    <el-form :model="form" label-width="100px" style="max-width: 600px; margin-bottom: 20px">
      <el-form-item label="策略"><el-input v-model="form.strategy_code" placeholder="策略代码" /></el-form-item>
      <el-form-item label="品种"><el-input v-model="form.symbol" placeholder="品种代码" /></el-form-item>
      <el-form-item label="起始日期"><el-date-picker v-model="form.start_date" type="date" value-format="YYYY-MM-DD" /></el-form-item>
      <el-form-item label="结束日期"><el-date-picker v-model="form.end_date" type="date" value-format="YYYY-MM-DD" /></el-form-item>
      <el-form-item label="初始资金"><el-input-number v-model="form.initial_capital" :min="10000" :step="10000" /></el-form-item>
      <el-form-item><el-button type="primary" :loading="running" @click="runBacktest">执行回测</el-button></el-form-item>
    </el-form>

    <el-table :data="tasks" v-loading="loading" stripe>
      <el-table-column prop="id" label="ID" width="80" />
      <el-table-column prop="symbol" label="品种" width="120" />
      <el-table-column prop="status" label="状态" width="100">
        <template #default="{ row }"><el-tag :type="row.status === 'completed' ? 'success' : row.status === 'running' ? 'warning' : 'info'" size="small">{{ row.status }}</el-tag></template>
      </el-table-column>
      <el-table-column prop="created_at" label="创建时间" width="180" />
    </el-table>
  </el-card>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { runBacktest, getBacktestTasks } from '../../api'
import { ElMessage } from 'element-plus'

const loading = ref(false)
const running = ref(false)
const tasks = ref([])
const form = reactive({ strategy_code: '', symbol: '', start_date: '', end_date: '', initial_capital: 1000000 })

const loadData = async () => {
  loading.value = true
  try { const res = await getBacktestTasks({ page: 1, page_size: 20 }); tasks.value = res.data?.items || [] } catch (e) {}
  loading.value = false
}

const runBt = async () => {
  running.value = true
  try { await runBacktest(form); ElMessage.success('回测已提交'); loadData() } catch (e) { ElMessage.error('提交失败') }
  running.value = false
}

onMounted(loadData)
</script>
