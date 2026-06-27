<!--
  文件名: index.vue
  相对路径: src/web/src/views/report/index.vue
  功能: 报告中心，报告列表
  开源协议: AGPL-3.0
  版权与作者: Copyright (c) 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
  创建日期: 2026-06-27
-->
<template>
  <el-card header="报告中心">
    <el-table :data="reports" v-loading="loading" stripe>
      <el-table-column prop="title" label="标题" />
      <el-table-column prop="type" label="类型" width="100" />
      <el-table-column prop="created_at" label="时间" width="180" />
    </el-table>
  </el-card>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { getReportList } from '../../api'

const loading = ref(false)
const reports = ref([])

onMounted(async () => {
  loading.value = true
  try { const res = await getReportList(); reports.value = res.data?.items || [] } catch (e) {}
  loading.value = false
})
</script>
