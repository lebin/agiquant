<!--
  文件名: index.vue
  相对路径: src/web/src/views/strategy/index.vue
  功能: 策略管理，策略列表+启停控制
  开源协议: AGPL-3.0
  版权与作者: Copyright (c) 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
  创建日期: 2026-06-27
-->
<template>
  <el-card header="策略管理">
    <el-table :data="items" v-loading="loading" stripe>
      <el-table-column prop="id" label="ID" width="80" />
      <el-table-column prop="name" label="名称" />
      <el-table-column prop="strategy_code" label="策略代码" width="150" />
      <el-table-column prop="status" label="状态" width="100">
        <template #default="{ row }">
          <el-tag :type="row.status === 'running' ? 'success' : row.status === 'paused' ? 'warning' : 'info'" size="small">{{ row.status }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="initial_capital" label="初始资金" width="120" />
      <el-table-column label="操作" width="200">
        <template #default="{ row }">
          <el-button-group>
            <el-button v-if="row.status !== 'running'" type="success" size="small" @click="doAction(row.id, 'start')">启动</el-button>
            <el-button v-if="row.status === 'running'" type="warning" size="small" @click="doAction(row.id, 'pause')">暂停</el-button>
            <el-button v-if="row.status === 'paused'" type="info" size="small" @click="doAction(row.id, 'resume')">恢复</el-button>
            <el-button v-if="row.status !== 'stopped'" type="danger" size="small" @click="doAction(row.id, 'stop')">停止</el-button>
          </el-button-group>
        </template>
      </el-table-column>
    </el-table>
    <div style="display: flex; justify-content: flex-end; margin-top: 12px">
      <el-pagination v-model:current-page="page" :total="total" :page-size="20" layout="prev, pager, next" @current-change="loadData" />
    </div>
  </el-card>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { getStrategyList, strategyAction } from '../../api'
import { ElMessage } from 'element-plus'

const loading = ref(false)
const items = ref([])
const total = ref(0)
const page = ref(1)

const loadData = async () => {
  loading.value = true
  try {
    const res = await getStrategyList({ page: page.value, page_size: 20 })
    items.value = res.data?.items || []
    total.value = res.data?.total || 0
  } catch (e) { console.error(e) }
  loading.value = false
}

const doAction = async (id, action) => {
  try {
    await strategyAction(id, action)
    ElMessage.success('操作成功')
    loadData()
  } catch (e) { ElMessage.error(e?.message || '操作失败') }
}

onMounted(loadData)
</script>
