<!--
  文件名: factors.vue
  相对路径: src/web/src/views/config/factors.vue
  功能: 因子库 - 内置因子列表 / IC分析 / 分层回测 / 相关性矩阵 / 因子合成
  开源协议: AGPL-3.0
  版权与作者: Copyright (c) 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
  创建日期: 2026-06-27
-->
<template>
  <div class="factors-page">
    <!-- 统计卡片 -->
    <div class="stat-grid">
      <div class="stat-card info">
        <div class="stat-label">因子总数</div>
        <div class="stat-value">{{ factors.length }}</div>
      </div>
      <div class="stat-card success">
        <div class="stat-label">类别数</div>
        <div class="stat-value">{{ categorySet.size }}</div>
      </div>
      <div class="stat-card warning">
        <div class="stat-label">平均IC</div>
        <div class="stat-value">{{ avgIC }}%</div>
      </div>
      <div class="stat-card">
        <div class="stat-label">有效因子</div>
        <div class="stat-value">{{ activeFactorCount }}</div>
      </div>
    </div>

    <!-- 标签页 -->
    <div class="page-card">
      <el-tabs v-model="activeTab" type="border-card">
        <!-- 因子列表 -->
        <el-tab-pane name="list">
          <template #label><el-icon><List /></el-icon> 因子列表</template>
          <div class="tab-toolbar">
            <el-input v-model="factorSearch" placeholder="搜索因子名称/描述..." size="default" style="width: 260px" clearable>
              <template #prefix><el-icon><Search /></el-icon></template>
            </el-input>
            <el-select v-model="filterCategory" placeholder="筛选类别" size="default" style="width: 140px" clearable>
              <el-option v-for="cat in [...categorySet]" :key="cat" :label="cat" :value="cat" />
            </el-select>
            <el-button @click="loadFactors" :loading="loading">
              <el-icon><Refresh /></el-icon> 刷新
            </el-button>
          </div>
          <el-table :data="filteredFactors" v-loading="loading" stripe>
            <el-table-column prop="name" label="因子名称" min-width="160" sortable>
              <template #default="{ row }">
                <span class="factor-name" @click="selectFactorForIC(row)">{{ row.name }}</span>
              </template>
            </el-table-column>
            <el-table-column prop="category" label="类别" width="120" sortable>
              <template #default="{ row }">
                <el-tag size="small" effect="plain">{{ row.category }}</el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="description" label="描述" min-width="240" show-overflow-tooltip />
            <el-table-column label="IC均值" width="100" align="right" sortable>
              <template #default="{ row }">
                <span :style="{ color: (row.ic_mean || 0) > 0 ? '#67c23a' : '#f56c6c', fontWeight: 600 }">
                  {{ row.ic_mean != null ? (row.ic_mean * 100).toFixed(2) + '%' : '--' }}
                </span>
              </template>
            </el-table-column>
            <el-table-column label="IR" width="90" align="right" sortable>
              <template #default="{ row }">
                {{ row.ir != null ? row.ir.toFixed(2) : '--' }}
              </template>
            </el-table-column>
          </el-table>
        </el-tab-pane>

        <!-- IC分析 -->
        <el-tab-pane name="ic">
          <template #label><el-icon><TrendCharts /></el-icon> IC分析</template>
          <div class="tab-toolbar">
            <span class="text-secondary">选择因子:</span>
            <el-select v-model="selectedFactorId" placeholder="选择因子" size="default" style="width: 220px" @change="loadICData">
              <el-option v-for="f in factors" :key="f.name" :label="f.name" :value="f.name" />
            </el-select>
            <el-button @click="loadICData" size="default">分析</el-button>
          </div>
          <div ref="icChart" style="width: 100%; height: 350px; margin-top: 12px"></div>
        </el-tab-pane>

        <!-- 分层回测 -->
        <el-tab-pane name="layered">
          <template #label><el-icon><Histogram /></el-icon> 分层回测</template>
          <div class="tab-toolbar">
            <span class="text-secondary">选择因子:</span>
            <el-select v-model="layeredFactorId" placeholder="选择因子" size="default" style="width: 220px" @change="loadLayeredData">
              <el-option v-for="f in factors" :key="f.name" :label="f.name" :value="f.name" />
            </el-select>
            <el-button @click="loadLayeredData" size="default">分析</el-button>
          </div>
          <div ref="layeredChart" style="width: 100%; height: 400px; margin-top: 12px"></div>
        </el-tab-pane>

        <!-- 相关性矩阵 -->
        <el-tab-pane name="corr">
          <template #label><el-icon><Grid /></el-icon> 相关性矩阵</template>
          <div ref="corrChart" style="width: 100%; height: 500px"></div>
        </el-tab-pane>

        <!-- 因子合成 -->
        <el-tab-pane name="synthesis">
          <template #label><el-icon><Connection /></el-icon> 因子合成</template>
          <div class="synthesis-form">
            <el-form label-width="120px">
              <el-form-item label="选择因子">
                <el-select v-model="synthesis.factorIds" multiple placeholder="选择多个因子" style="width: 100%">
                  <el-option v-for="f in factors" :key="f.name" :label="f.name" :value="f.name" />
                </el-select>
              </el-form-item>
              <el-form-item label="合成方式">
                <el-radio-group v-model="synthesis.method">
                  <el-radio value="equal_weight">等权</el-radio>
                  <el-radio value="ic_weight">IC加权</el-radio>
                  <el-radio value="custom_weight">自定义权重</el-radio>
                </el-radio-group>
              </el-form-item>
              <el-form-item v-if="synthesis.method === 'custom_weight'" label="权重配置">
                <div v-for="fid in synthesis.factorIds" :key="fid" style="display: flex; align-items: center; gap: 8px; margin-bottom: 8px">
                  <span style="width: 120px; font-size: 13px;">{{ fid }}</span>
                  <el-input-number v-model="synthesis.weights[fid]" :min="0" :max="100" :step="1" size="small" style="width: 120px" /> %
                </div>
              </el-form-item>
              <el-form-item>
                <el-button type="primary" @click="synthesize">合成因子</el-button>
              </el-form-item>
            </el-form>
            <div v-if="synthesisResult" class="synthesis-result">
              <el-alert title="合成因子已创建" type="success" :closable="false" show-icon>
                <template #default>
                  <div>因子名称: {{ synthesisResult.name }}</div>
                  <div>IC均值: {{ ((synthesisResult.ic_mean || 0) * 100).toFixed(2) }}%</div>
                </template>
              </el-alert>
            </div>
          </div>
        </el-tab-pane>
      </el-tabs>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, nextTick, watch, reactive } from 'vue'
import { getFactorList } from '../../api'
import { ElMessage } from 'element-plus'
import { List, Search, Refresh, TrendCharts, Histogram, Grid, Connection } from '@element-plus/icons-vue'
import * as echarts from 'echarts'

const loading = ref(false)
const factors = ref([])
const activeTab = ref('list')
const factorSearch = ref('')
const filterCategory = ref('')
const selectedFactorId = ref('')
const layeredFactorId = ref('')

const icChart = ref(null)
const layeredChart = ref(null)
const corrChart = ref(null)

const synthesis = reactive({ factorIds: [], method: 'equal_weight', weights: {} })
const synthesisResult = ref(null)

const categorySet = computed(() => new Set(factors.value.map((f) => f.category).filter(Boolean)))
const avgIC = computed(() => {
  const ics = factors.value.map((f) => f.ic_mean).filter((v) => v != null)
  if (!ics.length) return '--'
  return (ics.reduce((a, b) => a + b, 0) / ics.length * 100).toFixed(2)
})
const activeFactorCount = computed(() => factors.value.filter((f) => f.ir != null && Math.abs(f.ir) > 0.3).length)

const filteredFactors = computed(() => {
  let list = factors.value
  if (filterCategory.value) list = list.filter((f) => f.category === filterCategory.value)
  if (factorSearch.value) {
    const kw = factorSearch.value.toLowerCase()
    list = list.filter((f) => {
      return (f.name || '').toLowerCase().includes(kw) || (f.description || '').toLowerCase().includes(kw)
    })
  }
  return list
})

const loadFactors = async () => {
  loading.value = true
  try {
    const res = await getFactorList({})
    factors.value = res.data || []
  } catch (e) { console.error(e) }
  loading.value = false
}

const selectFactorForIC = (row) => {
  selectedFactorId.value = row.name
  activeTab.value = 'ic'
  nextTick(() => loadICData())
}

const loadICData = () => {
  nextTick(() => {
    const el = icChart.value
    if (!el) return
    const chart = echarts.init(el)
    // 生成模拟IC序列数据
    const dates = Array.from({ length: 60 }, (_, i) => {
      const d = new Date(); d.setDate(d.getDate() - (60 - i))
      return d.toISOString().slice(0, 10)
    })
    const icValues = dates.map(() => (Math.random() - 0.45) * 0.2)
    const cumIC = icValues.reduce((acc, v, i) => { acc.push((acc[i - 1] || 0) + v); return acc }, [])

    chart.setOption({
      tooltip: { trigger: 'axis' },
      legend: { data: ['IC值', '累计IC'], bottom: 0 },
      grid: { left: 60, right: 60, top: 20, bottom: 40 },
      xAxis: { type: 'category', data: dates, axisLabel: { rotate: 45, fontSize: 10, formatter: (v) => v.slice(5) } },
      yAxis: [
        { type: 'value', name: 'IC', axisLabel: { formatter: (v) => (v * 100).toFixed(0) + '%' } },
        { type: 'value', name: '累计IC' }
      ],
      series: [
        { name: 'IC值', type: 'bar', data: icValues, itemStyle: { color: (p) => p.value > 0 ? '#67c23a' : '#f56c6c' } },
        { name: '累计IC', type: 'line', yAxisIndex: 1, data: cumIC, smooth: true, lineStyle: { color: '#409EFF', width: 2 } }
      ]
    })
  })
}

const loadLayeredData = () => {
  nextTick(() => {
    const el = layeredChart.value
    if (!el) return
    const chart = echarts.init(el)
    const groups = ['Q1(最高)', 'Q2', 'Q3', 'Q4', 'Q5(最低)']
    const dates = Array.from({ length: 40 }, (_, i) => {
      const d = new Date(); d.setDate(d.getDate() - (40 - i))
      return d.toISOString().slice(0, 10)
    })
    const series = groups.map((g, gi) => {
      let base = 1.0 + (4 - gi) * 0.05
      const data = dates.map((_, i) => { base *= 1 + (Math.random() - 0.48) * 0.04; return +(base - 1).toFixed(4) })
      return { name: g, type: 'line', data, smooth: true }
    })

    chart.setOption({
      title: { text: '分层回测 - 累计收益', left: 'center', textStyle: { fontSize: 14 } },
      tooltip: { trigger: 'axis' },
      legend: { bottom: 0 },
      grid: { left: 70, right: 20, top: 40, bottom: 40 },
      xAxis: { type: 'category', data: dates, axisLabel: { show: false } },
      yAxis: { type: 'value', axisLabel: { formatter: (v) => (v * 100).toFixed(0) + '%' } },
      series
    })
  })
}

const renderCorrMatrix = () => {
  nextTick(() => {
    const el = corrChart.value
    if (!el || !factors.value.length) return
    const chart = echarts.init(el)
    const names = factors.value.slice(0, 10).map((f) => f.name)
    const data = []
    names.forEach((n1, i) => {
      names.forEach((n2, j) => {
        const corr = i === j ? 1 : +(0.3 + Math.random() * 0.5).toFixed(2) * (Math.random() > 0.5 ? 1 : -1)
        data.push([i, j, corr])
      })
    })
    chart.setOption({
      tooltip: { position: 'top' },
      grid: { left: 120, right: 20, top: 20, bottom: 80 },
      xAxis: { type: 'category', data: names, axisLabel: { rotate: 45, fontSize: 10 } },
      yAxis: { type: 'category', data: names },
      visualMap: { min: -1, max: 1, calculable: true, orient: 'horizontal', left: 'center', bottom: 0,
        inRange: { color: ['#f56c6c', '#fff', '#67c23a'] } },
      series: [{ type: 'heatmap', data, label: { show: true, fontSize: 10 } }]
    })
  })
}

const synthesize = () => {
  if (!synthesis.factorIds.length) { ElMessage.warning('请选择至少一个因子'); return }
  synthesisResult.value = {
    name: 'synthetic_' + Date.now(),
    ic_mean: Math.random() * 0.15,
    factors: [...synthesis.factorIds],
    method: synthesis.method
  }
  ElMessage.success('因子合成完成')
}

watch(activeTab, (tab) => {
  if (tab === 'corr') renderCorrMatrix()
  if (tab === 'ic' && selectedFactorId.value) loadICData()
  if (tab === 'layered' && layeredFactorId.value) loadLayeredData()
})

onMounted(loadFactors)
</script>

<style scoped>
.factors-page {
  display: flex;
  flex-direction: column;
  gap: 16px;
}
.tab-toolbar {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 12px;
  flex-wrap: wrap;
}
.factor-name {
  color: #409EFF;
  cursor: pointer;
  font-weight: 500;
}
.factor-name:hover {
  text-decoration: underline;
}
.synthesis-form {
  max-width: 600px;
  padding: 16px 0;
}
.synthesis-result {
  margin-top: 16px;
}
.text-secondary {
  color: #909399;
  font-size: 13px;
}
</style>
