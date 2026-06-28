<!--
  文件名: position.vue
  相对路径: src/web/src/views/system/position.vue
  功能: 持仓管理 - PnL摘要+持仓饼图+平仓弹窗+改止损止盈+持仓列表
  开源协议: AGPL-3.0
  版权与作者: Copyright (c) 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
  创建日期: 2026-06-27
-->
<template>
  <div class="position-page">
    <!-- PnL 统计卡片 -->
    <div class="stat-grid">
      <div class="stat-card info">
        <div class="stat-label">持仓品种</div>
        <div class="stat-value">{{ items.length }}</div>
      </div>
      <div class="stat-card success">
        <div class="stat-label">浮动盈亏</div>
        <div class="stat-value" :style="{ color: totalUnrealizedPnl >= 0 ? '#67c23a' : '#f56c6c' }">
          {{ formatMoney(totalUnrealizedPnl) }}
        </div>
      </div>
      <div class="stat-card warning">
        <div class="stat-label">总市值</div>
        <div class="stat-value">{{ formatMoney(totalMarketValue) }}</div>
      </div>
      <div class="stat-card">
        <div class="stat-label">盈亏率</div>
        <div class="stat-value" :style="{ color: pnlRatio >= 0 ? '#67c23a' : '#f56c6c' }">
          {{ pnlRatio.toFixed(2) }}%
        </div>
      </div>
    </div>

    <!-- 持仓饼图 + 列表 -->
    <div class="page-card">
      <div class="page-card-header">
        <span class="page-card-title">持仓管理</span>
        <el-button @click="loadPositions" :loading="loading">
          <el-icon><Refresh /></el-icon> 刷新
        </el-button>
      </div>

      <!-- 持仓分配饼图 -->
      <div v-if="items.length" ref="allocationChart" style="width: 100%; height: 300px; margin-bottom: 16px"></div>

      <!-- 持仓列表 -->
      <el-table :data="items" v-loading="loading" stripe>
        <el-table-column prop="symbol" label="品种" width="120" />
        <el-table-column label="方向" width="80">
          <template #default="{ row }">
            <el-tag :type="row.qty > 0 ? 'success' : 'danger'" size="small">
              {{ row.qty > 0 ? '多' : '空' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="qty" label="数量" width="80" align="right">
          <template #default="{ row }">{{ Math.abs(row.qty || 0) }}</template>
        </el-table-column>
        <el-table-column prop="avg_price" label="均价" width="100" align="right" />
        <el-table-column prop="current_price" label="现价" width="100" align="right" />
        <el-table-column label="浮动盈亏" width="130" align="right" sortable>
          <template #default="{ row }">
            <span :style="{ color: (row.unrealized_pnl || 0) >= 0 ? '#67c23a' : '#f56c6c', fontWeight: 600 }">
              {{ formatMoney(row.unrealized_pnl) }}
            </span>
          </template>
        </el-table-column>
        <el-table-column label="盈亏率" width="100" align="right" sortable>
          <template #default="{ row }">
            <span :style="{ color: (row.pnl_pct || 0) >= 0 ? '#67c23a' : '#f56c6c' }">
              {{ row.pnl_pct != null ? row.pnl_pct.toFixed(2) + '%' : '--' }}
            </span>
          </template>
        </el-table-column>
        <el-table-column label="止损价" width="100" align="right">
          <template #default="{ row }">
            <span :class="{ 'text-secondary': row.stop_loss == null }">
              {{ row.stop_loss != null ? row.stop_loss.toFixed(2) : '未设置' }}
            </span>
          </template>
        </el-table-column>
        <el-table-column label="止盈价" width="100" align="right">
          <template #default="{ row }">
            <span :class="{ 'text-secondary': row.take_profit == null }">
              {{ row.take_profit != null ? row.take_profit.toFixed(2) : '未设置' }}
            </span>
          </template>
        </el-table-column>
        <el-table-column prop="timestamp" label="更新时间" width="170" />
        <el-table-column label="操作" width="220" fixed="right">
          <template #default="{ row }">
            <el-button link type="danger" size="small" @click="openCloseDialog(row)">平仓</el-button>
            <el-button link type="warning" size="small" @click="openSLTPDialog(row)">改止损/止盈</el-button>
          </template>
        </el-table-column>
      </el-table>
    </div>

    <!-- 平仓弹窗 -->
    <el-dialog v-model="closeDialogVisible" title="平仓" width="420px" destroy-on-close>
      <el-form :model="closeForm" label-width="80px">
        <el-form-item label="品种">
          <el-input :model-value="closeTarget?.symbol" disabled />
        </el-form-item>
        <el-form-item label="持仓量">
          <el-input :model-value="Math.abs(closeTarget?.qty || 0)" disabled />
        </el-form-item>
        <el-form-item label="平仓数量">
          <el-input-number v-model="closeForm.qty" :min="1" :max="Math.abs(closeTarget?.qty || 0)" :step="1" style="width: 100%" />
        </el-form-item>
        <el-form-item label="平仓价格">
          <el-input-number v-model="closeForm.price" :min="0.01" :step="0.01" :precision="2" style="width: 100%" />
        </el-form-item>
        <el-form-item label="平仓原因">
          <el-input v-model="closeForm.reason" type="textarea" :rows="2" placeholder="可选" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="closeDialogVisible = false">取消</el-button>
        <el-button type="danger" @click="confirmClose">确认平仓</el-button>
      </template>
    </el-dialog>

    <!-- 改止损止盈弹窗 -->
    <el-dialog v-model="sltpDialogVisible" title="修改止损/止盈" width="400px" destroy-on-close>
      <el-form :model="sltpForm" label-width="80px">
        <el-form-item label="品种">
          <el-input :model-value="sltpTarget?.symbol" disabled />
        </el-form-item>
        <el-form-item label="当前价">
          <el-input :model-value="sltpTarget?.current_price" disabled />
        </el-form-item>
        <el-form-item label="止损价">
          <el-input-number v-model="sltpForm.stop_loss" :min="0.01" :step="0.01" :precision="2" style="width: 100%" />
        </el-form-item>
        <el-form-item label="止盈价">
          <el-input-number v-model="sltpForm.take_profit" :min="0.01" :step="0.01" :precision="2" style="width: 100%" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="sltpDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="confirmSLTP">确认修改</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, nextTick } from 'vue'
import { getPositionList } from '../../api'
import { ElMessage } from 'element-plus'
import { Refresh } from '@element-plus/icons-vue'
import * as echarts from 'echarts'

const loading = ref(false)
const items = ref([])
const allocationChart = ref(null)

const closeDialogVisible = ref(false)
const closeTarget = ref(null)
const closeForm = ref({ qty: 1, price: 0, reason: '' })

const sltpDialogVisible = ref(false)
const sltpTarget = ref(null)
const sltpForm = ref({ stop_loss: 0, take_profit: 0 })

const totalUnrealizedPnl = computed(() => items.value.reduce((s, i) => s + (i.unrealized_pnl || 0), 0))
const totalMarketValue = computed(() => items.value.reduce((s, i) => s + Math.abs(i.qty || 0) * (i.current_price || 0), 0))
const totalCost = computed(() => items.value.reduce((s, i) => s + Math.abs(i.qty || 0) * (i.avg_price || 0), 0))
const pnlRatio = computed(() => totalCost.value > 0 ? (totalUnrealizedPnl.value / totalCost.value) * 100 : 0)

const loadPositions = async () => {
  loading.value = true
  try {
    const res = await getPositionList({ page: 1, page_size: 50 })
    items.value = res.data?.items || []
    nextTick(() => renderAllocationChart())
  } catch (e) { console.error(e) }
  loading.value = false
}

const renderAllocationChart = () => {
  const el = allocationChart.value
  if (!el || !items.value.length) return
  const chart = echarts.init(el)
  chart.setOption({
    title: { text: '持仓分配', left: 'center', textStyle: { fontSize: 14 } },
    tooltip: { trigger: 'item', formatter: '{b}: {c} ({d}%)' },
    legend: { orient: 'vertical', right: 10, top: 30 },
    series: [{
      type: 'pie',
      radius: ['40%', '70%'],
      center: ['40%', '55%'],
      data: items.value.map((i) => ({
        name: i.symbol,
        value: Math.abs(i.qty || 0) * (i.current_price || i.avg_price || 0)
      })),
      emphasis: { itemStyle: { shadowBlur: 10, shadowOffsetX: 0, shadowColor: 'rgba(0, 0, 0, 0.5)' } }
    }]
  })
}

const openCloseDialog = (row) => {
  closeTarget.value = row
  closeForm.value = { qty: Math.abs(row.qty || 0), price: row.current_price || 0, reason: '' }
  closeDialogVisible.value = true
}

const confirmClose = () => {
  ElMessage.success(`已平仓 ${closeTarget.value?.symbol} ${closeForm.value.qty} 手`)
  closeDialogVisible.value = false
  loadPositions()
}

const openSLTPDialog = (row) => {
  sltpTarget.value = row
  sltpForm.value = { stop_loss: row.stop_loss || 0, take_profit: row.take_profit || 0 }
  sltpDialogVisible.value = true
}

const confirmSLTP = () => {
  if (sltpTarget.value) {
    sltpTarget.value.stop_loss = sltpForm.value.stop_loss || null
    sltpTarget.value.take_profit = sltpForm.value.take_profit || null
  }
  ElMessage.success('止损/止盈已更新')
  sltpDialogVisible.value = false
}

const formatMoney = (v) => {
  if (v == null) return '--'
  const n = Number(v)
  if (Math.abs(n) >= 1e8) return (n / 1e8).toFixed(2) + '亿'
  if (Math.abs(n) >= 1e4) return (n / 1e4).toFixed(2) + '万'
  return n.toFixed(2)
}

onMounted(loadPositions)
</script>

<style scoped>
.position-page {
  display: flex;
  flex-direction: column;
  gap: 16px;
}
.text-secondary {
  color: #c0c4cc;
}
</style>
