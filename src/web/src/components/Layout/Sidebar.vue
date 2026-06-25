<!-- File: src/web/src/components/Layout/Sidebar.vue -->
<!--
  侧边栏导航组件
  功能：菜单导航、折叠、路由高亮
-->
<template>
  <div class="sidebar-container">
    <div class="logo-container">
      <img v-if="!collapse" src="@/assets/images/logo.svg" alt="AgiQuant" class="logo" />
      <span v-if="!collapse" class="logo-text">AgiQuant</span>
      <span v-else class="logo-text-mini">AQ</span>
    </div>
    <el-menu
      :default-active="activeMenu"
      :collapse="collapse"
      :unique-opened="true"
      router
      background-color="#304156"
      text-color="#bfcbd9"
      active-text-color="#409EFF"
    >
      <el-menu-item v-for="route in routes" :key="route.path" :index="route.path">
        <el-icon><component :is="route.meta?.icon" /></el-icon>
        <template #title>{{ route.meta?.title }}</template>
      </el-menu-item>
    </el-menu>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { useRoute } from 'vue-router'

const props = defineProps<{
  collapse?: boolean
  menuRoutes?: any[]
}>()

const route = useRoute()

const activeMenu = computed(() => route.path)
const routes = computed(() => props.menuRoutes || [])
</script>

<style scoped lang="scss">
.sidebar-container {
  height: 100vh;
  background-color: #304156;
  overflow-y: auto;
  overflow-x: hidden;
  .logo-container {
    height: 60px;
    display: flex;
    align-items: center;
    justify-content: center;
    padding: 10px;
    .logo { height: 40px; margin-right: 10px; }
    .logo-text { color: #fff; font-size: 18px; font-weight: bold; }
    .logo-text-mini { color: #fff; font-size: 16px; font-weight: bold; }
  }
}
</style>