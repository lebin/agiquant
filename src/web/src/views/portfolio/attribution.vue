<!--
  文件名: attribution.vue
  相对路径: src/web/src/views/portfolio/attribution.vue
  功能: 归因分析，Brinson归因报告
  开源协议: AGPL-3.0
  版权与作者: Copyright (c) 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
  创建日期: 2026-06-27
-->
<template>
  <el-card header="归因分析">
    <el-form inline>
      <el-form-item label="起始日期"><el-date-picker v-model="startDate" type="date" value-format="YYYY-MM-DD" /></el-form-item>
      <el-form-item label="结束日期"><el-date-picker v-model="endDate" type="date" value-format="YYYY-MM-DD" /></el-form-item>
      <el-form-item><el-button type="primary" @click="loadData">查询</el-button></el-form-item>
    </el-form>
    <el-table :data="items" v-loading="loading" stripe style="margin-top: 12px">
      <el-table-column prop="name" label="资产类别" />
      <el-table-column prop="allocation_effect" label="配置效应" />
      <el-table-column prop="selection_effect" label="选择效应" />
      <el-table-column prop="total_effect" label="总效应" />
    </el-table>
  </el-card>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { getAttribution } from '../../api'

const loading = ref(false)
const items = ref([])
const startDate = ref('')
const endDate = ref('')

const loadData = async () => {
  loading.value = true
  try { const res = await getAttribution({ start_date: startDate.value, end_date: endDate.value }); items.value = res.data || [] } catch (e) {}
  loading.value = false
}
onMounted(loadData)
</script>
