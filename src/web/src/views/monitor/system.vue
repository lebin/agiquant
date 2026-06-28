<!--
  文件名: system.vue
  相对路径: src/web/src/views/monitor/system.vue
  功能: 系统监控页面 - CPU/内存/磁盘/消息队列，仅管理员可见
  开源协议: AGPL-3.0
  版权与作者: Copyright (c) 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
  创建日期: 2026-06-27
-->
<template>
  <div class="system-monitor-page">
    <!-- 系统资源概览 -->
    <div class="stat-grid">
      <div class="stat-card" :class="cpuClass">
        <div class="stat-label">CPU 使用率</div>
        <div class="stat-value">{{ sysInfo.cpu }}%</div>
        <div class="stat-sub">核心数: {{ sysInfo.cpu_cores }}</div>
      </div>
      <div class="stat-card" :class="memClass">
        <div class="stat-label">内存使用率</div>
        <div class="stat-value">{{ sysInfo.memory }}%</div>
        <div class="stat-sub">{{ sysInfo.memory_used }} / {{ sysInfo.memory_total }}</div>
      </div>
      <div class="stat-card" :class="diskClass">
        <div class="stat-label">磁盘使用率</div>
        <div class="stat-value">{{ sysInfo.disk }}%</div>
        <div class="stat-sub">{{ sysInfo.disk_used }} / {{ sysInfo.disk_total }}</div>
      </div>
      <div class="stat-card info">
        <div class="stat-label">运行时长</div>
        <div class="stat-value">{{ sysInfo.uptime }}</div>
        <div class="stat-sub">版本: v5.3.0</div>
      </div>
    </div>

    <!-- 图表区域 -->
    <el-row :gutter="16">
      <el-col :span="12">
        <div class="page-card">
          <div class="page-card-header">
            <span class="page-card-title">CPU 使用趋势</span>
          </div>
          <div ref="cpuChartDom" style="height: 300px"></div>
        </div>
      </el-col>
      <el-col :span="12">
        <div class="page-card">
          <div class="page-card-header">
            <span class="page-card-title">内存使用趋势</span>
          </div>
          <div ref="memChartDom" style="height: 300px"></div>
        </div>
      </el-col>
    </el-row>

    <!-- 消息队列 & 系统进程 -->
    <el-row :gutter="16" style="margin-top: 16px">
      <el-col :span="12">
        <div class="page-card">
          <div class="page-card-header">
            <span class="page-card-title">消息队列状态</span>
          </div>
          <el-descriptions :column="1" border>
            <el-descriptions-item label="待处理消息">
              <el-tag :type="sysInfo.queue_pending > 100 ? 'danger' : 'success'" size="small">
                {{ sysInfo.queue_pending }}
              </el-tag>
            </el-descriptions-item>
            <el-descriptions-item label="处理速率">
              {{ sysInfo.queue_rate }}/s
            </el-descriptions-item>
            <el-descriptions-item label="积压告警阈值">
              100 条
            </el-descriptions-item>
          </el-descriptions>
        </div>
      </el-col>
      <el-col :span="12">
        <div class="page-card">
          <div class="page-card-header">
            <span class="page-card-title">关键进程</span>
          </div>
          <el-table :data="processes" size="small" style="width: 100%">
            <el-table-column prop="name" label="进程名" min-width="120" />
            <el-table-column label="状态" width="80">
              <template #default="{ row }">
                <el-tag :type="row.status === 'running' ? 'success' : 'danger'" size="small" effect="dark">
                  {{ row.status === 'running' ? '运行' : '停止' }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="cpu" label="CPU%" width="70" />
            <el-table-column prop="memory" label="内存" width="90" />
          </el-table>
        </div>
      </el-col>
    </el-row>

    <!-- 刷新 -->
    <div style="text-align: center; margin-top: 16px">
      <el-button @click="loadData">
        <el-icon><Refresh /></el-icon> 刷新
      </el-button>
    </div>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted, onUnmounted } from 'vue'
import * as echarts from 'echarts'
import { Refresh } from '@element-plus/icons-vue'

const cpuChartDom = ref()
const memChartDom = ref()
let cpuChart = null
let memChart = null
let timer = null

const sysInfo = reactive({
  cpu: 0,
  cpu_cores: 4,
  memory: 0,
  memory_used: '0 GB',
  memory_total: '16 GB',
  disk: 0,
  disk_used: '0 GB',
  disk_total: '0 GB',
  uptime: '0天',
  queue_pending: 0,
  queue_rate: 0
})

const cpuHistory = ref([])
const memHistory = ref([])
const timeLabels = ref([])

const processes = ref([
  { name: 'FastAPI Server', status: 'running', cpu: 2.3, memory: '256MB' },
  { name: '策略引擎', status: 'running', cpu: 5.1, memory: '512MB' },
  { name: '行情网关', status: 'running', cpu: 1.8, memory: '128MB' },
  { name: '交易网关', status: 'running', cpu: 0.5, memory: '96MB' },
  { name: 'Kronos AI', status: 'running', cpu: 8.7, memory: '1.2GB' },
])

const cpuClass = computed(() => sysInfo.cpu > 80 ? 'danger' : sysInfo.cpu > 60 ? 'warning' : 'success')
const memClass = computed(() => sysInfo.memory > 80 ? 'danger' : sysInfo.memory > 60 ? 'warning' : 'success')
const diskClass = computed(() => sysInfo.disk > 80 ? 'danger' : sysInfo.disk > 60 ? 'warning' : 'success')

const generateData = () => {
  sysInfo.cpu = Math.floor(Math.random() * 30 + 15)
  sysInfo.cpu_cores = 4
  sysInfo.memory = Math.floor(Math.random() * 20 + 35)
  sysInfo.memory_used = (sysInfo.memory / 100 * 16).toFixed(1) + ' GB'
  sysInfo.memory_total = '16 GB'
  sysInfo.disk = Math.floor(Math.random() * 15 + 40)
  sysInfo.disk_used = (sysInfo.disk / 100 * 100).toFixed(0) + ' GB'
  sysInfo.disk_total = '100 GB'
  sysInfo.uptime = Math.floor(Math.random() * 30 + 5) + ' 天'
  sysInfo.queue_pending = Math.floor(Math.random() * 50 + 5)
  sysInfo.queue_rate = Math.floor(Math.random() * 20 + 10)

  const now = new Date()
  const time = now.toLocaleTimeString('zh-CN', { hour: '2-digit', minute: '2-digit', second: '2-digit' })
  timeLabels.value.push(time)
  cpuHistory.value.push(sysInfo.cpu)
  memHistory.value.push(sysInfo.memory)

  if (timeLabels.value.length > 30) {
    timeLabels.value.shift()
    cpuHistory.value.shift()
    memHistory.value.shift()
  }
}

const initCharts = () => {
  if (cpuChartDom.value) {
    cpuChart = echarts.init(cpuChartDom.value)
  }
  if (memChartDom.value) {
    memChart = echarts.init(memChartDom.value)
  }
}

const updateCharts = () => {
  if (cpuChart) {
    cpuChart.setOption({
      tooltip: { trigger: 'axis' },
      grid: { left: '3%', right: '4%', bottom: '3%', top: '8%', containLabel: true },
      xAxis: {
        type: 'category',
        data: timeLabels.value,
        axisLabel: { color: '#999', fontSize: 10 }
      },
      yAxis: {
        type: 'value', max: 100,
        axisLabel: { color: '#999', formatter: '{value}%' }
      },
      series: [{
        name: 'CPU',
        type: 'line',
        smooth: true,
        data: cpuHistory.value,
        symbol: 'none',
        lineStyle: { color: '#409EFF', width: 2 },
        areaStyle: {
          color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
            { offset: 0, color: 'rgba(64,158,255,0.3)' },
            { offset: 1, color: 'rgba(64,158,255,0.02)' }
          ])
        }
      }]
    })
  }

  if (memChart) {
    memChart.setOption({
      tooltip: { trigger: 'axis' },
      grid: { left: '3%', right: '4%', bottom: '3%', top: '8%', containLabel: true },
      xAxis: {
        type: 'category',
        data: timeLabels.value,
        axisLabel: { color: '#999', fontSize: 10 }
      },
      yAxis: {
        type: 'value', max: 100,
        axisLabel: { color: '#999', formatter: '{value}%' }
      },
      series: [{
        name: '内存',
        type: 'line',
        smooth: true,
        data: memHistory.value,
        symbol: 'none',
        lineStyle: { color: '#67c23a', width: 2 },
        areaStyle: {
          color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
            { offset: 0, color: 'rgba(103,194,58,0.3)' },
            { offset: 1, color: 'rgba(103,194,58,0.02)' }
          ])
        }
      }]
    })
  }
}

const loadData = () => {
  generateData()
  updateCharts()
}

onMounted(() => {
  initCharts()
  loadData()
  timer = setInterval(loadData, 5000)
  window.addEventListener('resize', () => {
    cpuChart?.resize()
    memChart?.resize()
  })
})

onUnmounted(() => {
  if (timer) clearInterval(timer)
  cpuChart?.dispose()
  memChart?.dispose()
})
</script>

<style scoped>
.system-monitor-page {
  animation: fadeIn 0.3s ease;
}
@keyframes fadeIn { from { opacity: 0; transform: translateY(10px); } to { opacity: 1; transform: translateY(0); } }

.stat-sub {
  font-size: 12px;
  color: var(--text-secondary);
  margin-top: 4px;
}
</style>
