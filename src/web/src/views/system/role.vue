<!--
  文件名: role.vue
  相对路径: src/web/src/views/system/role.vue
  功能: 角色权限管理 - 角色CRUD + 权限树配置 + 角色详情
  开源协议: AGPL-3.0
  版权与作者: Copyright (c) 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
  创建日期: 2026-06-27
-->
<template>
  <div class="role-page">
    <!-- 统计卡片 -->
    <div class="stat-grid">
      <div class="stat-card info">
        <div class="stat-label">角色总数</div>
        <div class="stat-value">{{ roles.length }}</div>
      </div>
      <div class="stat-card success">
        <div class="stat-label">已启用</div>
        <div class="stat-value">{{ roles.filter((r) => r.status === 'enabled').length }}</div>
      </div>
      <div class="stat-card warning">
        <div class="stat-label">已禁用</div>
        <div class="stat-value">{{ roles.filter((r) => r.status === 'disabled').length }}</div>
      </div>
      <div class="stat-card">
        <div class="stat-label">总用户数</div>
        <div class="stat-value">{{ totalUsers }}</div>
      </div>
    </div>

    <!-- 角色列表 -->
    <div class="page-card">
      <div class="page-card-header">
        <span class="page-card-title">角色列表</span>
        <div class="btn-group">
          <el-button type="primary" @click="openCreateDialog">
            <el-icon><Plus /></el-icon> 新建角色
          </el-button>
        </div>
      </div>

      <el-table :data="roles" stripe>
        <el-table-column label="角色名称" width="160" sortable>
          <template #default="{ row }">
            <div style="display: flex; align-items: center; gap: 8px">
              <el-icon :size="18" color="#409EFF"><Avatar /></el-icon>
              <span style="font-weight: 600">{{ row.name }}</span>
            </div>
          </template>
        </el-table-column>
        <el-table-column prop="description" label="描述" min-width="220" show-overflow-tooltip />
        <el-table-column label="用户数" width="100" align="center">
          <template #default="{ row }">
            <el-tag type="info" size="small" round>{{ row.user_count ?? 0 }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="状态" width="100" align="center">
          <template #default="{ row }">
            <el-tag :type="row.status === 'enabled' ? 'success' : 'danger'" size="small" effect="dark">
              {{ row.status === 'enabled' ? '启用' : '禁用' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="权限分类数" width="110" align="center">
          <template #default="{ row }">
            <span class="perm-count">{{ countCategories(row.permissions) }}</span>
          </template>
        </el-table-column>
        <el-table-column prop="created_at" label="创建时间" width="170" />
        <el-table-column label="操作" width="260" fixed="right">
          <template #default="{ row }">
            <el-button link type="primary" @click="viewRoleDetail(row)">详情</el-button>
            <el-button link type="primary" @click="openEditDialog(row)">编辑</el-button>
            <el-button link type="warning" @click="toggleStatus(row)">
              {{ row.status === 'enabled' ? '禁用' : '启用' }}
            </el-button>
            <el-button link type="danger" @click="deleteRole(row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>
    </div>

    <!-- 角色详情弹窗 -->
    <el-dialog v-model="detailDialogVisible" title="角色详情" width="550px">
      <template v-if="detailRole">
        <el-descriptions :column="2" border>
          <el-descriptions-item label="角色名称">{{ detailRole.name }}</el-descriptions-item>
          <el-descriptions-item label="状态">
            <el-tag :type="detailRole.status === 'enabled' ? 'success' : 'danger'" size="small">
              {{ detailRole.status === 'enabled' ? '启用' : '禁用' }}
            </el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="描述" :span="2">{{ detailRole.description }}</el-descriptions-item>
          <el-descriptions-item label="用户数">{{ detailRole.user_count ?? 0 }}</el-descriptions-item>
          <el-descriptions-item label="创建时间">{{ detailRole.created_at || '--' }}</el-descriptions-item>
          <el-descriptions-item label="权限列表" :span="2">
            <el-tag v-for="p in detailRole.permissions" :key="p" size="small" style="margin: 2px">{{ p }}</el-tag>
            <span v-if="!detailRole.permissions?.length" class="text-secondary">无权限</span>
          </el-descriptions-item>
        </el-descriptions>
      </template>
    </el-dialog>

    <!-- 创建/编辑角色弹窗 -->
    <el-dialog
      v-model="formDialogVisible"
      :title="isEditing ? '编辑角色' : '新建角色'"
      width="600px"
      destroy-on-close
    >
      <el-form :model="form" label-width="80px">
        <el-form-item label="角色名称" required>
          <el-input v-model="form.name" placeholder="例如: trader" />
        </el-form-item>
        <el-form-item label="描述">
          <el-input v-model="form.description" type="textarea" :rows="2" placeholder="角色描述" />
        </el-form-item>
        <el-form-item label="状态">
          <el-switch v-model="form.enabled" active-text="启用" inactive-text="禁用" />
        </el-form-item>
        <el-form-item label="权限配置" required>
          <el-tree
            ref="permTreeRef"
            :data="permissionTreeData"
            show-checkbox
            node-key="id"
            :default-checked-keys="form.checkedPerms"
            default-expand-all
            check-strictly
            style="max-height: 350px; overflow-y: auto; border: 1px solid #ebeef5; border-radius: 8px; padding: 8px"
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="formDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="submitForm">{{ isEditing ? '保存' : '创建' }}</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, computed } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Plus, Avatar } from '@element-plus/icons-vue'

const roles = ref([
  {
    name: 'superadmin', description: '超级管理员 - 拥有所有权限',
    permissions: ['*'], status: 'enabled', user_count: 1,
    created_at: '2026-06-27 00:00:00'
  },
  {
    name: 'admin', description: '管理员 - 用户管理和系统配置',
    permissions: ['user:read', 'user:write', 'strategy:read', 'strategy:write', 'order:read', 'order:write', 'risk:read', 'risk:write', 'config:read', 'config:write', 'report:read', 'report:write'],
    status: 'enabled', user_count: 3, created_at: '2026-06-27 00:00:00'
  },
  {
    name: 'trader', description: '交易员 - 策略和交易操作',
    permissions: ['strategy:read', 'strategy:write', 'strategy:execute', 'order:read', 'order:write', 'position:read', 'risk:read', 'report:read'],
    status: 'enabled', user_count: 5, created_at: '2026-06-27 00:00:00'
  },
  {
    name: 'viewer', description: '观察者 - 只读权限',
    permissions: ['strategy:read', 'order:read', 'position:read', 'risk:read', 'report:read'],
    status: 'enabled', user_count: 10, created_at: '2026-06-27 00:00:00'
  }
])

const permissionTreeData = [
  {
    id: 'dashboard', label: '仪表盘',
    children: [{ id: 'dashboard:view', label: '查看仪表盘' }]
  },
  {
    id: 'market', label: '行情中心',
    children: [
      { id: 'market:view', label: '查看行情' },
      { id: 'market:export', label: '导出数据' }
    ]
  },
  {
    id: 'strategy', label: '策略管理',
    children: [
      { id: 'strategy:view', label: '查看策略' },
      { id: 'strategy:create', label: '创建策略' },
      { id: 'strategy:edit', label: '编辑策略' },
      { id: 'strategy:delete', label: '删除策略' },
      { id: 'strategy:execute', label: '执行/部署策略' }
    ]
  },
  {
    id: 'trade', label: '交易管理',
    children: [
      { id: 'trade:view', label: '查看交易' },
      { id: 'trade:create', label: '创建订单' },
      { id: 'trade:approve', label: '审批订单' },
      { id: 'trade:execute', label: '执行交易' }
    ]
  },
  {
    id: 'report', label: '报告中心',
    children: [
      { id: 'report:view', label: '查看报告' },
      { id: 'report:export', label: '导出报告' },
      { id: 'report:schedule', label: '定时发送' }
    ]
  },
  {
    id: 'config', label: '系统配置',
    children: [
      { id: 'config:view', label: '查看配置' },
      { id: 'config:edit', label: '编辑配置' }
    ]
  },
  {
    id: 'monitor', label: '监控中心',
    children: [
      { id: 'monitor:view', label: '查看监控' },
      { id: 'monitor:manage', label: '管理告警' }
    ]
  },
  {
    id: 'system', label: '系统管理',
    children: [
      { id: 'system:view', label: '查看用户/角色' },
      { id: 'system:create', label: '创建用户/角色' },
      { id: 'system:edit', label: '编辑用户/角色' },
      { id: 'system:delete', label: '删除用户/角色' }
    ]
  }
]

const totalUsers = computed(() => roles.value.reduce((s, r) => s + (r.user_count || 0), 0))

const formDialogVisible = ref(false)
const isEditing = ref(false)
const editingRoleName = ref('')
const form = reactive({ name: '', description: '', enabled: true, checkedPerms: [] })
const permTreeRef = ref(null)

const detailDialogVisible = ref(false)
const detailRole = ref(null)

const countCategories = (perms) => {
  if (!perms || !perms.length) return 0
  if (perms.includes('*')) return Object.keys(permissionTreeData).length
  const cats = new Set(perms.map((p) => p.split(':')[0]))
  return cats.size
}

const openCreateDialog = () => {
  isEditing.value = false
  form.name = ''
  form.description = ''
  form.enabled = true
  form.checkedPerms = []
  formDialogVisible.value = true
}

const openEditDialog = (row) => {
  isEditing.value = true
  editingRoleName.value = row.name
  form.name = row.name
  form.description = row.description
  form.enabled = row.status === 'enabled'
  form.checkedPerms = row.permissions?.includes('*') ? flattenAllPerms() : [...(row.permissions || [])]
  formDialogVisible.value = true
}

const flattenAllPerms = () => {
  const result = []
  const walk = (nodes) => {
    nodes.forEach((n) => {
      if (n.children) walk(n.children)
      else result.push(n.id)
    })
  }
  walk(permissionTreeData)
  return result
}

const submitForm = () => {
  if (!form.name.trim()) { ElMessage.warning('请输入角色名称'); return }
  const checkedKeys = permTreeRef.value?.getCheckedKeys() || []
  const halfCheckedKeys = permTreeRef.value?.getHalfCheckedKeys() || []
  const allPerms = [...checkedKeys, ...halfCheckedKeys]

  if (isEditing.value) {
    const idx = roles.value.findIndex((r) => r.name === editingRoleName.value)
    if (idx >= 0) {
      roles.value[idx] = {
        ...roles.value[idx],
        name: form.name,
        description: form.description,
        status: form.enabled ? 'enabled' : 'disabled',
        permissions: allPerms
      }
    }
    ElMessage.success('角色已更新')
  } else {
    roles.value.push({
      name: form.name,
      description: form.description,
      permissions: allPerms,
      status: form.enabled ? 'enabled' : 'disabled',
      user_count: 0,
      created_at: new Date().toISOString().replace('T', ' ').slice(0, 19)
    })
    ElMessage.success('角色已创建')
  }
  formDialogVisible.value = false
}

const toggleStatus = (row) => {
  row.status = row.status === 'enabled' ? 'disabled' : 'enabled'
  ElMessage.success(`角色已${row.status === 'enabled' ? '启用' : '禁用'}`)
}

const deleteRole = async (row) => {
  try {
    await ElMessageBox.confirm(`确定删除角色「${row.name}」？`, '确认删除', { type: 'warning' })
    roles.value = roles.value.filter((r) => r.name !== row.name)
    ElMessage.success('角色已删除')
  } catch (e) { /* cancelled */ }
}

const viewRoleDetail = (row) => {
  detailRole.value = row
  detailDialogVisible.value = true
}
</script>

<style scoped>
.role-page {
  display: flex;
  flex-direction: column;
  gap: 16px;
}
.perm-count {
  font-size: 14px;
  font-weight: 600;
  color: #409EFF;
}
.text-secondary {
  color: #c0c4cc;
}
</style>
