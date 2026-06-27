<!--
  文件名: audit.vue
  相对路径: src/web/src/views/system/audit.vue
  功能: 审计日志，操作记录查询
  开源协议: AGPL-3.0
  版权与作者: Copyright (c) 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
  创建日期: 2026-06-27
-->
<template>
  <el-card header="审计日志">
    <el-table :data="items" v-loading="loading" stripe>
      <el-table-column prop="user_id" label="用户" width="100" />
      <el-table-column prop="action" label="操作" width="100" />
      <el-table-column prop="resource" label="资源" width="120" />
      <el-table-column prop="status" label="状态" width="80">
        <template #default="{ row }"><el-tag :type="row.status === 'success' ? 'success' : 'danger'" size="small">{{ row.status }}</el-tag></template>
      </el-table-column>
      <el-table-column prop="created_at" label="时间" width="180" />
    </el-table>
    <div style="display: flex; justify-content: flex-end; margin-top: 12px">
      <el-pagination v-model:current-page="page" :total="total" :page-size="20" layout="prev, pager, next" @current-change="loadData" />
    </div>
  </el-card>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { getAuditList } from '../../api'

const loading = ref(false)
const items = ref([])
const total = ref(0)
const page = ref(1)

const loadData = async () => {
  loading.value = true
  try { const res = await getAuditList({ page: page.value, page_size: 20 }); items.value = res.data?.items || []; total.value = res.data?.total || 0 } catch (e) {}
  loading.value = false
}
onMounted(loadData)
</script>
