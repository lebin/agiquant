<!--
  文件名: role.vue
  相对路径: src/web/src/views/system/role.vue
  功能: 角色权限管理页面
  开源协议: AGPL-3.0
  版权与作者: Copyright (c) 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
  创建日期: 2026-06-27
-->
<template>
  <div class="page-card">
    <div class="page-card-header">
      <span class="page-card-title">🔐 角色权限</span>
    </div>

    <el-table :data="roles" stripe>
      <el-table-column prop="name" label="角色名称" width="150" />
      <el-table-column prop="description" label="描述" />
      <el-table-column label="权限数" width="100">
        <template #default="{ row }">{{ row.permissions?.length || 0 }}</template>
      </el-table-column>
      <el-table-column label="权限列表">
        <template #default="{ row }">
          <el-tag v-for="p in row.permissions" :key="p" size="small" style="margin: 2px">{{ p }}</el-tag>
        </template>
      </el-table-column>
    </el-table>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'

const roles = ref([
  { name: 'superadmin', description: '超级管理员 - 拥有所有权限', permissions: ['*'] },
  { name: 'admin', description: '管理员 - 用户管理和系统配置', permissions: ['user:read', 'user:write', 'strategy:read', 'strategy:write', 'order:read', 'order:write', 'risk:read', 'risk:write', 'config:read', 'config:write', 'report:read', 'report:write'] },
  { name: 'trader', description: '交易员 - 策略和交易操作', permissions: ['strategy:read', 'strategy:write', 'strategy:execute', 'order:read', 'order:write', 'position:read', 'risk:read', 'report:read'] },
  { name: 'viewer', description: '观察者 - 只读权限', permissions: ['strategy:read', 'order:read', 'position:read', 'risk:read', 'report:read'] },
])
</script>
