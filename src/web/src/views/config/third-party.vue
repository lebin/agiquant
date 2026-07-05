<!--
  文件名: third-party.vue
  相对路径: src/web/src/views/config/third-party.vue
  功能: 第三方配置，凭证管理
  开源协议: AGPL-3.0
  版权与作者: Copyright (c) 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
  创建日期: 2026-06-27
-->
<template>
  <el-card header="第三方配置">
    <el-table :data="configs" v-loading="loading" stripe>
      <el-table-column prop="source_type" label="类型" />
      <el-table-column prop="config_name" label="名称" />
      <el-table-column prop="is_active" label="状态" width="80">
        <template #default="{ row }"><el-tag :type="row.is_active ? 'success' : 'info'" size="small">{{ row.is_active ? '启用' : '禁用' }}</el-tag></template>
      </el-table-column>
      <el-table-column label="操作" width="80">
        <template #default="{ row }"><el-button link type="danger" @click="del(row.id)">删除</el-button></template>
      </el-table-column>
    </el-table>
  </el-card>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { getThirdPartyList, deleteThirdParty } from '../../api'
import { ElMessage } from 'element-plus'

const loading = ref(false)
const configs = ref([])

const loadData = async () => { loading.value = true; try { const res = await getThirdPartyList(); configs.value = res.data || [] } catch (e) { ElMessage.error('加载失败') }; loading.value = false }
const del = async (id) => { try { await deleteThirdParty(id); ElMessage.success('已删除'); loadData() } catch (e) { ElMessage.error('删除失败') } }
onMounted(loadData)
</script>
