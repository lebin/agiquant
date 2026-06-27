<!--
  文件名: position.vue
  相对路径: src/web/src/views/system/position.vue
  功能: 持仓管理，持仓快照+浮动盈亏
  开源协议: AGPL-3.0
  版权与作者: Copyright (c) 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
  创建日期: 2026-06-27
-->
<template>
  <el-card header="持仓管理">
    <el-table :data="items" v-loading="loading" stripe>
      <el-table-column prop="symbol" label="品种" width="120" />
      <el-table-column prop="qty" label="数量" width="80" />
      <el-table-column prop="avg_price" label="均价" width="100" />
      <el-table-column prop="current_price" label="现价" width="100" />
      <el-table-column prop="unrealized_pnl" label="浮动盈亏" width="120">
        <template #default="{ row }"><span :class="(row.unrealized_pnl || 0) >= 0 ? 'price-up' : 'price-down'">{{ row.unrealized_pnl?.toFixed(2) }}</span></template>
      </el-table-column>
      <el-table-column prop="timestamp" label="时间" width="180" />
    </el-table>
  </el-card>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { getPositionList } from '../../api'

const loading = ref(false)
const items = ref([])

onMounted(async () => {
  loading.value = true
  try { const res = await getPositionList({ page: 1, page_size: 50 }); items.value = res.data?.items || [] } catch (e) {}
  loading.value = false
})
</script>
