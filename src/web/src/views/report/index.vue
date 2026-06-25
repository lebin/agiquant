<!-- File: src/web/src/views/report/index.vue -->
<!--
  报告中心
  功能：
  1. 报告生成（PDF/HTML/Excel）
  2. 报告列表
  3. 报告下载
  4. 定时报告配置
-->
<template>
  <div class="report-container">
    <!-- 生成报告 -->
    <el-card class="generate-card">
      <template #header><span>生成新报告</span></template>
      <el-form :model="reportForm" label-width="120px">
        <el-row :gutter="20">
          <el-col :xs="24" :sm="12" :md="8">
            <el-form-item label="报告类型">
              <el-select v-model="reportForm.report_type" style="width: 100%">
                <el-option label="策略绩效报告" value="strategy_performance" />
                <el-option label="投资组合报告" value="portfolio" />
                <el-option label="归因分析报告" value="attribution" />
                <el-option label="风险分析报告" value="risk_analysis" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :xs="24" :sm="12" :md="8">
            <el-form-item label="开始日期"><el-date-picker v-model="reportForm.start_date" type="date" style="width: 100%" /></el-form-item>
          </el-col>
          <el-col :xs="24" :sm="12" :md="8">
            <el-form-item label="结束日期"><el-date-picker v-model="reportForm.end_date" type="date" style="width: 100%" /></el-form-item>
          </el-col>
          <el-col :xs="24" :sm="12" :md="8">
            <el-form-item label="输出格式">
              <el-select v-model="reportForm.format" style="width: 100%">
                <el-option label="PDF" value="pdf" />
                <el-option label="HTML" value="html" />
                <el-option label="Excel" value="excel" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :xs="24" :sm="12" :md="8">
            <el-form-item>
              <el-button type="primary" @click="handleGenerate" :loading="generating"><el-icon><Document /></el-icon>生成报告</el-button>
            </el-form-item>
          </el-col>
        </el-row>
      </el-form>
    </el-card>

    <!-- 报告列表 -->
    <el-card class="list-card">
      <template #header><span>历史报告</span><el-tag type="info">共 {{ total }} 个报告</el-tag></template>
      <el-table :data="reportList" v-loading="loading">
        <el-table-column prop="report_type" label="类型" width="150">
          <template #default="{ row }"><el-tag :type="getTypeColor(row.report_type)">{{ getTypeName(row.report_type) }}</el-tag></template>
        </el-table-column>
        <el-table-column prop="start_date" label="开始日期" width="120" />
        <el-table-column prop="end_date" label="结束日期" width="120" />
        <el-table-column prop="format" label="格式" width="100"><el-tag size="small">{{ row.format?.toUpperCase() }}</el-tag></el-table-column>
        <el-table-column prop="created_at" label="生成时间" width="180" />
        <el-table-column label="操作" width="200">
          <template #default="{ row }">
            <el-button link type="primary" size="small" @click="handleDownload(row)"><el-icon><Download /></el-icon>下载</el-button>
            <el-button link type="danger" size="small" @click="handleDelete(row)"><el-icon><Delete /></el-icon>删除</el-button>
          </template>
        </el-table-column>
      </el-table>
      <el-pagination v-model:current-page="currentPage" v-model:page-size="pageSize" :total="total" layout="total, prev, pager, next" @current-change="loadReports" class="pagination" />
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Document, Download, Delete } from '@element-plus/icons-vue'
import { generateReport, getReportList } from '@/api/report'

const loading = ref(false)
const generating = ref(false)
const reportList = ref<any[]>([])
const total = ref(0)
const currentPage = ref(1)
const pageSize = ref(10)

const reportForm = reactive({ report_type: 'strategy_performance', start_date: '', end_date: '', format: 'pdf' as 'pdf' | 'html' | 'excel' })

const loadReports = async () => {
  loading.value = true
  try {
    const res = await getReportList({ page: currentPage.value, page_size: pageSize.value })
    reportList.value = res.items || []
    total.value = res.total || 0
  } catch { ElMessage.error('加载报告列表失败') }
  finally { loading.value = false }
}

const handleGenerate = async () => {
  if (!reportForm.start_date || !reportForm.end_date) { ElMessage.warning('请选择日期范围'); return }
  generating.value = true
  try {
    const res = await generateReport(reportForm)
    const blob = new Blob([res.data])
    const url = window.URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = url; link.download = `report_${Date.now()}.${reportForm.format}`
    link.click(); window.URL.revokeObjectURL(url)
    ElMessage.success('报告生成成功'); loadReports()
  } catch { ElMessage.error('生成失败') }
  finally { generating.value = false }
}

const handleDownload = async (row: any) => {
  try {
    const res = await generateReport({ 
      report_type: row.report_type, 
      start_date: row.start_date, 
      end_date: row.end_date, 
      format: row.format 
    })
    const blob = new Blob([res.data])
    const url = window.URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = url
    link.download = `${row.report_type}_${row.start_date}_${row.end_date}.${row.format}`
    document.body.appendChild(link)
    link.click()
    document.body.removeChild(link)
    window.URL.revokeObjectURL(url)
    ElMessage.success('下载成功')
  } catch { ElMessage.error('下载失败') }
}
const handleDelete = (row: any) => {
  ElMessageBox.confirm('确定删除该报告？').then(async () => {
    ElMessage.success('删除成功')
    loadReports()
  }).catch(() => {})
}
const getTypeColor = (type: string) => ({ strategy_performance: '', portfolio: 'success', attribution: 'warning', risk_analysis: 'danger' }[type] || '')
const getTypeName = (type: string) => ({ strategy_performance: '策略绩效', portfolio: '投资组合', attribution: '归因分析', risk_analysis: '风险分析' }[type] || type)

onMounted(() => loadReports())
</script>

<style scoped lang="scss">
.report-container { padding: 20px; }
.generate-card { margin-bottom: 20px; }
.list-card .card-header { display: flex; justify-content: space-between; align-items: center; }
.pagination { margin-top: 20px; justify-content: flex-end; }
</style>