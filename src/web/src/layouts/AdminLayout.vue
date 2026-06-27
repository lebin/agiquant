<!--
  文件名: AdminLayout.vue
  相对路径: src/web/src/layouts/AdminLayout.vue
  功能: 管理后台布局，侧边栏+顶栏+内容区
  开源协议: AGPL-3.0
  版权与作者: Copyright (c) 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
  创建日期: 2026-06-27
-->
<template>
  <el-container style="height: 100vh">
    <el-aside :width="isCollapse ? '64px' : '220px'" style="transition: width 0.3s; background: #304156">
      <div class="logo" :class="{ collapsed: isCollapse }">
        <span v-if="!isCollapse">AgiQuant</span>
        <span v-else>AQ</span>
      </div>
      <el-menu :default-active="activeMenu" :collapse="isCollapse" background-color="#304156" text-color="#bfcbd9" active-text-color="#409EFF" router>
        <el-menu-item index="/dashboard"><el-icon><DataBoard /></el-icon><span>仪表盘</span></el-menu-item>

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
    </el-aside>

    <el-container>
      <el-header style="display: flex; align-items: center; justify-content: space-between; border-bottom: 1px solid #e6e6e6; background: #fff">
        <el-icon style="cursor: pointer; font-size: 20px" @click="isCollapse = !isCollapse"><Fold v-if="!isCollapse" /><Expand v-else /></el-icon>
        <div style="display: flex; align-items: center; gap: 16px">
          <span style="font-size: 14px; color: #606266">{{ route.meta.title }}</span>
          <el-dropdown @command="handleCommand">
            <span style="cursor: pointer; color: #409EFF">{{ auth.user?.username || 'admin' }} <el-icon><ArrowDown /></el-icon></span>
            <template #dropdown>
              <el-dropdown-menu>
                <el-dropdown-item command="logout">退出登录</el-dropdown-item>
              </el-dropdown-menu>
            </template>
          </el-dropdown>
        </div>
      </el-header>

      <el-main style="background: #f0f2f5; padding: 16px">
        <router-view />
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
.logo {
  height: 60px; display: flex; align-items: center; justify-content: center;
  color: #fff; font-size: 20px; font-weight: 700; border-bottom: 1px solid rgba(255,255,255,0.1);
}
.logo.collapsed { font-size: 16px; }
.el-menu { border-right: none; }
</style>
