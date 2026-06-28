<!--
  文件名: detail.vue
  相对路径: src/web/src/views/trade/detail.vue
  功能: 成交明细页面 - 历史成交查询、按时间/计划/标的筛选、导出CSV
  开源协议: AGPL-3.0
  版权与作者: Copyright (c) 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
  创建日期: 2026-06-27
-->
<template>
  <div class="trade-detail-page">
    <!-- 统计卡片 -->
    <div class="stat-grid">
      <div class="stat-card info">
        <div class="stat-label">今日成交</div>
        <div class="stat-value">{{ todayCount }}</div>
      </div>
      <div class="stat-card success">
        <div class="stat-label">今日买入</div>
        <div class="stat-value">{{ todayBuy }}</div>
      </div>
      <div class="stat-card danger">
        <div class="stat-label">今日卖出</div>
        <div class="stat-value">{{ todaySell }}</div>
      </div>
      <div class="stat-card warning">
        <div class="stat-label">总成交金额</div>
        <div class="stat-value">{{ formatMoney(totalAmount) }}</div>
      </div>
    </div>

    <!-- 筛选 + 列表 -->
    <div class="page-card">
      <div class="page-card-header">
        <span class="page-card-title">成交明细</span>
        <div class="btn-group">
          <el-button size="small" type="success" @click="exportCSV">导出CSV</el-button>
          <el-button size="small" @click="loadExecutions">
            <el-icon><Refresh /></el-icon> 刷新
          </el-button>
        </div>
      </div>

      <!-- 筛选栏 -->
      <div class="filter-bar">
        <el-date-picker
          v-model="dateRange"
          type="daterange"
          range-separator="至"
          start-placeholder="开始日期"
          end-placeholder="结束日期"
          size="small"
          style="width: 260px"
          @change="loadExecutions"
        />
        <el-select v-model="planFilter" placeholder="交易计划" clearable size="small" style="width: 160px" @change="loadExecutions">
          <el-option v-for="p in planOptions" :key="p" :label="p" :value="p" />
        </el-select>
        <el-input v-model="symbolFilter" placeholder="标的代码" clearable size="small" style="width: 140px" @change="loadExecutions" />
        <el-select v-model="directionFilter" placeholder="方向" clearable size="small" style="width: 90px" @change="loadExecutions">
          <el-option label="买入" value="buy" />
          <el-option label="卖出" value="sell" />
        </el-select>
      </div>

      <el-table :data="filteredExecutions" v-loading="loading" stripe style="width: 100%; margin-top: 12px">
        <el-table-column prop="time" label="成交时间" width="170">
          <template #default="{ row }">
            {{ formatTime(row.time || row.executed_at) }}
          </template>
        </el-table-column>
        <el-table-column prop="symbol" label="标的" width="130">
          <template #default="{ row }">
            <span style="font-weight: 600">{{ row.symbol }}</span>
          </template>
        </el-table-column>
        <el-table-column label="方向" width="70">
          <template #default="{ row }">
            <el-tag :type="row.direction === 'buy' ? 'success' : 'danger'" size="small" effect="dark">
              {{ row.direction === 'buy' ? '买' : '卖' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="volume" label="成交量" width="100" align="right" />
        <el-table-column prop="price" label="成交价" width="100" align="right">
          <template #default="{ row }">
            {{ Number(row.price).toFixed(2) }}
          </template>
        </el-table-column>
        <el-table-column label="成交金额" width="120" align="right">
          <template #default="{ row }">
            {{ formatMoney(row.volume * row.price) }}
          </template>
        </el-table-column>
        <el-table-column prop="fee" label="手续费" width="90" align="right">
          <template #default="{ row }">
            {{ (row.fee || 0).toFixed(2) }}
          </template>
        </el-table-column>
        <el-table-column prop="plan_name" label="关联计划" min-width="140" show-overflow-tooltip />
        <el-table-column prop="order_id" label="订单ID" width="120" show-overflow-tooltip />
      </el-table>

      <!-- 分页 -->
      <div style="margin-top: 16px; text-align: right">
        <el-pagination
          v-model:current-page="currentPage"
          v-model:page-size="pageSize"
          :total="total"
          :page-sizes="[20, 50, 100]"
          layout="total, sizes, prev, pager, next"
          @change="loadExecutions"
        />
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { Refresh } from '@element-plus/icons-vue'
import { getExecutionList } from '../../api'

const loading = ref(false)
const executions = ref([])
const currentPage = ref(1)
const pageSize = ref(20)
const total = ref(0)
const dateRange = ref([])
const planFilter = ref('')
const symbolFilter = ref('')
const directionFilter = ref('')

const planOptions = computed(() => {
  const plans = new Set(executions.value.map(e => e.plan_name).filter(Boolean))
  return [...plans]
})

const filteredExecutions = computed(() => {
  let list = executions.value
  if (symbolFilter.value) {
    list = list.filter(e => (e.symbol || '').toLowerCase().includes(symbolFilter.value.toLowerCase()))
  }
  if (directionFilter.value) {
    list = list.filter(e => (e.direction || e.side) === directionFilter.value)
  }
  if (planFilter.value) {
    list = list.filter(e => e.plan_name === planFilter.value)
  }
  return list
})

const todayCount = computed(() => {
  const today = new Date().toLocaleDateString('zh-CN')
  return executions.value.filter(e => {
    const d = new Date(e.time || e.executed_at)
    return d.toLocaleDateString('zh-CN') === today
  }).length
})

const todayBuy = computed(() => {
  const today = new Date().toLocaleDateString('zh-CN')
  return executions.value.filter(e => {
    const d = new Date(e.time || e.executed_at)
    return d.toLocaleDateString('zh-CN') === today && (e.direction || e.side) === 'buy'
  }).length
})

const todaySell = computed(() => {
  const today = new Date().toLocaleDateString('zh-CN')
  return executions.value.filter(e => {
    const d = new Date(e.time || e.executed_at)
    return d.toLocaleDateString('zh-CN') === today && (e.direction || e.side) === 'sell'
  }).length
})

const totalAmount = computed(() => {
  return executions.value.reduce((sum, e) => sum + (e.volume || 0) * (e.price || 0), 0)
})

const loadExecutions = async () => {
  loading.value = true
  try {
    const params = {
      page: currentPage.value,
      page_size: pageSize.value,
      symbol: symbolFilter.value || undefined,
      direction: directionFilter.value || undefined,
      plan_name: planFilter.value || undefined
    }
    if (dateRange.value && dateRange.value.length === 2) {
      params.date_from = dateRange.value[0].toISOString().slice(0, 10)
      params.date_to = dateRange.value[1].toISOString().slice(0, 10)
    }
    const res = await getExecutionList(params)
    const data = res.data || {}
    executions.value = (data.items || []).map(e => ({
      ...e,
      direction: e.direction || e.side
    }))
    total.value = data.total || 0
  } catch (e) {
    console.error(e)
    executions.value = []
  } finally {
    loading.value = false
  }
}

const exportCSV = () => {
  const headers = ['成交时间', '标的', '方向', '成交量', '成交价', '成交金额', '手续费', '关联计划', '订单ID']
  const rows = filteredExecutions.value.map(e => [
    e.time, e.symbol, (e.direction || e.side) === 'buy' ? '买入' : '卖出',
    e.volume, (e.price || 0).toFixed(2), ((e.volume || 0) * (e.price || 0)).toFixed(2),
    (e.fee || 0).toFixed(2), e.plan_name, e.order_id
  ])
  const csv = [headers.join(','), ...rows.map(r => r.join(','))].join('\n')
  const blob = new Blob(['\uFEFF' + csv], { type: 'text/csv;charset=utf-8;' })
  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = url
  link.download = `成交明细_${new Date().toISOString().slice(0, 10)}.csv`
  link.click()
  URL.revokeObjectURL(url)
  ElMessage.success('导出成功')
}

const formatTime = (timeStr) => {
  if (!timeStr) return '--'
  try {
    const d = new Date(timeStr)
    return d.toLocaleString('zh-CN', {
      year: 'numeric', month: '2-digit', day: '2-digit',
      hour: '2-digit', minute: '2-digit', second: '2-digit'
    })
  } catch {
    return String(timeStr)
  }
}

const formatMoney = (val) => {
  if (val == null || isNaN(val)) return '--'
  return Number(val).toLocaleString('zh-CN', { minimumFractionDigits: 2, maximumFractionDigits: 2 })
}

onMounted(() => {
  loadExecutions()
})
</script>

<style scoped>
.trade-detail-page {
  animation: fadeIn 0.3s ease;
}
@keyframes fadeIn { from { opacity: 0; transform: translateY(10px); } to { opacity: 1; transform: translateY(0); } }

.filter-bar {
  display: flex;
  gap: 10px;
  flex-wrap: wrap;
  align-items: center;
}
</style>
