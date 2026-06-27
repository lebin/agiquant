<!--
  文件名: AdminLayout.vue
  相对路径: src/web/src/layouts/AdminLayout.vue
  功能: 管理后台布局，侧边栏+顶栏+内容区（美化版）
  开源协议: AGPL-3.0
  版权与作者: Copyright (c) 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
  创建日期: 2026-06-27
-->
<template>
  <el-container class="admin-layout">
    <!-- 侧边栏 -->
    <el-aside :width="isCollapse ? '64px' : '220px'" class="sidebar">
      <div class="sidebar-logo" :class="{ collapsed: isCollapse }">
        <img src="@/assets/logo/logo.png" alt="AgiQuant" class="logo-img" />
        <span v-if="!isCollapse" class="logo-text">AgiQuant</span>
      </div>
      <el-scrollbar class="sidebar-menu-wrap">
        <el-menu
          :default-active="activeMenu"
          :collapse="isCollapse"
          :collapse-transition="false"
          background-color="#304156"
          text-color="#bfcbd9"
          active-text-color="#409EFF"
          router
        >
          <el-menu-item index="/dashboard">
            <el-icon><DataBoard /></el-icon>
            <template #title>仪表盘</template>
          </el-menu-item>

          <el-sub-menu index="market-group">
            <template #title><el-icon><TrendCharts /></el-icon><span>行情交易</span></template>
            <el-menu-item index="/market">行情中心</el-menu-item>
            <el-menu-item index="/kline">K线图表</el-menu-item>
          </el-sub-menu>

          <el-sub-menu index="strategy-group">
            <template #title><el-icon><Cpu /></el-icon><span>策略管理</span></template>
            <el-menu-item index="/strategy">策略列表</el-menu-item>
            <el-menu-item index="/studio">策略工坊</el-menu-item>
            <el-menu-item index="/export">策略导出</el-menu-item>
          </el-sub-menu>

          <el-sub-menu index="analysis-group">
            <template #title><el-icon><DataAnalysis /></el-icon><span>分析回测</span></template>
            <el-menu-item index="/backtest">回测分析</el-menu-item>
            <el-menu-item index="/optimizer">参数优化</el-menu-item>
            <el-menu-item index="/portfolio">投资组合</el-menu-item>
            <el-menu-item index="/attribution">归因分析</el-menu-item>
          </el-sub-menu>

          <el-sub-menu index="risk-group">
            <template #title><el-icon><Shield /></el-icon><span>风险控制</span></template>
            <el-menu-item index="/risk">风控规则</el-menu-item>
            <el-menu-item index="/circuit-breaker">熔断管理</el-menu-item>
          </el-sub-menu>

          <el-sub-menu index="config-group">
            <template #title><el-icon><Setting /></el-icon><span>系统配置</span></template>
            <el-menu-item index="/config">配置中心</el-menu-item>
            <el-menu-item index="/datasource">数据源</el-menu-item>
            <el-menu-item index="/factors">因子库</el-menu-item>
            <el-menu-item index="/third-party">第三方</el-menu-item>
          </el-sub-menu>

          <el-sub-menu index="system-group">
            <template #title><el-icon><Tickets /></el-icon><span>系统管理</span></template>
            <el-menu-item index="/account">账户管理</el-menu-item>
            <el-menu-item index="/order">订单管理</el-menu-item>
            <el-menu-item index="/position">持仓管理</el-menu-item>
            <el-menu-item index="/report">报告中心</el-menu-item>
            <el-menu-item index="/audit">审计日志</el-menu-item>
          </el-sub-menu>
        </el-menu>
      </el-scrollbar>
    </el-aside>

    <!-- 主内容区 -->
    <el-container class="main-container">
      <!-- 顶部导航 -->
      <el-header class="header">
        <div class="header-left">
          <el-icon class="collapse-btn" @click="isCollapse = !isCollapse">
            <Fold v-if="!isCollapse" />
            <Expand v-else />
          </el-icon>
          <el-breadcrumb separator="/">
            <el-breadcrumb-item>{{ route.meta.title || '仪表盘' }}</el-breadcrumb-item>
          </el-breadcrumb>
        </div>
        <div class="header-right">
          <el-dropdown @command="handleCommand" trigger="click">
            <div class="user-info">
              <el-avatar :size="32" style="background: #409EFF">
                {{ (auth.user?.username || 'A').charAt(0).toUpperCase() }}
              </el-avatar>
              <span class="username">{{ auth.user?.username || 'admin' }}</span>
              <el-icon><ArrowDown /></el-icon>
            </div>
            <template #dropdown>
              <el-dropdown-menu>
                <el-dropdown-item disabled>
                  <el-icon><User /></el-icon> {{ auth.user?.username }}
                </el-dropdown-item>
                <el-dropdown-item divided command="logout">
                  <el-icon><SwitchButton /></el-icon> 退出登录
                </el-dropdown-item>
              </el-dropdown-menu>
            </template>
          </el-dropdown>
        </div>
      </el-header>

      <!-- 页面内容 -->
      <el-main class="main-content">
        <router-view v-slot="{ Component }">
          <transition name="fade" mode="out-in">
            <component :is="Component" />
          </transition>
        </router-view>
      </el-main>
    </el-container>
  </el-container>
</template>

<script setup>
import { ref, computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useAuthStore } from '../stores/auth'

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()
const isCollapse = ref(false)
const activeMenu = computed(() => route.path)

const handleCommand = (cmd) => {
  if (cmd === 'logout') {
    auth.logout()
    router.push('/login')
  }
}
</script>

<style scoped>
.admin-layout {
  height: 100vh;
  overflow: hidden;
}

/* 侧边栏 */
.sidebar {
  background: #304156;
  transition: width 0.3s;
  overflow: hidden;
  display: flex;
  flex-direction: column;
}
.sidebar-logo {
  height: 60px;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  color: #fff;
  font-size: 18px;
  font-weight: 700;
  border-bottom: 1px solid rgba(255,255,255,0.1);
  flex-shrink: 0;
  padding: 0 12px;
}
.sidebar-logo.collapsed .logo-text { display: none; }
.logo-img {
  width: 32px;
  height: 32px;
  border-radius: 6px;
  object-fit: contain;
}
.logo-text { white-space: nowrap; }
.sidebar-menu-wrap {
  flex: 1;
  overflow: hidden;
}
.el-menu {
  border-right: none !important;
}

/* 主容器 */
.main-container {
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

/* 顶部导航 */
.header {
  height: 60px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 20px;
  background: #fff;
  border-bottom: 1px solid #ebeef5;
  box-shadow: 0 1px 4px rgba(0,0,0,0.04);
  z-index: 10;
}
.header-left {
  display: flex;
  align-items: center;
  gap: 16px;
}
.collapse-btn {
  cursor: pointer;
  font-size: 20px;
  color: #606266;
  transition: color 0.2s;
}
.collapse-btn:hover { color: #409EFF; }
.header-right {
  display: flex;
  align-items: center;
  gap: 16px;
}
.user-info {
  display: flex;
  align-items: center;
  gap: 8px;
  cursor: pointer;
  padding: 4px 8px;
  border-radius: 6px;
  transition: background 0.2s;
}
.user-info:hover { background: #f5f7fa; }
.username {
  font-size: 14px;
  color: #606266;
  font-weight: 500;
}

/* 内容区 */
.main-content {
  background: #f0f2f5;
  padding: 20px;
  overflow-y: auto;
}

/* 页面过渡 */
.fade-enter-active,
.fade-leave-active {
  transition: opacity 0.2s ease;
}
.fade-enter-from,
.fade-leave-to {
  opacity: 0;
}
</style>
