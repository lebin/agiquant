<template>
  <div class="extreme-page">
    <div class="page-card">
      <div class="page-card-header">
        <span class="page-card-title">极端事件处理</span>
      </div>

      <el-alert type="warning" :closable="false" style="margin-bottom: 16px">
        <template #title>
          跳空穿仓预案：若隔夜跳空直接穿透止损价，开盘瞬间由柜台硬止损单以市场价执行平仓。
        </template>
      </el-alert>

      <el-row :gutter="16">
        <el-col :span="8">
          <el-card shadow="hover">
            <template #header><span>跳空监控</span></template>
            <el-table :data="gapEvents" stripe>
              <el-table-column prop="symbol" label="品种" width="100" />
              <el-table-column prop="gap_size" label="跳空幅度" width="100" />
              <el-table-column prop="action" label="处理" width="100" />
            </el-table>
          </el-card>
        </el-col>
        <el-col :span="8">
          <el-card shadow="hover">
            <template #header><span>跌停监控</span></template>
            <el-table :data="limitEvents" stripe>
              <el-table-column prop="symbol" label="品种" width="100" />
              <el-table-column prop="status" label="状态" width="100" />
              <el-table-column prop="action" label="处理" width="100" />
            </el-table>
          </el-card>
        </el-col>
        <el-col :span="8">
          <el-card shadow="hover">
            <template #header><span>网络状态</span></template>
            <el-descriptions :column="1" border>
              <el-descriptions-item label="本地网络">
                <el-tag type="success">正常</el-tag>
              </el-descriptions-item>
              <el-descriptions-item label="交易所连接">
                <el-tag type="success">正常</el-tag>
              </el-descriptions-item>
              <el-descriptions-item label="止损单状态">
                <el-tag type="success">已挂单</el-tag>
              </el-descriptions-item>
            </el-descriptions>
          </el-card>
        </el-col>
      </el-row>
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue'

const gapEvents = ref([])
const limitEvents = ref([])
</script>

<style scoped>
.extreme-page { animation: fadeIn 0.3s ease; }
@keyframes fadeIn { from { opacity: 0; transform: translateY(10px); } to { opacity: 1; transform: translateY(0); } }
</style>
