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
          <el-table-column prop="email" label="邮箱" width="200" />
          <el-table-column prop="roles" label="角色" width="150">
            <template #default="{ row }"><el-tag>{{ row.roles?.[0] || 'user' }}</el-tag></template>
          </el-table-column>
          <el-table-column prop="status" label="状态" width="100">
            <template #default="{ row }"><el-tag :type="row.status === 'active' ? 'success' : 'info'">{{ row.status === 'active' ? '正常' : '禁用' }}</el-tag></template>
          </el-table-column>
          <el-table-column label="操作" width="280">
            <template #default="{ row }">
              <el-button link type="primary" size="small" @click="handleEditUser(row)">编辑</el-button>
              <el-button link :type="row.status === 'active' ? 'warning' : 'success'" size="small" @click="handleToggleUserStatus(row)">
                {{ row.status === 'active' ? '禁用' : '启用' }}
              </el-button>
              <el-button link type="danger" size="small" @click="handleDeleteUser(row)">删除</el-button>
            </template>
          </el-table-column>
        </el-table>
        <el-button type="primary" style="margin-top: 20px" @click="handleAddUser"><el-icon><Plus /></el-icon>添加用户</el-button>
      </el-tab-pane>
    </el-tabs>

    <!-- 用户编辑对话框 -->
    <el-dialog v-model="userDialogVisible" :title="userDialogTitle" width="550px">
      <el-form :model="userForm" label-width="100px">
        <el-form-item label="用户名" required>
          <el-input v-model="userForm.username" :disabled="isEditUser" placeholder="请输入用户名" />
        </el-form-item>
        <el-form-item label="昵称" required>
          <el-input v-model="userForm.nickname" placeholder="请输入昵称" />
        </el-form-item>
        <el-form-item label="邮箱">
          <el-input v-model="userForm.email" placeholder="请输入邮箱" />
        </el-form-item>
        <el-form-item label="密码" :required="!isEditUser">
          <el-input v-model="userForm.password" type="password" :placeholder="isEditUser ? '留空则不修改' : '请输入密码'" show-password />
        </el-form-item>
        <el-form-item label="角色">
          <el-select v-model="userForm.roles" multiple style="width: 100%">
            <el-option label="超级管理员" value="super_admin" />
            <el-option label="管理员" value="admin" />
            <el-option label="交易员" value="trader" />
            <el-option label="分析师" value="analyst" />
            <el-option label="普通用户" value="user" />
          </el-select>
        </el-form-item>
        <el-form-item label="状态">
          <el-radio-group v-model="userForm.status">
            <el-radio label="active">正常</el-radio>
            <el-radio label="disabled">禁用</el-radio>
          </el-radio-group>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="userDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="handleSubmitUser">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Plus } from '@element-plus/icons-vue'

const activeTab = ref('system')
const userList = ref([
  { id: '1', username: 'admin', nickname: '管理员', email: 'admin@agiquant.com', roles: ['super_admin'], status: 'active' }
])

const userDialogVisible = ref(false)
const userDialogTitle = ref('添加用户')
const isEditUser = ref(false)
const editUserId = ref('')

const userForm = reactive({
  username: '',
  nickname: '',
  email: '',
  password: '',
  roles: ['user'],
  status: 'active'
})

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

const handleAddUser = () => {
  isEditUser.value = false
  userDialogTitle.value = '添加用户'
  Object.assign(userForm, { username: '', nickname: '', email: '', password: '', roles: ['user'], status: 'active' })
  userDialogVisible.value = true
}

const handleEditUser = (row: any) => {
  isEditUser.value = true
  userDialogTitle.value = '编辑用户'
  editUserId.value = row.id
  Object.assign(userForm, {
    username: row.username,
    nickname: row.nickname,
    email: row.email || '',
    password: '',
    roles: row.roles || ['user'],
    status: row.status
  })
  userDialogVisible.value = true
}

const handleToggleUserStatus = (row: any) => {
  const newStatus = row.status === 'active' ? 'disabled' : 'active'
  const action = newStatus === 'active' ? '启用' : '禁用'
  ElMessageBox.confirm(`确定${action}用户 "${row.username}"？`, '提示').then(() => {
    row.status = newStatus
    ElMessage.success(`用户已${action}`)
  }).catch(() => {})
}

const handleDeleteUser = (row: any) => {
  if (row.username === 'admin') {
    ElMessage.warning('不能删除超级管理员')
    return
  }
  ElMessageBox.confirm(`确定删除用户 "${row.username}"？此操作不可恢复。`, '危险操作', {
    confirmButtonText: '确定删除',
    cancelButtonText: '取消',
    type: 'error'
  }).then(() => {
    userList.value = userList.value.filter(u => u.id !== row.id)
    ElMessage.success('用户已删除')
  }).catch(() => {})
}

const handleSubmitUser = () => {
  if (!userForm.username || !userForm.nickname) {
    ElMessage.warning('请填写用户名和昵称')
    return
  }
  if (!isEditUser.value && !userForm.password) {
    ElMessage.warning('请填写密码')
    return
  }

  if (isEditUser.value) {
    const idx = userList.value.findIndex(u => u.id === editUserId.value)
    if (idx !== -1) {
      userList.value[idx] = { ...userList.value[idx], ...userForm, id: editUserId.value }
    }
    ElMessage.success('用户已更新')
  } else {
    const newUser = {
      id: Date.now().toString(),
      ...userForm
    }
    userList.value.push(newUser)
    ElMessage.success('用户已创建')
  }
  userDialogVisible.value = false
}
</script>

<style scoped lang="scss">
.system-container { padding: 20px; }
</style>