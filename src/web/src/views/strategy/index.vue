<!--
  文件名: index.vue
  相对路径: src/web/src/views/strategy/index.vue
  功能: 策略管理 - 策略模板列表（卡片网格布局）+ 分类筛选 + 搜索 + 启停控制
  开源协议: AGPL-3.0
  版权与作者: Copyright (c) 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
  创建日期: 2026-06-27
-->
<template>
  <div class="strategy-page">
    <!-- 统计卡片 -->
    <div class="stat-grid">
      <div class="stat-card success">
        <div class="stat-label">运行中</div>
        <div class="stat-value">{{ runningCount }}</div>
      </div>
      <div class="stat-card info">
        <div class="stat-label">策略总数</div>
        <div class="stat-value">{{ total }}</div>
      </div>
      <div class="stat-card warning">
        <div class="stat-label">已暂停</div>
        <div class="stat-value">{{ pausedCount }}</div>
      </div>
      <div class="stat-card">
        <div class="stat-label">已停止</div>
        <div class="stat-value">{{ stoppedCount }}</div>
      </div>
    </div>

    <!-- 策略模板库 -->
    <div class="page-card">
      <div class="page-card-header">
        <span class="page-card-title">策略模板库</span>
        <div class="btn-group">
          <el-input
            v-model="searchKeyword"
            placeholder="搜索名称/代码..."
            clearable
            size="small"
            style="width: 260px"
            @input="onSearchInput"
          >
            <template #prefix>
              <el-icon><Search /></el-icon>
            </template>
          </el-input>
          <el-button size="small" @click="loadData">
            <el-icon><Refresh /></el-icon> 刷新
          </el-button>
        </div>
      </div>

      <!-- 分类标签页 -->
      <el-tabs v-model="activeCategory" @tab-change="onCategoryChange">
        <el-tab-pane label="全部" name="" />
        <el-tab-pane v-for="cat in categoryTabs" :key="cat.value" :label="cat.label" :name="cat.value" />
      </el-tabs>

      <!-- 加载骨架屏 -->
      <div v-if="loading" class="card-grid">
        <div v-for="n in 6" :key="n" class="strategy-card-skeleton">
          <el-skeleton animated>
            <template #template>
              <div style="padding: 16px">
                <el-skeleton-item variant="h3" style="width: 60%; margin-bottom: 10px" />
                <el-skeleton-item variant="text" style="width: 40%; margin-bottom: 6px" />
                <el-skeleton-item variant="text" style="width: 80%; margin-bottom: 14px" />
                <el-skeleton-item variant="text" style="width: 50%; margin-bottom: 14px" />
                <div style="display: flex; gap: 8px">
                  <el-skeleton-item variant="button" style="width: 60px" />
                  <el-skeleton-item variant="button" style="width: 60px" />
                </div>
              </div>
            </template>
          </el-skeleton>
        </div>
      </div>

      <!-- 空状态 -->
      <div v-else-if="filteredItems.length === 0" class="empty-state">
        <div class="empty-state-icon">📭</div>
        <div class="empty-state-text">
          {{ searchKeyword || activeCategory ? '没有找到匹配的策略模板' : '暂无策略模板数据' }}
        </div>
        <el-button v-if="searchKeyword || activeCategory" type="primary" size="small" style="margin-top: 12px" @click="clearFilters">
          清除筛选
        </el-button>
      </div>

      <!-- 卡片网格 -->
      <div v-else class="card-grid">
        <div
          v-for="item in filteredItems"
          :key="item.id"
          class="strategy-card"
          :class="{ 'is-running': item.status === 'running' }"
        >
          <!-- 卡片头部 -->
          <div class="card-header">
            <div class="card-title-row">
              <h3 class="card-title" :title="item.name">{{ item.name }}</h3>
              <span class="status-dot" :class="`status-${item.status}`" :title="statusLabel(item.status)" />
            </div>
            <code class="card-code">{{ item.strategy_code || item.id }}</code>
          </div>

          <!-- 卡片主体 -->
          <div class="card-body">
            <div class="card-tags">
              <el-tag :type="categoryTagType(item.category)" size="small" effect="plain">
                {{ categoryLabel(item.category) }}
              </el-tag>
              <el-tag :type="statusTagType(item.status)" size="small" effect="dark">
                {{ statusLabel(item.status) }}
              </el-tag>
            </div>
            <p class="card-desc" :title="item.description">{{ item.description || '暂无描述' }}</p>
            <div class="card-meta">
              <span class="meta-item">
                <el-icon><Box /></el-icon> v{{ item.version || '1.0' }}
              </span>
              <span class="meta-item">
                <el-icon><User /></el-icon> {{ item.author || '--' }}
              </span>
            </div>
          </div>

          <!-- 卡片底部操作 -->
          <div class="card-footer">
            <el-button-group>
              <el-button v-if="item.status !== 'running'" type="success" size="small" @click="doAction(item.id, 'start')">启动</el-button>
              <el-button v-if="item.status === 'running'" type="warning" size="small" @click="doAction(item.id, 'pause')">暂停</el-button>
              <el-button v-if="item.status === 'paused'" type="primary" size="small" @click="doAction(item.id, 'resume')">恢复</el-button>
              <el-button v-if="item.status !== 'stopped'" type="danger" size="small" @click="doAction(item.id, 'stop')">停止</el-button>
            </el-button-group>
            <div class="card-extra-actions">
              <el-button link type="primary" size="small" @click="goCreateInstance(item)">创建实例</el-button>
              <el-button link type="success" size="small" @click="goQuickBacktest(item)">快速回测</el-button>
            </div>
          </div>
        </div>
      </div>

      <!-- 分页 -->
      <div v-if="total > pageSize" class="pagination-wrap">
        <el-pagination
          v-model:current-page="page"
          :total="total"
          :page-size="pageSize"
          layout="prev, pager, next"
          @current-change="loadData"
        />
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { getStrategyList, strategyAction } from '../../api'
import { ElMessage } from 'element-plus'
import { Search, Refresh, Box, User } from '@element-plus/icons-vue'

const router = useRouter()
const loading = ref(false)
const items = ref([])
const total = ref(0)
const page = ref(1)
const pageSize = 20
const searchKeyword = ref('')
const activeCategory = ref('')

const categoryTabs = [
  { label: '趋势', value: 'trend' },
  { label: '形态', value: 'pattern' },
  { label: '反转', value: 'reversal' },
  { label: '江恩', value: 'gann' },
  { label: '综合', value: 'composite' }
]

const categoryLabelMap = { trend: '趋势', pattern: '形态', reversal: '反转', gann: '江恩', composite: '综合' }
const categoryTagMap = { trend: 'primary', pattern: 'success', reversal: 'warning', gann: 'danger', composite: 'info' }
const statusLabelMap = { running: '运行中', paused: '已暂停', stopped: '已停止', ready: '就绪' }
const statusTagMap = { running: 'success', paused: 'warning', stopped: 'info', ready: '' }

const categoryLabel = (c) => categoryLabelMap[c] || '综合'
const categoryTagType = (c) => categoryTagMap[c] || 'info'
const statusLabel = (s) => statusLabelMap[s] || '已停止'
const statusTagType = (s) => statusTagMap[s] || 'info'

const filteredItems = computed(() => {
  let list = items.value
  if (activeCategory.value) {
    list = list.filter((i) => i.category === activeCategory.value)
  }
  if (searchKeyword.value) {
    const kw = searchKeyword.value.toLowerCase()
    list = list.filter((i) => {
      const name = (i.name || '').toLowerCase()
      const code = (i.strategy_code || i.id || '').toLowerCase()
      const desc = (i.description || '').toLowerCase()
      return name.includes(kw) || code.includes(kw) || desc.includes(kw)
    })
  }
  return list
})

const runningCount = computed(() => items.value.filter((i) => i.status === 'running').length)
const pausedCount = computed(() => items.value.filter((i) => i.status === 'paused').length)
const stoppedCount = computed(() => items.value.filter((i) => i.status === 'stopped').length)

let searchTimer = null
const onSearchInput = () => {
  clearTimeout(searchTimer)
  searchTimer = setTimeout(() => { page.value = 1 }, 300)
}

const onCategoryChange = () => {
  page.value = 1
}

const clearFilters = () => {
  searchKeyword.value = ''
  activeCategory.value = ''
  page.value = 1
}

const loadData = async () => {
  loading.value = true
  try {
    const res = await getStrategyList({ page: page.value, page_size: pageSize })
    items.value = res.data?.items || []
    total.value = res.data?.total || 0
  } catch (e) {
    console.error('加载策略列表失败:', e)
    ElMessage.error('加载策略列表失败')
  }
  loading.value = false
}

const doAction = async (id, action) => {
  try {
    await strategyAction(id, action)
    ElMessage.success('操作成功')
    loadData()
  } catch (e) {
    ElMessage.error(e?.message || '操作失败')
  }
}

const goCreateInstance = (item) => {
  router.push({ path: '/strategy-instance', query: { strategy_id: item.id, strategy_name: item.name } })
}

const goQuickBacktest = (item) => {
  router.push({ path: '/backtest', query: { strategy_code: item.id, strategy_name: item.name } })
}

onMounted(loadData)
</script>

<style scoped>
.strategy-page {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.card-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 16px;
}

@media (max-width: 1400px) {
  .card-grid { grid-template-columns: repeat(2, 1fr); }
}
@media (max-width: 900px) {
  .card-grid { grid-template-columns: 1fr; }
}

/* 策略卡片 */
.strategy-card {
  background: #fff;
  border: 1px solid #e4e7ed;
  border-radius: 12px;
  overflow: hidden;
  transition: all 0.25s ease;
  display: flex;
  flex-direction: column;
}
.strategy-card:hover {
  box-shadow: 0 4px 16px rgba(0, 0, 0, 0.08);
  transform: translateY(-2px);
  border-color: #c6d0e0;
}
.strategy-card.is-running {
  border-color: #67c23a;
  box-shadow: 0 0 0 1px rgba(103, 194, 58, 0.15);
}

.card-header {
  padding: 16px 16px 12px;
  background: linear-gradient(135deg, #f5f7fa 0%, #fafbfc 100%);
  border-bottom: 1px solid #ebeef5;
}
.card-title-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
}
.card-title {
  margin: 0;
  font-size: 15px;
  font-weight: 600;
  color: #303133;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.card-code {
  margin-top: 6px;
  display: inline-block;
  font-size: 12px;
  color: #909399;
  background: #f0f2f5;
  padding: 2px 8px;
  border-radius: 4px;
}

.status-dot {
  width: 10px;
  height: 10px;
  border-radius: 50%;
  flex-shrink: 0;
  position: relative;
}
.status-dot.status-running { background: #67c23a; }
.status-dot.status-paused { background: #e6a23c; }
.status-dot.status-stopped { background: #c0c4cc; }
.status-dot.status-ready { background: #909399; }

.card-body {
  padding: 12px 16px;
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 10px;
}
.card-tags {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
}
.card-desc {
  margin: 0;
  font-size: 13px;
  color: #606266;
  line-height: 1.5;
  overflow: hidden;
  text-overflow: ellipsis;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  min-height: 36px;
}
.card-meta {
  display: flex;
  gap: 16px;
  font-size: 12px;
  color: #909399;
}
.meta-item {
  display: flex;
  align-items: center;
  gap: 4px;
}

.card-footer {
  padding: 10px 16px;
  border-top: 1px solid #ebeef5;
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 8px;
  background: #fafbfc;
}
.card-extra-actions {
  display: flex;
  gap: 4px;
}

/* 骨架屏 */
.strategy-card-skeleton {
  border: 1px solid #ebeef5;
  border-radius: 12px;
  overflow: hidden;
  background: #fff;
}

/* 空状态 */
.empty-state {
  text-align: center;
  padding: 48px 16px;
}
.empty-state-icon {
  font-size: 48px;
  margin-bottom: 12px;
}
.empty-state-text {
  font-size: 14px;
  color: #909399;
}

/* 分页 */
.pagination-wrap {
  display: flex;
  justify-content: flex-end;
  margin-top: 16px;
  padding-top: 12px;
  border-top: 1px solid #ebeef5;
}
</style>
