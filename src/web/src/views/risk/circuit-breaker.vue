<!--
  文件名: circuit-breaker.vue
  相对路径: src/web/src/views/risk/circuit-breaker.vue
  功能: 熔断管理，熔断规则+重置
  开源协议: AGPL-3.0
  版权与作者: Copyright (c) 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
  创建日期: 2026-06-27
-->
<template>
  <el-card header="熔断管理">
    <el-button type="primary" size="small" @click="showCreate = true" style="margin-bottom: 12px">新建规则</el-button>
    <el-table :data="rules" v-loading="loading" stripe>
      <el-table-column prop="name" label="名称" />
      <el-table-column prop="threshold" label="阈值" />
      <el-table-column prop="status" label="状态">
        <template #default="{ row }"><el-tag :type="row.status === 'triggered' ? 'danger' : 'success'" size="small">{{ row.status }}</el-tag></template>
      </el-table-column>
      <el-table-column label="操作" width="100">
        <template #default="{ row }"><el-button link type="warning" @click="reset(row.id)">重置</el-button></template>
      </el-table-column>
    </el-table>
    <el-dialog v-model="showCreate" title="新建熔断规则" width="500px">
      <el-form :model="form" label-width="80px">
        <el-form-item label="名称"><el-input v-model="form.name" /></el-form-item>
        <el-form-item label="阈值"><el-input v-model="form.threshold" placeholder="如 -0.05 表示亏损5%" /></el-form-item>
      </el-form>
      <template #footer><el-button @click="showCreate = false">取消</el-button><el-button type="primary" @click="create">确定</el-button></template>
    </el-dialog>
  </el-card>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { getCircuitBreakerRules, createCircuitBreaker, resetCircuitBreaker } from '../../api'
import { ElMessage } from 'element-plus'

const loading = ref(false)
const rules = ref([])
const showCreate = ref(false)
const form = reactive({ name: '', threshold: '' })

const loadData = async () => { loading.value = true; try { const res = await getCircuitBreakerRules(); rules.value = res.data || [] } catch (e) {}; loading.value = false }
const create = async () => { try { await createCircuitBreaker(form); showCreate.value = false; ElMessage.success('创建成功'); loadData() } catch (e) { ElMessage.error('创建失败') } }
const reset = async (id) => { await resetCircuitBreaker(id); ElMessage.success('已重置'); loadData() }
onMounted(loadData)
</script>
