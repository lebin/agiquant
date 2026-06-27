<!--
  文件名: export.vue
  相对路径: src/web/src/views/strategy/export.vue
  功能: 策略导出，ZIP/Python格式导出
  开源协议: AGPL-3.0
  版权与作者: Copyright (c) 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
  创建日期: 2026-06-27
-->
<template>
  <el-card header="策略导出">
    <el-form label-width="100px">
      <el-form-item label="策略ID"><el-input v-model="strategyId" placeholder="策略ID" /></el-form-item>
      <el-form-item label="导出格式">
        <el-radio-group v-model="format"><el-radio value="zip">ZIP包</el-radio><el-radio value="python">Python文件</el-radio></el-radio-group>
      </el-form-item>
      <el-form-item><el-button type="primary" @click="doExport">导出</el-button></el-form-item>
    </el-form>
  </el-card>
</template>

<script setup>
import { ref } from 'vue'
import { exportStrategy } from '../../api'
import { ElMessage } from 'element-plus'

const strategyId = ref('')
const format = ref('zip')
const doExport = async () => {
  try {
    const res = await exportStrategy({ strategy_id: strategyId.value, format: format.value })
    ElMessage.success('导出成功')
  } catch (e) { ElMessage.error('导出失败') }
}
</script>
