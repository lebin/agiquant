<!--
  文件名: studio.vue
  相对路径: src/web/src/views/strategy/studio.vue
  功能: 策略工坊，在线编写+语法验证+部署
  开源协议: AGPL-3.0
  版权与作者: Copyright (c) 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
  创建日期: 2026-06-27
-->
<template>
  <el-card header="策略工坊">
    <el-input v-model="code" type="textarea" :rows="20" placeholder="# 在此编写策略代码" style="font-family: monospace; margin-bottom: 12px" />
    <div style="display: flex; gap: 8px">
      <el-button type="primary" @click="save">保存</el-button>
      <el-button @click="verify">语法验证</el-button>
      <el-button type="success" @click="deploy">部署</el-button>
    </div>
  </el-card>
</template>

<script setup>
import { ref } from 'vue'
import { saveCustomStrategy, verifyStrategy, deployStrategy } from '../../api'
import { ElMessage } from 'element-plus'

const code = ref('')
const save = async () => {
  try { await saveCustomStrategy({ code: code.value, name: 'custom_strategy' }); ElMessage.success('保存成功') } catch (e) { ElMessage.error('保存失败') }
}
const verify = async () => {
  try { await verifyStrategy('latest'); ElMessage.success('语法验证通过') } catch (e) { ElMessage.error('验证失败') }
}
const deploy = async () => {
  try { await deployStrategy('latest', { environment: 'sim' }); ElMessage.success('部署成功') } catch (e) { ElMessage.error('部署失败') }
}
</script>
