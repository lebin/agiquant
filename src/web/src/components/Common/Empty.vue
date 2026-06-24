<!-- File: src/web/src/components/Common/Empty.vue -->
<!--
  空状态组件
  功能：数据为空时展示
-->
<template>
  <div class="empty-container">
    <el-empty :description="description" :image-size="imageSize">
      <template #image>
        <slot name="image">
          <el-icon :size="imageSize" color="#C0C4CC"><Document /></el-icon>
        </slot>
      </template>
      <template #description>
        <slot name="description">{{ description }}</slot>
      </template>
      <template #extra>
        <slot name="extra" />
      </template>
    </el-empty>
  </div>
</template>

<script setup lang="ts">
import { Document } from '@element-plus/icons-vue'

withDefaults(defineProps<{
  description?: string
  imageSize?: number
}>(), {
  description: '暂无数据',
  imageSize: 80
})
</script>

<style scoped lang="scss">
.empty-container {
  padding: 40px 0;
}
</style>