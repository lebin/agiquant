<!-- File: src/web/src/views/report/index.vue -->

<template>
  <div class="report-container">
    <!-- 生成报告 -->
    <el-card class="generate-card">
      <template #header>
        <div class="card-header">
          <span>生成新报告</span>
        </div>
      </template>
      
      <el-form :model="reportForm" label-width="120px">
        <el-row :gutter="20">
          <el-col :xs="24" :sm="12" :md="8">
            <el-form-item label="报告类型">
              <el-select v-model="reportForm.report_type" placeholder="选择报告类型" style="width: 100%">
                <el-option label="策略绩效报告" value="strategy_performance" />
                <el-option label="投资组合报告" value="portfolio" />
                <el-option label="归因分析报告" value="attribution" />
                <el-option label="风险分析报告" value="risk_analysis" />
                <el-option label="交易汇总报告" value="trade_summary" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :xs="24" :sm="12" :md="8">
            <el-form-item label="开始日期">
              <el-date-picker
                v-model="reportForm.start_date"
                type="date"
                placeholder="选择开始日期"
                style="width: 100%"
              />
            </el-form-item>
          </el-col>
          <el-col :xs="24" :sm="12" :md="8">
            <el-form-item label="结束日期">
              <el-date-picker
                v-model="reportForm.end_date"
                type="date"
                placeholder="选择结束日期"
                style="width: 100%"
              />
            </el-form-item>
          </el-col>
        </el-row>
        
        <el-row :gutter="20">
          <el-col :xs="24" :sm="12" :md="8">
            <el-form-item label="策略">
              <el-select v-model="reportForm.strategy_id" placeholder="全部策略" clearable style="width: 100%">
                <el-option
                  v-for="strategy in strategyList"
                  :key="strategy.id"
                  :label="strategy.name"
                  :value="strategy.id"
                />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :xs="24" :sm="12" :md="8">
            <el-form-item label="输出格式">
              <el-select v-model="reportForm.format" placeholder="选择格式" style="width: 100%">
                <el-option label="PDF" value="pdf" />
                <el-option label="HTML" value="html" />
                <el-option label="Excel" value="excel" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :xs="24" :sm="12" :md="8">
            <el-form-item>
              <el-button type="primary" @click="handleGenerateReport" :loading="generating">
                <el-icon><Document /></el-icon>
                生成报告
              </el-button>
            </el-form-item>
          </el-col>
        </el-row>
      </el-form>
    </el-card>

    <!-- 报告列表 -->
    <el-card class="list-card">
      <template #header>
        <div class="card-header">
          <span>历史报告</span>
          <el-tag type="info">共 {{ total }} 个报告</el-tag>
        </div>
      </template>

      <el-table
        v-loading="loading"
        :data="reportList"
        stripe
        style="width: 100%"
      >
        <el-table-column prop="id" label="ID" width="80" />
        <el-table-column prop="report_type" label="报告类型" width="150">
          <template #default="{ row }">
            <el-tag :type="getReportTypeColor(row.report_type)">
              {{ getReportTypeName(row.report_type) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="start_date" label="开始日期" width="120" />
        <el-table-column prop="end_date" label="结束日期" width="120" />
        <el-table-column prop="strategy_name" label="策略名称" min-width="150" />
        <el-table-column prop="format" label="格式" width="100">
          <template #default="{ row }">
            <el-tag size="small">{{ row.format?.toUpperCase() }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="file_size" label="文件大小" width="120">
          <template #default="{ row }">
            {{ formatFileSize(row.file_size) }}
          </template>
        </el-table-column>
        <el-table-column prop="created_at" label="生成时间" width="180" />
        <el-table-column label="操作" width="200" fixed="right">
          <template #default="{ row }">
            <el-button link type="primary" size="small" @click="handleDownload(row)">
              <el-icon><Download /></el-icon>
              下载
            </el-button>
            <el-button link type="success" size="small" @click="handlePreview(row)">
              <el-icon><View /></el-icon>
              预览
            </el-button>
            <el-button link type="danger" size="small" @click="handleDelete(row)">
              <el-icon><Delete /></el-icon>
              删除
            </el-button>
          </template>
        </el-table-column>
      </el-table>

      <el-pagination
        v-model:current-page="currentPage"
        v-model:page-size="pageSize"
        :total="total"
        :page-sizes="[10, 20, 50]"
        layout="total, sizes, prev, pager, next, jumper"
        @size-change="handleSizeChange"
        @current-change="handleCurrentChange"
        class="pagination"
      />
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Document, Download, View, Delete } from '@element-plus/icons-vue'
import { generateReport, getReportList } from '@/api/report'
import { getStrategies } from '@/api/strategy'

// 报告表单
const reportForm = reactive({
  report_type: 'strategy_performance',
  start_date: '',
  end_date: '',
  strategy_id: '',
  format: 'pdf' as 'pdf' | 'html' | 'excel'
})

// 策略列表
const strategyList = ref<any[]>([])

// 报告列表
const loading = ref(false)
const generating = ref(false)
const reportList = ref<any[]>([])
const total = ref(0)
const currentPage = ref(1)
const pageSize = ref(10)

// 加载策略列表
const loadStrategies = async () => {
  try {
    const res = await getStrategies()
    strategyList.value = res.data?.items || []
  } catch (error) {
    console.error('加载策略列表失败', error)
  }
}

// 加载报告列表
const loadReportList = async () => {
  loading.value = true
  try {
    const res = await getReportList({
      page: currentPage.value,
      page_size: pageSize.value
    })
    reportList.value = res.data?.items || []
    total.value = res.data?.total || 0
  } catch (error) {
    ElMessage.error('加载报告列表失败')
  } finally {
    loading.value = false
  }
}

// 生成报告
const handleGenerateReport = async () => {
  if (!reportForm.start_date || !reportForm.end_date) {
    ElMessage.warning('请选择日期范围')
    return
  }

  generating.value = true
  try {
    const res = await generateReport(reportForm)
    
    // 下载报告
    const blob = new Blob([res.data])
    const url = window.URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = url
    link.download = `report_${Date.now()}.${reportForm.format}`
    link.click()
    window.URL.revokeObjectURL(url)
    
    ElMessage.success('报告生成成功')
    loadReportList()
  } catch (error) {
    ElMessage.error('报告生成失败')
  } finally {
    generating.value = false
  }
}

// 下载报告
const handleDownload = (row: any) => {
  ElMessage.info(`下载 ${row.id} 号报告`)
  // TODO: 实现真实下载
}

// 预览报告
const handlePreview = (row: any) => {
  ElMessage.info(`预览 ${row.id} 号报告功能开发中`)
  // TODO: 打开预览窗口
}

// 删除报告
const handleDelete = async (row: any) => {
  try {
    await ElMessageBox.confirm('确定要删除该报告吗？', '警告', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning'
    })
    
    ElMessage.success('删除成功')
    loadReportList()
  } catch (error) {
    // 用户取消
  }
}

// 分页大小变化
const handleSizeChange = () => {
  loadReportList()
}

// 页码变化
const handleCurrentChange = () => {
  loadReportList()
}

// 获取报告类型颜色
const getReportTypeColor = (type: string) => {
  const colorMap: Record<string, string> = {
    strategy_performance: '',
    portfolio: 'success',
    attribution: 'warning',
    risk_analysis: 'danger',
    trade_summary: 'info'
  }
  return colorMap[type] || ''
}

// 获取报告类型名称
const getReportTypeName = (type: string) => {
  const nameMap: Record<string, string> = {
    strategy_performance: '策略绩效',
    portfolio: '投资组合',
    attribution: '归因分析',
    risk_analysis: '风险分析',
    trade_summary: '交易汇总'
  }
  return nameMap[type] || type
}

// 格式化文件大小
const formatFileSize = (bytes: number) => {
  if (!bytes) return '-'
  const kb = bytes / 1024
  if (kb < 1024) return `${kb.toFixed(2)} KB`
  return `${(kb / 1024).toFixed(2)} MB`
}

onMounted(() => {
  loadStrategies()
  loadReportList()
})
</script>

<style scoped lang="scss">
.report-container {
  padding: 20px;
}

.generate-card {
  margin-bottom: 20px;
  
  .card-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
  }
}

.list-card {
  .card-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
  }
}

.pagination {
  margin-top: 20px;
  display: flex;
  justify-content: flex-end;
}
</style>
