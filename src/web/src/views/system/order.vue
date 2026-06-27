<!--
  文件名: order.vue
  相对路径: src/web/src/views/system/order.vue
  功能: 订单管理，订单列表+状态
  开源协议: AGPL-3.0
  版权与作者: Copyright (c) 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
  创建日期: 2026-06-27
-->
<template>
  <el-card header="订单管理">
    <el-table :data="items" v-loading="loading" stripe>
      <el-table-column prop="order_id" label="订单号" width="160" />
      <el-table-column prop="symbol" label="品种" width="120" />
      <el-table-column prop="side" label="方向" width="80">
        <template #default="{ row }"><el-tag :type="row.side === 'buy' ? 'success' : 'danger'" size="small">{{ row.side === 'buy' ? '买' : '卖' }}</el-tag></template>
      </el-table-column>
      <el-table-column prop="quantity" label="数量" width="80" />
      <el-table-column prop="price" label="价格" width="100" />
      <el-table-column prop="status" label="状态" width="100">
        <template #default="{ row }"><el-tag size="small">{{ row.status }}</el-tag></template>
      </el-table-column>
      <el-table-column prop="created_at" label="时间" width="180" />
    </el-table>
  </el-card>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { getOrderList } from '../../api'

const loading = ref(false)
const items = ref([])

onMounted(async () => {
  loading.value = true
  try { const res = await getOrderList({ page: 1, page_size: 50 }); items.value = res.data?.items || [] } catch (e) {}
  loading.value = false
})
</script>
