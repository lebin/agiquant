<!-- File: src/web/src/components/Layout/Header.vue -->
<!--
  顶部导航组件
  功能：面包屑、用户信息、通知铃铛
-->
<template>
  <header class="header-container">
    <div class="header-left">
      <el-icon class="collapse-btn" @click="emit('toggle-collapse')">
        <component :is="collapse ? 'Expand' : 'Fold'" />
      </el-icon>
      <el-breadcrumb separator="/">
        <el-breadcrumb-item :to="{ path: '/' }">首页</el-breadcrumb-item>
        <el-breadcrumb-item v-if="currentRoute.meta?.title">
          {{ currentRoute.meta.title }}
        </el-breadcrumb-item>
      </el-breadcrumb>
    </div>
    <div class="header-right">
      <NotificationBell />
      <el-dropdown>
        <span class="user-info">
          <el-icon><User /></el-icon>
          <span>{{ userInfo?.nickname || userInfo?.username || '管理员' }}</span>
        </span>
        <template #dropdown>
          <el-dropdown-menu>
            <el-dropdown-item>个人设置</el-dropdown-item>
            <el-dropdown-item divided @click="emit('logout')">退出登录</el-dropdown-item>
          </el-dropdown-menu>
        </template>
      </el-dropdown>
    </div>
  </header>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { useRoute } from 'vue-router'
import { User } from '@element-plus/icons-vue'
import NotificationBell from '@/components/Common/NotificationBell.vue'

const props = defineProps<{ collapse?: boolean; userInfo?: any }>()
const emit = defineEmits<{ (e: 'toggle-collapse'): void; (e: 'logout'): void }>()

const route = useRoute()
const currentRoute = computed(() => route)
</script>

<style scoped lang="scss">
.header-container {
  height: 60px;
  background-color: #fff;
  box-shadow: 0 1px 4px rgba(0,21,41,0.08);
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 20px;
  .header-left { display: flex; align-items: center; gap: 15px;
    .collapse-btn { font-size: 20px; cursor: pointer; transition: color 0.3s;
      &:hover { color: #409EFF; }
    }
  }
  .header-right { display: flex; align-items: center; gap: 15px;
    .user-info { display: flex; align-items: center; gap: 5px; cursor: pointer; padding: 8px 12px; border-radius: 4px;
      transition: background-color 0.3s;
      &:hover { background-color: #f5f7fa; }
    }
  }
}
</style>