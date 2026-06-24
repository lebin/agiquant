<!-- File: src/web/src/views/system/index.vue -->
<!--
  系统设置
  功能：
  1. 系统参数配置
  2. 日志级别管理
  3. 用户管理
  4. 期货品种配置
-->
<template>
  <div class="system-container">
    <el-tabs v-model="activeTab" type="border-card">
      <!-- 系统参数 -->
      <el-tab-pane label="系统参数" name="system">
        <el-form :model="systemConfig" label-width="200px">
          <el-form-item label="默认初始资金"><el-input-number v-model="systemConfig.default_capital" :min="10000" :step="10000" /></el-form-item>
          <el-form-item label="默认手续费率"><el-input-number v-model="systemConfig.default_fee_rate" :min="0" :max="0.01" :step="0.0001" :precision="4" /></el-form-item>
          <el-form-item label="默认滑点"><el-input-number v-model="systemConfig.default_slippage" :min="0" :max="0.01" :step="0.0001" :precision="4" /></el-form-item>
          <el-form-item label="最大持仓数量"><el-input-number v-model="systemConfig.max_positions" :min="1" :max="100" /></el-form-item>
          <el-form-item label="日志级别">
            <el-select v-model="systemConfig.log_level" style="width: 200px">
              <el-option label="DEBUG" value="DEBUG" /><el-option label="INFO" value="INFO" />
              <el-option label="WARNING" value="WARNING" /><el-option label="ERROR" value="ERROR" />
            </el-select>
          </el-form-item>
          <el-form-item><el-button type="primary" @click="saveSystemConfig">保存</el-button><el-button @click="resetSystemConfig">重置</el-button></el-form-item>
        </el-form>
      </el-tab-pane>

      <!-- 用户管理 -->
      <el-tab-pane label="用户管理" name="users">
        <el-table :data="userList">
          <el-table-column prop="username" label="用户名" width="150" />
          <el-table-column prop="nickname" label="昵称" width="150" />
          <el-table-column prop="roles" label="角色" width="150">
            <template #default="{ row }"><el-tag>{{ row.roles?.[0] || 'user' }}</el-tag></template>
          </el-table-column>
          <el-table-column prop="status" label="状态" width="100">
            <template #default="{ row }"><el-tag :type="row.status === 'active' ? 'success' : 'info'">{{ row.status === 'active' ? '正常' : '禁用' }}</el-tag></template>
          </el-table-column>
          <el-table-column label="操作" width="200">
            <template #default="{ row }">
              <el-button link type="primary" size="small">编辑</el-button>
              <el-button link type="danger" size="small">删除</el-button>
            </template>
          </el-table-column>
        </el-table>
        <el-button type="primary" style="margin-top: 20px"><el-icon><Plus /></el-icon>添加用户</el-button>
      </el-tab-pane>
    </el-tabs>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive } from 'vue'
import { ElMessage } from 'element-plus'
import { Plus } from '@element-plus/icons-vue'

const activeTab = ref('system')
const userList = ref([{ username: 'admin', nickname: '管理员', roles: ['super_admin'], status: 'active' }])

const systemConfig = reactive({
  default_capital: 100000,
  default_fee_rate: 0.0003,
  default_slippage: 0.001,
  max_positions: 10,
  log_level: 'INFO'
})

const saveSystemConfig = () => { ElMessage.success('系统配置已保存') }
const resetSystemConfig = () => {
  Object.assign(systemConfig, { default_capital: 100000, default_fee_rate: 0.0003, default_slippage: 0.001, max_positions: 10, log_level: 'INFO' })
  ElMessage.info('已重置')
}
</script>

<style scoped lang="scss">
.system-container { padding: 20px; }
</style>