<!--
  文件名: combo.vue
  相对路径: src/web/src/views/strategy/combo.vue
  功能: 策略组合管理 - 多策略实例信号融合（投票制/加权制/并行独立）
  开源协议: AGPL-3.0
  版权与作者: Copyright (c) 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
  创建日期: 2026-06-27
-->
<template>
  <div class="combo-page">
    <div class="page-card">
      <div class="page-card-header">
        <span class="page-card-title">策略组合</span>
        <el-button type="primary" size="small" @click="openCreate">创建组合</el-button>
      </div>
      <el-table :data="combos" stripe style="width: 100%">
        <el-table-column prop="name" label="组合名称" min-width="160">
          <template #default="{ row }">
            <span style="font-weight: 600; color: #409EFF; cursor: pointer">{{ row.name }}</span>
          </template>
        </el-table-column>
        <el-table-column prop="member_count" label="成员数" width="80" align="center" />
        <el-table-column label="融合规则" width="120">
          <template #default="{ row }">
            <el-tag size="small">{{ getFusionLabel(row.fusion_rule) }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="状态" width="90">
          <template #default="{ row }">
            <el-tag :type="row.status === 'active' ? 'success' : 'info'" size="small">{{ row.status === 'active' ? '活跃' : '就绪' }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="created_at" label="创建时间" width="170" />
        <el-table-column label="操作" width="180">
          <template #default="{ row }">
            <el-button size="small" @click="quickBacktest(row)">快速回测</el-button>
            <el-button size="small" type="danger" @click="deleteCombo(row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>
    </div>

    <el-dialog v-model="createVisible" title="创建策略组合" width="550px">
      <el-form :model="createForm" label-width="100px">
        <el-form-item label="组合名称" required>
          <el-input v-model="createForm.name" placeholder="输入组合名称" />
        </el-form-item>
        <el-form-item label="选择成员策略">
          <el-select v-model="createForm.members" multiple placeholder="选择策略实例" style="width: 100%">
            <el-option v-for="s in availableInstances" :key="s.id" :label="s.name" :value="s.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="融合规则">
          <el-radio-group v-model="createForm.fusion_rule">
            <el-radio value="vote">投票制（过半数通过）</el-radio>
            <el-radio value="weighted">加权制</el-radio>
            <el-radio value="parallel">并行独立</el-radio>
          </el-radio-group>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="createVisible = false">取消</el-button>
        <el-button type="primary" @click="confirmCreate">确认创建</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { getComboList, createCombo, deleteCombo as deleteComboApi } from '../../api'
import { getInstanceList } from '../../api'

const combos = ref([])
const availableInstances = ref([])

const createVisible = ref(false)
const createForm = reactive({ name: '', members: [], fusion_rule: 'vote' })

const loadCombos = async () => {
  try {
    const res = await getComboList({ page: 1, page_size: 100 })
    combos.value = res.data?.items || []
  } catch {
    combos.value = []
  }
}

const loadInstances = async () => {
  try {
    const res = await getInstanceList({ page: 1, page_size: 100 })
    availableInstances.value = (res.data?.items || []).map(i => ({ id: i.id, name: i.name }))
  } catch {
    availableInstances.value = []
  }
}

const openCreate = () => {
  loadInstances()
  createVisible.value = true
}

const confirmCreate = async () => {
  if (!createForm.name) { ElMessage.warning('请输入组合名称'); return }
  try {
    await createCombo({
      name: createForm.name,
      members: createForm.members,
      fusion_rule: createForm.fusion_rule
    })
    createVisible.value = false
    createForm.name = ''
    createForm.members = []
    createForm.fusion_rule = 'vote'
    ElMessage.success('组合创建成功')
    loadCombos()
  } catch (e) {
    ElMessage.error('创建失败: ' + (e.message || e))
  }
}

const quickBacktest = (row) => { ElMessage.info(`正在对 "${row.name}" 进行回测...`) }

const deleteCombo = async (row) => {
  try {
    await ElMessageBox.confirm(`确认删除组合 "${row.name}"?`, '删除确认', { type: 'warning' })
    await deleteComboApi(row.id)
    ElMessage.success('已删除')
    loadCombos()
  } catch { /* 取消 */ }
}

const getFusionLabel = (rule) => {
  const map = { vote: '投票制', weighted: '加权制', parallel: '并行独立' }
  return map[rule] || rule
}

onMounted(() => { loadCombos() })
</script>

<style scoped>
.combo-page { animation: fadeIn 0.3s ease; }
@keyframes fadeIn { from { opacity: 0; transform: translateY(10px); } to { opacity: 1; transform: translateY(0); } }
</style>
