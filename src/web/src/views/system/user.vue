<!--
  文件名: index.vue
  相对路径: src/web/src/views/system/user.vue
  功能: 用户与权限管理，用户CRUD+角色分配
  开源协议: AGPL-3.0
  版权与作者: Copyright (c) 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
  创建日期: 2026-06-27
-->
<template>
  <div class="user-page">
    <div class="page-card">
      <div class="page-card-header">
        <span class="page-card-title">用户管理</span>
        <el-button type="primary" @click="showCreateDialog">
          <el-icon><Plus /></el-icon> 新建用户
        </el-button>
      </div>

      <el-table :data="users" v-loading="loading" stripe>
        <el-table-column prop="id" label="ID" width="80" />
        <el-table-column prop="username" label="用户名" width="150" />
        <el-table-column prop="email" label="邮箱" width="200" />
        <el-table-column label="角色" width="120">
          <template #default="{ row }">
            <el-tag :type="roleTagType(row.role)" size="small">{{ roleLabel(row.role) }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="row.is_active ? 'success' : 'info'" size="small">
              {{ row.is_active ? '启用' : '禁用' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="created_at" label="创建时间" width="180" />
        <el-table-column prop="last_login" label="最后登录" width="180">
          <template #default="{ row }">{{ row.last_login || '--' }}</template>
        </el-table-column>
        <el-table-column label="操作" width="150" fixed="right">
          <template #default="{ row }">
            <el-button link type="primary" @click="editUser(row)">编辑</el-button>
            <el-button link type="danger" @click="deleteUser(row)" :disabled="row.username === 'admin'">删除</el-button>
          </template>
        </el-table-column>
      </el-table>

      <div style="display: flex; justify-content: flex-end; margin-top: 12px">
        <el-pagination v-model:current-page="page" :total="total" :page-size="20" layout="prev, pager, next, total" @current-change="loadUsers" />
      </div>
    </div>

    <!-- 新建/编辑对话框 -->
    <el-dialog v-model="dialogVisible" :title="isEdit ? '编辑用户' : '新建用户'" width="500px">
      <el-form :model="form" :rules="rules" label-width="80px">
        <el-form-item label="用户名" prop="username">
          <el-input v-model="form.username" :disabled="isEdit" />
        </el-form-item>
        <el-form-item label="邮箱" prop="email">
          <el-input v-model="form.email" />
        </el-form-item>
        <el-form-item v-if="!isEdit" label="密码" prop="password">
          <el-input v-model="form.password" type="password" show-password />
        </el-form-item>
        <el-form-item label="角色" prop="role">
          <el-select v-model="form.role" style="width: 100%">
            <el-option label="超级管理员" value="superadmin" />
            <el-option label="管理员" value="admin" />
            <el-option label="交易员" value="trader" />
            <el-option label="观察者" value="viewer" />
          </el-select>
        </el-form-item>
        <el-form-item label="状态">
          <el-switch v-model="form.is_active" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" @click="saveUser">确定</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import request from '../../api/request'

const loading = ref(false)
const users = ref([])
const total = ref(0)
const page = ref(1)
const dialogVisible = ref(false)
const isEdit = ref(false)

const form = reactive({
  username: '',
  email: '',
  password: '',
  role: 'viewer',
  is_active: true
})

const rules = {
  username: [{ required: true, message: '请输入用户名', trigger: 'blur' }],
  password: [{ required: true, message: '请输入密码', trigger: 'blur' }],
  role: [{ required: true, message: '请选择角色', trigger: 'change' }]
}

const roleLabel = (role) => ({ superadmin: '超级管理员', admin: '管理员', trader: '交易员', viewer: '观察者' }[role] || role)
const roleTagType = (role) => ({ superadmin: 'danger', admin: 'warning', trader: '', viewer: 'info' }[role] || 'info')

const loadUsers = async () => {
  loading.value = true
  try {
    const res = await request.get('/admin/users', { params: { page: page.value, page_size: 20 } })
    users.value = res.data?.items || []
    total.value = res.data?.total || 0
  } catch (e) { console.error(e) }
  loading.value = false
}

const showCreateDialog = () => {
  isEdit.value = false
  Object.assign(form, { username: '', email: '', password: '', role: 'viewer', is_active: true })
  dialogVisible.value = true
}

const editUser = (row) => {
  isEdit.value = true
  Object.assign(form, { ...row, password: '' })
  dialogVisible.value = true
}

const saveUser = async () => {
  try {
    if (isEdit.value) {
      await request.put(`/admin/users/${form.id}`, form)
    } else {
      await request.post('/admin/users', form)
    }
    ElMessage.success('操作成功')
    dialogVisible.value = false
    loadUsers()
  } catch (e) {
    ElMessage.error(e?.response?.data?.detail || '操作失败')
  }
}

const deleteUser = async (row) => {
  await ElMessageBox.confirm(`确定删除用户 ${row.username}？`, '确认')
  try {
    await request.delete(`/admin/users/${row.id}`)
    ElMessage.success('删除成功')
    loadUsers()
  } catch (e) {
    ElMessage.error('删除失败')
  }
}

onMounted(loadUsers)
</script>

<style scoped>
.user-page { animation: fadeIn 0.3s ease; }
@keyframes fadeIn { from { opacity: 0; } to { opacity: 1; } }
</style>
