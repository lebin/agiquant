<!--
  文件名: datasource.vue
  相对路径: src/web/src/views/config/datasource.vue
  功能: 数据源管理，数据源列表+健康检测
  开源协议: AGPL-3.0
  版权与作者: Copyright (c) 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
  创建日期: 2026-06-27
-->
<template>
  <el-card header="数据源管理">
    <el-table :data="sources" v-loading="loading" stripe>
      <el-table-column prop="name" label="名称" />
      <el-table-column prop="type" label="类型" width="120" />
      <el-table-column prop="status" label="状态" width="100">
        <template #default="{ row }"><el-tag :type="row.status === 'healthy' ? 'success' : 'danger'" size="small">{{ row.status || '未知' }}</el-tag></template>
      </el-table-column>
      <el-table-column label="操作" width="100">
        <template #default="{ row }"><el-button link type="primary" @click="check(row.name)">检测</el-button></template>
      </el-table-column>
    </el-table>
  </el-card>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { getDatasourceList, checkDatasource } from '../../api'
import { ElMessage } from 'element-plus'

const loading = ref(false)
const sources = ref([])

const loadData = async () => {
  loading.value = true
  try { const res = await getDatasourceList(); sources.value = res.data || [] } catch (e) {}
  loading.value = false
}
const check = async (name) => {
  try { await checkDatasource(name); ElMessage.success(`${name} 检测正常`) } catch (e) { ElMessage.error(`${name} 检测失败`) }
}
onMounted(loadData)
</script>
