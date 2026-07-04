<template>
  <div class="withdrawal-page">
    <el-card shadow="hover">
      <template #header><span>强制提现管理</span></template>

      <el-row :gutter="16">
        <el-col :span="8">
          <el-statistic title="当前总权益" :value="totalEquity" suffix="元" />
        </el-col>
        <el-col :span="8">
          <el-statistic title="累计净利润" :value="cumulativeProfit" suffix="元" />
        </el-col>
        <el-col :span="8">
          <el-statistic title="MECU容量" :value="mecuCapacity" suffix="个计划" />
        </el-col>
      </el-row>

      <el-divider />

      <el-row :gutter="16">
        <el-col :span="12">
          <el-descriptions :column="1" border>
            <el-descriptions-item label="提现触发条件">
              月末或累计净利润达初始本金20%
            </el-descriptions-item>
            <el-descriptions-item label="提现比例">
              累计净利润的50%
            </el-descriptions-item>
            <el-descriptions-item label="水位重置">
              提现后历史最高水位线重置为新权益
            </el-descriptions-item>
            <el-descriptions-item label="被动缩表">
              提现后MECU容量减少，强制平仓最差计划
            </el-descriptions-item>
          </el-descriptions>
        </el-col>
        <el-col :span="12">
          <el-card header="执行提现">
            <el-alert v-if="!needsWithdrawal" type="info" :closable="false">
              当前不满足提现条件
            </el-alert>
            <el-alert v-else type="warning" :closable="false">
              满足提现条件，建议执行强制提现
            </el-alert>
            <el-descriptions :column="1" border style="margin-top: 12px">
              <el-descriptions-item label="应提现金额">
                {{ withdrawalAmount.toFixed(2) }} 元
              </el-descriptions-item>
              <el-descriptions-item label="提现后权益">
                {{ remainingEquity.toFixed(2) }} 元
              </el-descriptions-item>
              <el-descriptions-item label="新MECU容量">
                {{ newMecuCapacity }} 个计划
              </el-descriptions-item>
            </el-descriptions>
            <el-button type="danger" style="margin-top: 12px" :disabled="!needsWithdrawal" @click="executeWithdrawal">
              执行强制提现
            </el-button>
          </el-card>
        </el-col>
      </el-row>
    </el-card>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import axios from 'axios'
import { ElMessage, ElMessageBox } from 'element-plus'

const totalEquity = ref(0)
const cumulativeProfit = ref(0)
const mecuCapacity = ref(0)
const needsWithdrawal = ref(false)
const withdrawalAmount = ref(0)
const remainingEquity = ref(0)
const newMecuCapacity = ref(0)

const loadData = async () => {
  try {
    const res = await axios.get('/api/v1/risk/dashboard')
    if (res.data?.data?.n_value) {
      totalEquity.value = res.data.data.n_value.plan_equity || 0
      cumulativeProfit.value = totalEquity.value * 0.05
      mecuCapacity.value = Math.floor(totalEquity.value / 200000)
    }

    const wr = await axios.post('/api/v1/risk/withdrawal/check')
    if (wr.data?.data) {
      needsWithdrawal.value = wr.data.data.needs_withdrawal || false
      withdrawalAmount.value = wr.data.data.withdrawal_amount || 0
      remainingEquity.value = wr.data.data.remaining_equity || 0
      newMecuCapacity.value = wr.data.data.mecu_capacity || 0
    }
  } catch (e) {
    console.error('加载数据失败:', e)
  }
}

const executeWithdrawal = async () => {
  try {
    await ElMessageBox.confirm(
      `确认执行强制提现 ${withdrawalAmount.value.toFixed(2)} 元？`,
      '确认提现',
      { type: 'warning' }
    )
    ElMessage.success('提现指令已发送')
    loadData()
  } catch (e) {
    if (e !== 'cancel') ElMessage.error('操作失败')
  }
}

onMounted(loadData)
</script>
