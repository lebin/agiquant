<!--
  文件名: factors.vue
  相对路径: src/web/src/views/config/factors.vue
  功能: 因子库，内置因子列表
  开源协议: AGPL-3.0
  版权与作者: Copyright (c) 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
  创建日期: 2026-06-27
-->
<template>
  <el-card header="因子库">
    <el-table :data="factors" v-loading="loading" stripe>
      <el-table-column prop="name" label="名称" />
      <el-table-column prop="category" label="类别" width="120" />
      <el-table-column prop="description" label="描述" />
    </el-table>
  </el-card>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { getFactorList } from '../../api'

const loading = ref(false)
const factors = ref([])

onMounted(async () => {
  loading.value = true
  try { const res = await getFactorList({}); factors.value = res.data || [] } catch (e) {}
  loading.value = false
})
</script>
