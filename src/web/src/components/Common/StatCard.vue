<!-- File: src/web/src/components/Common/StatCard.vue -->
<!--
  统计卡片组件
  功能：展示统计数据，支持数字/货币/百分比格式化
-->
<template>
  <el-card shadow="hover" class="stat-card">
    <div class="stat-content">
      <div class="stat-icon" :style="{ backgroundColor: color }" v-if="icon">
        <el-icon><component :is="icon" /></el-icon>
      </div>
      <div class="stat-info">
        <div class="stat-title">{{ title }}</div>
        <div class="stat-value" :style="{ color: valueColor }">
          {{ formattedValue }}<span class="unit">{{ unit }}</span>
        </div>
        <div v-if="trend !== undefined" class="stat-trend" :class="trend >= 0 ? 'up' : 'down'">
          <el-icon><component :is="trend >= 0 ? 'ArrowUp' : 'ArrowDown'" /></el-icon>
          {{ Math.abs(trend) }}%
        </div>
      </div>
    </div>
  </el-card>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { ArrowUp, ArrowDown } from '@element-plus/icons-vue'

const props = withDefaults(defineProps<{
  title: string
  value: number | string
  unit?: string
  icon?: string
  color?: string
  trend?: number
  format?: 'number' | 'currency' | 'percent'
  precision?: number
}>(), {
  unit: '',
  color: '#409EFF',
  format: 'number',
  precision: 0
})

const formattedValue = computed(() => {
  const num = typeof props.value === 'string' ? parseFloat(props.value) : props.value
  if (isNaN(num)) return props.value
  let val = num.toFixed(props.precision)
  if (props.format === 'currency') return '¥' + val
  if (props.format === 'percent') return val + '%'
  return val
})

const valueColor = computed(() => {
  if (props.trend !== undefined) {
    return props.trend >= 0 ? '#67C23A' : '#F56C6C'
  }
  return '#303133'
})
</script>

<style scoped lang="scss">
.stat-card { margin-bottom: 0;
  .stat-content { display: flex; align-items: center; gap: 15px;
    .stat-icon { width: 50px; height: 50px; border-radius: 8px; display: flex; align-items: center;
      justify-content: center; font-size: 24px; color: #fff; flex-shrink: 0; }
    .stat-info { flex: 1; min-width: 0;
      .stat-title { font-size: 14px; color: #909399; margin-bottom: 4px; }
      .stat-value { font-size: 24px; font-weight: bold; color: #303133; line-height: 1.2;
        .unit { font-size: 14px; font-weight: normal; color: #909399; margin-left: 2px; }
      }
      .stat-trend { font-size: 12px; margin-top: 4px; display: flex; align-items: center; gap: 2px;
        &.up { color: #67C23A; }
        &.down { color: #F56C6C; }
      }
    }
  }
}
</style>