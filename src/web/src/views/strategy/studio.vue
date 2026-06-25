<!-- File: src/web/src/views/strategy/studio.vue -->
<!--
  策略工坊 - 自定义策略开发
  功能：
  1. Monaco Editor 代码编辑
  2. 策略保存/验证/部署
  3. 模板库
  4. 因子插入
-->
<template>
  <div class="studio-container">
    <el-card shadow="hover">
      <template #header>
        <div class="studio-header">
          <el-space>
            <el-button type="primary" @click="saveDraft"><el-icon><Document /></el-icon>保存草稿</el-button>
            <el-button type="warning" @click="verifyCode"><el-icon><Check /></el-icon>验证</el-button>
            <el-button type="success" @click="deployStrategy"><el-icon><Upload /></el-icon>部署运行</el-button>
            <el-button @click="loadTemplate"><el-icon><CopyDocument /></el-icon>加载模板</el-button>
          </el-space>
          <span class="strategy-name">{{ strategyName || '未命名策略' }}</span>
        </div>
      </template>

      <el-container>
        <el-aside width="250px" class="studio-sidebar">
          <el-tabs>
            <el-tab-pane label="我的策略">
              <el-tree :data="myStrategies" @node-click="loadStrategy" />
            </el-tab-pane>
            <el-tab-pane label="模板库">
              <el-tree :data="templates" @node-click="loadTemplate" />
            </el-tab-pane>
            <el-tab-pane label="因子库">
              <div v-for="factor in factors" :key="factor.name" class="factor-item" @click="insertFactor(factor)">
                <span>{{ factor.name }}</span>
                <el-tag size="small">{{ factor.category }}</el-tag>
              </div>
            </el-tab-pane>
          </el-tabs>
          <el-button type="text" @click="createNew">+ 新建策略</el-button>
        </el-aside>

        <el-main class="studio-editor">
          <div ref="editorContainer" class="monaco-editor"></div>
        </el-main>

        <el-aside width="300px" class="studio-console">
          <el-tabs>
            <el-tab-pane label="输出日志">
              <div class="log-content" ref="logContainer">
                <div v-for="log in logs" :key="log.time" :class="'log-' + log.level">
                  {{ log.time }} - {{ log.msg }}
                </div>
              </div>
            </el-tab-pane>
            <el-tab-pane label="帮助">
              <div class="help-content">
                <h4>如何编写策略？</h4>
                <p>1. 继承 BaseStrategy</p>
                <p>2. 实现 on_bar 方法</p>
                <p>3. 定义 STRATEGY_ID</p>
              </div>
            </el-tab-pane>
          </el-tabs>
        </el-aside>
      </el-container>
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { Document, Check, Upload, CopyDocument } from '@element-plus/icons-vue'
import * as monaco from 'monaco-editor'

const strategyName = ref('')
const editorContainer = ref<HTMLElement | null>(null)
let editor: monaco.editor.IStandaloneCodeEditor | null = null

const myStrategies = ref<any[]>([])
const templates = ref<any[]>([
  { id: 'template_trend', name: '趋势跟随模板', code: '# 趋势跟随策略模板' },
  { id: 'template_reversal', name: '反转策略模板', code: '# 反转策略模板' }
])
const factors = ref([
  { name: 'RSI', category: '技术' },
  { name: 'MACD', category: '技术' },
  { name: 'ROE', category: '基本面' },
  { name: 'PE', category: '基本面' }
])
const logs = ref<{time: string, level: string, msg: string}[]>([])

const defaultCode = `from src.core.strategy.base_strategy import BaseStrategy
from src.core.models.signal import TradingSignal, SignalAction

class MyStrategy(BaseStrategy):
    STRATEGY_ID = "my_custom_strategy"
    STRATEGY_NAME = "我的自定义策略"

    def get_default_params(self):
        return {
            "stop_loss_pct": 0.025,
            "take_profit_pct": 0.06
        }

    def on_bar(self, bar):
        # 策略逻辑
        return None`

const initEditor = () => {
  if (!editorContainer.value) return
  editor = monaco.editor.create(editorContainer.value, {
    value: defaultCode,
    language: 'python',
    theme: 'vs-dark',
    automaticLayout: true,
    fontSize: 14,
    minimap: { enabled: true }
  })
}

const saveDraft = async () => {
  const code = editor?.getValue() || ''
  logs.value.push({ time: new Date().toLocaleTimeString(), level: 'info', msg: '正在保存草稿...' })
  try {
    const { saveStrategyDraft } = await import('@/api/strategy')
    await saveStrategyDraft({ name: strategyName.value || '未命名策略', code })
    logs.value.push({ time: new Date().toLocaleTimeString(), level: 'info', msg: '策略已保存为草稿' })
    ElMessage.success('保存成功')
    // 刷新我的策略列表
    const { getStrategyList } = await import('@/api/strategy')
    const res = await getStrategyList()
    myStrategies.value = (res.items || []).map((s: any) => ({ id: s.id, name: s.name, code: s.code }))
  } catch {
    // API 不可用时本地保存
    localStorage.setItem(`strategy_draft_${strategyName.value}`, code)
    logs.value.push({ time: new Date().toLocaleTimeString(), level: 'info', msg: '策略已保存为本地草稿' })
    ElMessage.success('保存成功（本地）')
  }
}

const verifyCode = async () => {
  const code = editor?.getValue() || ''
  logs.value.push({ time: new Date().toLocaleTimeString(), level: 'info', msg: '正在验证代码...' })
  try {
    const { verifyStrategy } = await import('@/api/strategy')
    const res = await verifyStrategy({ code })
    logs.value.push({ time: new Date().toLocaleTimeString(), level: 'info', msg: `验证通过 - ${res.message || '无语法错误'}` })
    ElMessage.success('验证通过')
  } catch (e: any) {
    logs.value.push({ time: new Date().toLocaleTimeString(), level: 'error', msg: `验证失败: ${e.message || '未知错误'}` })
    ElMessage.error('验证失败，请查看日志')
  }
}

const deployStrategy = async () => {
  const code = editor?.getValue() || ''
  if (!code.trim()) { ElMessage.warning('请先编写策略代码'); return }
  logs.value.push({ time: new Date().toLocaleTimeString(), level: 'info', msg: '正在部署策略...' })
  try {
    const { deployStrategy: deployApi } = await import('@/api/strategy')
    await deployApi({ name: strategyName.value || '自定义策略', code })
    logs.value.push({ time: new Date().toLocaleTimeString(), level: 'info', msg: '策略已成功部署并开始运行' })
    ElMessage.success('部署成功，策略已开始运行')
  } catch (e: any) {
    logs.value.push({ time: new Date().toLocaleTimeString(), level: 'error', msg: `部署失败: ${e.message || '未知错误'}` })
    ElMessage.error('部署失败，请查看日志')
  }
}

const loadStrategy = (node: any) => {
  if (node.code) { editor?.setValue(node.code); strategyName.value = node.name }
}

const loadTemplate = () => {
  if (templates.value.length > 0) { editor?.setValue(templates.value[0].code); strategyName.value = templates.value[0].name }
}

const insertFactor = (factor: any) => {
  if (!editor) return
  const code = `# 使用因子: ${factor.name}\n${factor.name}_values = factor_engine.calculate(df, '${factor.name}')\n`
  editor.setValue(editor.getValue() + '\n' + code)
  logs.value.push({ time: new Date().toLocaleTimeString(), level: 'info', msg: `插入因子: ${factor.name}` })
}

const createNew = () => {
  editor?.setValue(defaultCode)
  strategyName.value = '新策略'
  logs.value.push({ time: new Date().toLocaleTimeString(), level: 'info', msg: '创建新策略' })
}

onMounted(() => { initEditor() })
</script>

<style scoped lang="scss">
.studio-container { padding: 20px; }
.studio-header { display: flex; justify-content: space-between; align-items: center; }
.studio-sidebar { background: #f5f7fa; padding: 10px; height: 600px; overflow-y: auto; }
.studio-editor { height: 600px; padding: 0; }
.monaco-editor { width: 100%; height: 100%; }
.studio-console { background: #1e1e1e; color: #d4d4d4; padding: 10px; height: 600px; overflow-y: auto; }
.log-content { font-size: 12px; font-family: monospace; }
.log-info { color: #4fc3f7; }
.log-warning { color: #ffb74d; }
.log-error { color: #ef5350; }
.factor-item { padding: 6px 10px; cursor: pointer; display: flex; justify-content: space-between; border-bottom: 1px solid #e4e7ed; }
.factor-item:hover { background: #e4e7ed; }
.help-content { padding: 10px; color: #303133; }
.help-content h4 { margin: 10px 0; }
.help-content p { margin: 4px 0; font-size: 13px; color: #606266; }
</style>