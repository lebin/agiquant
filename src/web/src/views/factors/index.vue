<!-- File: src/web/src/views/factors/index.vue -->
<!--
  因子库管理
  功能：
  1. 因子列表（33个内置因子）
  2. 因子评估（IC/IR）
  3. 自定义因子注册
  4. 因子分类统计
-->
<template>
  <div class="factors-container">
    <el-tabs v-model="activeTab">
      <el-tab-pane label="技术因子" name="technical">
        <factor-list :factors="technicalFactors" category="technical" @evaluate="handleFactorEvaluate" />
      </el-tab-pane>
      <el-tab-pane label="基本面因子" name="fundamental">
        <factor-list :factors="fundamentalFactors" category="fundamental" @evaluate="handleFactorEvaluate" />
      </el-tab-pane>
      <el-tab-pane label="自定义因子" name="custom">
        <factor-list :factors="customFactors" category="custom" @evaluate="handleFactorEvaluate" />
      </el-tab-pane>
    </el-tabs>

    <el-card style="margin-top: 20px">
      <template #header>
        <div class="card-header"><span>因子统计</span><el-button type="primary" @click="showRegisterDialog"><el-icon><Plus /></el-icon>注册自定义因子</el-button></div>
      </template>
      <el-row :gutter="20">
        <el-col :span="6"><el-statistic title="技术因子" :value="technicalFactors.length" /></el-col>
        <el-col :span="6"><el-statistic title="基本面因子" :value="fundamentalFactors.length" /></el-col>
        <el-col :span="6"><el-statistic title="自定义因子" :value="customFactors.length" /></el-col>
        <el-col :span="6"><el-statistic title="因子总数" :value="technicalFactors.length + fundamentalFactors.length + customFactors.length" /></el-col>
      </el-row>
    </el-card>

    <!-- 注册对话框 -->
    <el-dialog v-model="registerDialogVisible" title="注册自定义因子" width="600px">
      <el-form :model="factorForm" label-width="120px">
        <el-form-item label="因子名称" required><el-input v-model="factorForm.name" /></el-form-item>
        <el-form-item label="分类"><el-select v-model="factorForm.category" style="width: 100%"><el-option label="自定义" value="custom" /></el-select></el-form-item>
        <el-form-item label="描述"><el-input v-model="factorForm.description" type="textarea" :rows="3" /></el-form-item>
        <el-form-item label="计算逻辑" required><el-input v-model="factorForm.formula" type="textarea" :rows="5" placeholder="def calc(df): return df['close'].pct_change()" /></el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="registerDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="registerFactor">注册</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted, defineComponent, h } from 'vue'
import { ElMessage } from 'element-plus'
import { Plus } from '@element-plus/icons-vue'
import { getFactorList, registerFactor, evaluateFactor } from '@/api/factor'

// 因子列表组件（内联 defineComponent）
const FactorList = defineComponent({
  props: {
    factors: { type: Array, default: () => [] },
    category: { type: String, default: '' }
  },
  emits: ['evaluate'],
  setup(props, { emit }) {
    const handleEvaluate = (row: any) => {
      emit('evaluate', row)
    }
    return () => h('div', { class: 'factor-list' }, [
      h('el-table', { data: props.factors, stripe: true }, () => [
        h('el-table-column', { prop: 'name', label: '因子名称', width: '150' }),
        h('el-table-column', { prop: 'category', label: '分类', width: '120' }, {
          default: ({ row }: any) => h('el-tag', { size: 'small' }, () => row.category)
        }),
        h('el-table-column', { prop: 'description', label: '描述', 'min-width': '250', 'show-overflow-tooltip': true }),
        h('el-table-column', { label: '操作', width: '150' }, {
          default: ({ row }: any) => h('el-button', {
            link: true,
            type: 'primary',
            size: 'small',
            onClick: () => handleEvaluate(row)
          }, () => '评估')
        })
      ])
    ])
  }
})

const activeTab = ref('technical')
const technicalFactors = ref<any[]>([])
const fundamentalFactors = ref<any[]>([])
const customFactors = ref<any[]>([])
const registerDialogVisible = ref(false)

const factorForm = reactive({ name: '', category: 'custom', description: '', formula: '' })

const loadFactors = async () => {
  try {
    const res = await getFactorList()
    technicalFactors.value = res.items?.filter((f: any) => f.category === 'technical') || []
    fundamentalFactors.value = res.items?.filter((f: any) => f.category === 'fundamental') || []
    customFactors.value = res.items?.filter((f: any) => f.category === 'custom') || []
  } catch { ElMessage.error('加载因子列表失败') }
}

const showRegisterDialog = () => { Object.assign(factorForm, { name: '', category: 'custom', description: '', formula: '' }); registerDialogVisible.value = true }

const registerFactor = async () => {
  if (!factorForm.name || !factorForm.formula) { ElMessage.warning('请填写完整'); return }
  try {
    await registerFactor(factorForm)
    ElMessage.success('注册成功'); registerDialogVisible.value = false; loadFactors()
  } catch { ElMessage.error('注册失败') }
}

const handleFactorEvaluate = async (row: any) => {
  ElMessage.info(`评估因子: ${row.name}`)
  try {
    const res = await evaluateFactor({ factor_name: row.name, symbol: '000001.SZ', start_date: '2025-01-01', end_date: '2026-01-01' })
    ElMessage.success(`IC: ${res.ic_rank || 0}`)
  } catch { ElMessage.error('评估失败') }
}

onMounted(() => loadFactors())
</script>

<style scoped lang="scss">
.factors-container { padding: 20px; }
.card-header { display: flex; justify-content: space-between; align-items: center; }
</style>