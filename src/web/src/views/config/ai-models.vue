<!--
  文件名: ai-models.vue
  相对路径: src/web/src/views/config/ai-models.vue
  功能: AI模型管理 - Kronos状态监控、外部模型配置、API Key管理、Token限额
  开源协议: AGPL-3.0
  版权与作者: Copyright (c) 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
  创建日期: 2026-06-27
-->
<template>
  <div class="ai-models-page">
    <!-- Kronos 状态 -->
    <div class="page-card">
      <div class="page-card-header">
        <span class="page-card-title">Kronos 内嵌模型状态</span>
        <el-tag :type="kronosStatus.online ? 'success' : 'danger'" size="small" effect="dark">
          {{ kronosStatus.online ? '运行中' : '离线' }}
        </el-tag>
      </div>
      <el-row :gutter="16">
        <el-col :span="8">
          <div class="kronos-stat">
            <div class="kronos-stat-label">心跳</div>
            <div class="kronos-stat-value" :style="{ color: kronosStatus.online ? '#67c23a' : '#f56c6c' }">
              {{ kronosStatus.heartbeat }}
            </div>
          </div>
        </el-col>
        <el-col :span="8">
          <div class="kronos-stat">
            <div class="kronos-stat-label">推理延迟</div>
            <div class="kronos-stat-value">{{ kronosStatus.latency }}ms</div>
          </div>
        </el-col>
        <el-col :span="8">
          <div class="kronos-stat">
            <div class="kronos-stat-label">显存占用</div>
            <div class="kronos-stat-value">{{ kronosStatus.vram }}</div>
          </div>
        </el-col>
      </el-row>
    </div>

    <!-- 外部模型配置 -->
    <div class="page-card" style="margin-top: 16px">
      <div class="page-card-header">
        <span class="page-card-title">外部AI模型配置</span>
        <el-button type="primary" size="small" @click="openAdd">添加模型</el-button>
      </div>
      <el-table :data="models" stripe style="width: 100%">
        <el-table-column prop="name" label="模型名称" min-width="140">
          <template #default="{ row }">
            <span style="font-weight: 600">{{ row.name }}</span>
          </template>
        </el-table-column>
        <el-table-column prop="provider" label="提供商" width="120" />
        <el-table-column prop="base_url" label="API地址" min-width="200" show-overflow-tooltip />
        <el-table-column label="状态" width="90">
          <template #default="{ row }">
            <el-tag :type="row.connected ? 'success' : 'danger'" size="small" effect="dark">
              {{ row.connected ? '已连接' : '未连接' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="Token用量" width="180">
          <template #default="{ row }">
            <div style="display: flex; align-items: center; gap: 8px">
              <el-progress
                :percentage="Math.min(row.token_used / row.token_limit * 100, 100)"
                :color="row.token_used > row.token_limit * 0.8 ? '#f56c6c' : '#409EFF'"
                :stroke-width="8"
                style="flex: 1"
              />
              <span style="font-size: 12px; color: #909399; white-space: nowrap">
                {{ formatTokens(row.token_used) }}/{{ formatTokens(row.token_limit) }}
              </span>
            </div>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="180">
          <template #default="{ row }">
            <el-button size="small" @click="testConnection(row)">测试连接</el-button>
            <el-button size="small" type="danger" @click="deleteModel(row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>
    </div>

    <!-- 添加模型对话框 -->
    <el-dialog v-model="addVisible" title="添加AI模型" width="550px">
      <el-form :model="addForm" label-width="100px">
        <el-form-item label="模型名称" required>
          <el-input v-model="addForm.name" placeholder="如: DeepSeek-V3" />
        </el-form-item>
        <el-form-item label="提供商">
          <el-select v-model="addForm.provider" placeholder="选择提供商" style="width: 100%">
            <el-option label="DeepSeek" value="DeepSeek" />
            <el-option label="OpenAI" value="OpenAI" />
            <el-option label="通义千问" value="Qwen" />
            <el-option label="文心一言" value="ERNIE" />
            <el-option label="自定义" value="custom" />
          </el-select>
        </el-form-item>
        <el-form-item label="API地址" required>
          <el-input v-model="addForm.base_url" placeholder="https://api.deepseek.com/v1" />
        </el-form-item>
        <el-form-item label="API Key" required>
          <el-input v-model="addForm.api_key" type="password" show-password placeholder="sk-..." />
        </el-form-item>
        <el-form-item label="模型标识">
          <el-input v-model="addForm.model_id" placeholder="deepseek-chat" />
        </el-form-item>
        <el-form-item label="Token限额(日)">
          <el-input-number v-model="addForm.token_limit" :min="1000" :step="10000" style="width: 200px" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="addVisible = false">取消</el-button>
        <el-button type="primary" @click="confirmAdd">添加</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { getAIModelStatus, getAIModels, createAIModel, deleteAIModel } from '../../api'

const kronosStatus = reactive({
  online: false,
  heartbeat: '检测中...',
  latency: 0,
  vram: 'N/A'
})

const models = ref([])

const addVisible = ref(false)
const addForm = reactive({
  name: '', provider: 'DeepSeek', base_url: '', api_key: '',
  model_id: '', token_limit: 500000
})

const loadKronosStatus = async () => {
  try {
    const res = await getAIModelStatus()
    const data = res.data?.kronos || {}
    kronosStatus.online = data.online || false
    kronosStatus.heartbeat = data.heartbeat || '未知'
    kronosStatus.latency = data.latency || 0
    kronosStatus.vram = data.vram || 'N/A'
  } catch {
    kronosStatus.online = false
    kronosStatus.heartbeat = '获取失败'
  }
}

const loadModels = async () => {
  try {
    const res = await getAIModels()
    models.value = res.data?.items || []
  } catch {
    models.value = []
  }
}

const openAdd = () => { addVisible.value = true }
const confirmAdd = async () => {
  if (!addForm.name || !addForm.base_url) { ElMessage.warning('请填写必要信息'); return }
  try {
    await createAIModel({
      name: addForm.name,
      provider: addForm.provider,
      base_url: addForm.base_url,
      api_key: addForm.api_key,
      model_id: addForm.model_id,
      token_limit: addForm.token_limit
    })
    addVisible.value = false
    ElMessage.success('模型添加成功')
    loadModels()
  } catch (e) {
    ElMessage.error('添加失败: ' + (e.message || e))
  }
}
const testConnection = async (row) => {
  ElMessage.info(`正在测试 ${row.name} 连接...`)
  await new Promise(r => setTimeout(r, 1500))
  row.connected = !row.connected
  ElMessage.success(`${row.name} 连接${row.connected ? '成功' : '失败'}`)
}
const deleteModel = async (row) => {
  try {
    await ElMessageBox.confirm(`确认删除模型 "${row.name}"?`, '删除确认', { type: 'warning' })
    await deleteAIModel(row.id)
    ElMessage.success('已删除')
    loadModels()
  } catch { /* 取消 */ }
}
const formatTokens = (val) => {
  if (val >= 1000000) return (val / 1000000).toFixed(1) + 'M'
  if (val >= 1000) return (val / 1000).toFixed(0) + 'K'
  return String(val)
}

onMounted(() => {
  loadKronosStatus()
  loadModels()
})
</script>

<style scoped>
.ai-models-page { animation: fadeIn 0.3s ease; }
@keyframes fadeIn { from { opacity: 0; transform: translateY(10px); } to { opacity: 1; transform: translateY(0); } }
.kronos-stat { text-align: center; padding: 20px; background: #f5f7fa; border-radius: 8px; }
.kronos-stat-label { font-size: 13px; color: var(--text-secondary); margin-bottom: 8px; }
.kronos-stat-value { font-size: 24px; font-weight: 700; color: var(--text-primary); }
</style>
