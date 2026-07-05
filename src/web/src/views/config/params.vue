<template>
  <div class="params-page">
    <div class="page-card">
      <div class="page-card-header">
        <span class="page-card-title">系统参数</span>
      </div>

      <el-tabs v-model="activeTab">
        <el-tab-pane label="风控参数" name="risk">
          <el-form :model="riskParams" label-width="160px">
            <el-form-item label="N值比例">
              <el-input-number v-model="riskParams.n_value_ratio" :min="0.05" :max="0.15" :step="0.01" :precision="2" />
              <span style="margin-left: 8px; color: #909399">默认10%</span>
            </el-form-item>
            <el-form-item label="连续亏损降级阈值">
              <el-input-number v-model="riskParams.consecutive_loss_threshold" :min="2" :max="5" />
              <span style="margin-left: 8px; color: #909399">次</span>
            </el-form-item>
            <el-form-item label="降级后N值比例">
              <el-input-number v-model="riskParams.reduced_ratio" :min="0.03" :max="0.10" :step="0.01" :precision="2" />
              <span style="margin-left: 8px; color: #909399">默认5%</span>
            </el-form-item>
            <el-form-item label="最大仓位比例">
              <el-input-number v-model="riskParams.max_position_ratio" :min="0.10" :max="0.30" :step="0.05" :precision="2" />
              <span style="margin-left: 8px; color: #909399">期货默认25%</span>
            </el-form-item>
            <el-form-item label="月度开仓上限">
              <el-input-number v-model="riskParams.monthly_trade_limit" :min="5" :max="20" />
              <span style="margin-left: 8px; color: #909399">次</span>
            </el-form-item>
            <el-form-item label="MECU（期货）">
              <el-input-number v-model="riskParams.mecu_futures" :min="10000" :max="50000" :step="10000" />
              <span style="margin-left: 8px; color: #909399">元/计划</span>
            </el-form-item>
          </el-form>
        </el-tab-pane>

        <el-tab-pane label="止损参数" name="stoploss">
          <el-form :model="stoplossParams" label-width="160px">
            <el-form-item label="默认止损江恩点数">
              <el-input-number v-model="stoplossParams.default_gann_points" :min="1" :max="5" />
              <span style="margin-left: 8px; color: #909399">默认3点</span>
            </el-form-item>
            <el-form-item label="保本触发点数">
              <el-input-number v-model="stoplossParams.breakeven_trigger" :min="3" :max="10" />
              <span style="margin-left: 8px; color: #909399">浮盈达到此点数后触发保本</span>
            </el-form-item>
            <el-form-item label="追踪止损点数">
              <el-input-number v-model="stoplossParams.trailing_distance" :min="1" :max="5" />
              <span style="margin-left: 8px; color: #909399">江恩点数</span>
            </el-form-item>
          </el-form>
        </el-tab-pane>

        <el-tab-pane label="盈亏比" name="profitratio">
          <el-form :model="profitRatioParams" label-width="160px">
            <el-form-item label="最低盈亏比">
              <el-input-number v-model="profitRatioParams.min_ratio" :min="1.0" :max="2.0" :step="0.1" :precision="1" />
              <span style="margin-left: 8px; color: #909399">默认1.5:1</span>
            </el-form-item>
            <el-form-item label="完美开仓盈亏比">
              <el-input-number v-model="profitRatioParams.perfect_ratio" :min="2.0" :max="5.0" :step="0.5" :precision="1" />
              <span style="margin-left: 8px; color: #909399">默认3.0:1</span>
            </el-form-item>
          </el-form>
        </el-tab-pane>

        <el-tab-pane label="提现规则" name="withdrawal">
          <el-form :model="withdrawalParams" label-width="160px">
            <el-form-item label="提现触发条件">
              <el-input-number v-model="withdrawalParams.trigger_profit_ratio" :min="0.10" :max="0.50" :step="0.05" :precision="2" />
              <span style="margin-left: 8px; color: #909399">累计净利润达初始本金的比例</span>
            </el-form-item>
            <el-form-item label="提现比例">
              <el-input-number v-model="withdrawalParams.withdrawal_ratio" :min="0.30" :max="0.70" :step="0.05" :precision="2" />
              <span style="margin-left: 8px; color: #909399">默认50%</span>
            </el-form-item>
          </el-form>
        </el-tab-pane>
      </el-tabs>

      <el-form-item style="margin-top: 16px">
        <el-button type="primary" @click="saveParams">保存参数</el-button>
        <el-button @click="resetParams">恢复默认</el-button>
      </el-form-item>
    </div>
  </div>
</template>

<script setup>
import { ref, reactive } from 'vue'

const activeTab = ref('risk')

const riskParams = reactive({
  n_value_ratio: 0.10,
  consecutive_loss_threshold: 2,
  reduced_ratio: 0.05,
  max_position_ratio: 0.25,
  monthly_trade_limit: 10,
  mecu_futures: 20000
})

const stoplossParams = reactive({
  default_gann_points: 3,
  breakeven_trigger: 5,
  trailing_distance: 3
})

const profitRatioParams = reactive({
  min_ratio: 1.5,
  perfect_ratio: 3.0
})

const withdrawalParams = reactive({
  trigger_profit_ratio: 0.20,
  withdrawal_ratio: 0.50
})

const saveParams = () => {
  ElMessage.success('参数保存成功')
}

const resetParams = () => {
  ElMessage.info('参数已恢复默认')
}
</script>

<style scoped>
.params-page { animation: fadeIn 0.3s ease; }
@keyframes fadeIn { from { opacity: 0; transform: translateY(10px); } to { opacity: 1; transform: translateY(0); } }
</style>
