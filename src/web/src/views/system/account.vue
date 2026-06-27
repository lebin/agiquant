<!--
  文件名: account.vue
  相对路径: src/web/src/views/system/account.vue
  功能: 资金账户管理
  开源协议: AGPL-3.0
  版权与作者: Copyright (c) 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
  创建日期: 2026-06-27
-->
<template>
  <el-card header="账户管理">
    <el-table :data="items" v-loading="loading" stripe>
      <el-table-column prop="name" label="名称" />
      <el-table-column prop="broker" label="券商" width="120" />
      <el-table-column prop="account_type" label="类型" width="100" />
      <el-table-column prop="status" label="状态" width="80">
        <template #default="{ row }"><el-tag :type="row.status === 'active' ? 'success' : 'info'" size="small">{{ row.status }}</el-tag></template>
      </el-table-column>
      <el-table-column prop="balance" label="余额" width="120" />
    </el-table>
  </el-card>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { getAccountList } from '../../api'

const loading = ref(false)
const items = ref([])

onMounted(async () => {
  loading.value = true
  try { const res = await getAccountList({ page: 1, page_size: 50 }); items.value = res.data?.items || [] } catch (e) {}
  loading.value = false
})
</script>
