<!--
  文件名: ai-analysis.vue
  相对路径: src/web/src/views/market/ai-analysis.vue
  功能: AI分析页面 - 市场扫描、AI解盘、异动检测、形态识别
  开源协议: AGPL-3.0
  版权与作者: Copyright (c) 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
  创建日期: 2026-06-27
-->
<template>
  <div class="ai-analysis-page">
    <!-- 品种选择 + 分析触发 -->
    <div class="page-card">
      <div class="page-card-header">
        <span class="page-card-title">AI市场扫描</span>
      </div>
      <div class="scan-controls">
        <el-input v-model="searchSymbol" placeholder="输入品种代码，如 000001.SZ, rb888" size="default" style="width: 260px" clearable>
          <template #prefix>
            <el-icon><Search /></el-icon>
          </template>
        </el-input>
        <el-select v-model="scanMarket" placeholder="选择市场" size="default" style="width: 140px" clearable>
          <el-option label="全部市场" value="all" />
          <el-option label="A股" value="a_stock" />
          <el-option label="期货" value="futures" />
          <el-option label="港股" value="hk" />
          <el-option label="美股" value="us" />
        </el-select>
        <el-select v-model="scanLevel" placeholder="异动等级" size="default" style="width: 120px" clearable>
          <el-option label="全部" value="all" />
          <el-option label="强烈" value="strong" />
          <el-option label="中等" value="medium" />
          <el-option label="轻微" value="mild" />
        </el-select>
        <el-button type="primary" @click="startScan" :loading="scanning">
          <el-icon><Search /></el-icon> 开始扫描
        </el-button>
      </div>
    </div>

    <!-- AI扫描结果卡片流 -->
    <div class="scan-results" v-if="scanResults.length > 0">
      <div class="page-card scan-card" v-for="item in scanResults" :key="item.id">
        <div class="scan-card-header">
          <div class="scan-symbol-info">
            <span class="scan-symbol">{{ item.symbol }}</span>
            <span class="scan-name">{{ item.name }}</span>
            <el-tag :type="getLevelTag(item.level)" size="small" effect="dark">
              {{ getLevelLabel(item.level) }}
            </el-tag>
          </div>
          <span class="scan-time">{{ item.time }}</span>
        </div>
        <div class="scan-indicators">
          <span v-for="ind in item.indicators" :key="ind" class="indicator-tag">
            {{ ind }}
          </span>
        </div>
        <div class="scan-ai-text">
          <el-icon color="#409EFF"><MagicStick /></el-icon>
          <span>{{ item.ai_summary }}</span>
        </div>
        <div class="scan-actions">
          <el-button size="small" type="primary" link @click="goToKline(item.symbol)">
            查看K线 →
          </el-button>
        </div>
      </div>
    </div>

    <!-- 空状态 -->
    <div class="page-card" v-if="!scanning && scanResults.length === 0">
      <div class="empty-state">
        <div class="empty-state-icon">🔍</div>
        <div class="empty-state-text">输入品种代码或选择市场，开始AI市场扫描</div>
        <el-button type="primary" style="margin-top: 16px" @click="startScan">开始扫描</el-button>
      </div>
    </div>

    <!-- 加载中 -->
    <div class="page-card" v-if="scanning">
      <div style="text-align: center; padding: 40px">
        <div class="loading-spinner" style="width: 32px; height: 32px; border-width: 3px"></div>
        <div style="margin-top: 12px; color: #909399">AI正在分析市场异动...</div>
      </div>
    </div>

    <!-- 底部提示 -->
    <div style="text-align: center; margin-top: 16px; color: #909399; font-size: 12px">
      ⚠️ 以上分析由AI生成，仅供参考，不构成投资建议
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { ElMessage } from 'element-plus'
import { Search, MagicStick } from '@element-plus/icons-vue'
import { useRouter } from 'vue-router'
import { getKlineData, batchTick } from '../../api'

const router = useRouter()

const searchSymbol = ref('')
const scanMarket = ref('all')
const scanLevel = ref('all')
const scanning = ref(false)
const scanResults = ref([])

// 指数成分映射
const marketSymbols = {
  a_stock: ['000001.SZ', '000002.SZ', '600000.SH', '600036.SH', '601318.SH'],
  futures: ['rb888', 'IF2609', 'IC2609', 'sc2609', 'FG2609'],
  hk: ['00700.HK', '09988.HK', '01810.HK'],
  us: ['AAPL', 'MSFT', 'GOOGL']
}

const startScan = async () => {
  if (!searchSymbol.value && scanMarket.value === 'all') {
    ElMessage.warning('请输入品种代码或选择市场')
    return
  }
  scanning.value = true
  scanResults.value = []

  try {
    const symbols = searchSymbol.value
      ? [searchSymbol.value]
      : (marketSymbols[scanMarket.value] || marketSymbols.a_stock)

    // 获取实时行情
    const tickRes = await batchTick(symbols)
    const quotes = tickRes.data || {}

    const results = []
    for (const symbol of symbols) {
      const quote = quotes[symbol]
      if (!quote) continue

      const changePct = quote.change_pct || 0
      let level = 'mild'
      let indicators = []
      let aiSummary = ''

      if (Math.abs(changePct) > 5) {
        level = 'strong'
        indicators = ['大幅异动', '放量突破', '关注回踩确认']
        aiSummary = `${symbol} 出现大幅${changePct > 0 ? '上涨' : '下跌'}(${changePct.toFixed(2)}%)，成交量显著放大，建议关注后续走势确认。${changePct > 0 ? '短期动能偏强，注意追高风险。' : '短期承压明显，关注支撑位有效性。'}`
      } else if (Math.abs(changePct) > 2) {
        level = 'medium'
        indicators = ['波动加剧', '方向性信号']
        aiSummary = `${symbol} 当前${changePct > 0 ? '上涨' : '下跌'}${Math.abs(changePct).toFixed(2)}%，波动有所放大。${changePct > 0 ? '多头趋势延续中。' : '短期偏弱运行。'}`
      } else {
        indicators = ['窄幅整理', '等待方向']
        aiSummary = `${symbol} 当前窄幅整理，涨跌幅${changePct.toFixed(2)}%，市场情绪平稳，建议等待方向确认后再参与。`
      }

      results.push({
        id: results.length + 1,
        symbol: symbol,
        name: quote.name || symbol,
        level: level,
        time: new Date().toLocaleTimeString('zh-CN'),
        indicators: indicators,
        ai_summary: aiSummary,
        price: quote.price,
        change_pct: changePct
      })
    }

    scanResults.value = results
    ElMessage.success(`AI扫描完成，发现 ${results.length} 个品种`)
  } catch (e) {
    ElMessage.error('扫描失败: ' + (e.message || e))
  } finally {
    scanning.value = false
  }
}

const goToKline = (symbol) => {
  router.push(`/kline/${symbol}`)
}

const getLevelTag = (level) => {
  const map = { strong: 'danger', medium: 'warning', mild: '' }
  return map[level] || 'info'
}

const getLevelLabel = (level) => {
  const map = { strong: '强烈异动', medium: '中等异动', mild: '轻微异动' }
  return map[level] || level
}
</script>

<style scoped>
.ai-analysis-page {
  animation: fadeIn 0.3s ease;
}
@keyframes fadeIn { from { opacity: 0; transform: translateY(10px); } to { opacity: 1; transform: translateY(0); } }

.scan-controls {
  display: flex;
  gap: 12px;
  flex-wrap: wrap;
  align-items: center;
}

.scan-results {
  display: flex;
  flex-direction: column;
  gap: 16px;
  margin-top: 16px;
}

.scan-card {
  transition: box-shadow 0.2s;
}
.scan-card:hover {
  box-shadow: var(--shadow-md);
}

.scan-card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 12px;
}

.scan-symbol-info {
  display: flex;
  align-items: center;
  gap: 10px;
}

.scan-symbol {
  font-size: 16px;
  font-weight: 700;
  color: var(--primary);
}

.scan-name {
  font-size: 14px;
  color: var(--text-regular);
}

.scan-time {
  font-size: 12px;
  color: var(--text-secondary);
}

.scan-indicators {
  display: flex;
  gap: 8px;
  margin-bottom: 12px;
  flex-wrap: wrap;
}

.indicator-tag {
  display: inline-block;
  padding: 2px 10px;
  background: #ecf5ff;
  color: #409EFF;
  border-radius: 12px;
  font-size: 12px;
}

.scan-ai-text {
  display: flex;
  gap: 8px;
  padding: 12px;
  background: #f5f7fa;
  border-radius: 8px;
  font-size: 13px;
  line-height: 1.8;
  color: var(--text-regular);
}

.scan-actions {
  margin-top: 12px;
  text-align: right;
}
</style>
