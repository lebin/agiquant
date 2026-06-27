<!--
  文件名: index.vue
  相对路径: src/web/src/views/config/index.vue
  功能: 配置中心，系统配置展示
  开源协议: AGPL-3.0
  版权与作者: Copyright (c) 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
  创建日期: 2026-06-27
-->
<template>
  <el-card header="配置中心">
    <el-descriptions :column="2" border v-if="config">
      <el-descriptions-item v-for="(val, key) in config" :key="key" :label="key">{{ val }}</el-descriptions-item>
    </el-descriptions>
    <el-empty v-else description="暂无配置数据" />
  </el-card>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { getDashboardStats } from '../../api'

const config = ref(null)
onMounted(async () => {
  try { const res = await getDashboardStats(); config.value = res.data || {} } catch (e) {}
})
</script>
