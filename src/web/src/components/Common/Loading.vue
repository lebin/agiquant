<!-- File: src/web/src/components/Common/Loading.vue -->
<!--
  加载状态组件
  功能：全屏/内联加载状态
-->
<template>
  <div v-if="loading" class="loading-container" :class="{ fullscreen }">
    <div class="loading-content">
      <el-icon class="is-loading" :size="size"><Loading /></el-icon>
      <p v-if="text" class="loading-text">{{ text }}</p>
    </div>
  </div>
  <slot v-else />
</template>

<script setup lang="ts">
import { Loading } from '@element-plus/icons-vue'

withDefaults(defineProps<{
  loading?: boolean
  text?: string
  fullscreen?: boolean
  size?: number
}>(), {
  loading: false,
  text: '加载中...',
  fullscreen: false,
  size: 40
})
</script>

<style scoped lang="scss">
.loading-container {
  display: flex;
  align-items: center;
  justify-content: center;
  min-height: 100px;
  &.fullscreen {
    position: fixed;
    inset: 0;
    z-index: 9999;
    background: rgba(255,255,255,0.8);
    min-height: 100vh;
  }
  .loading-content {
    text-align: center;
    .loading-text { margin-top: 12px; color: #909399; font-size: 14px; }
  }
}
</style>