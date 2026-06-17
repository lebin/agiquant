<!-- uni_app/project/pages/index/index.vue -->
<template>
  <view class="dashboard">
    <view class="header">
      <view class="greeting">你好，{{ username }}</view>
      <view class="date">{{ currentDate }}</view>
    </view>
    
    <view class="summary-cards">
      <view class="card total-equity">
        <view class="card-label">总权益</view>
        <view class="card-value">{{ formatMoney(totalEquity) }}</view>
        <view class="card-change" :class="equityChange >= 0 ? 'up' : 'down'">
          {{ equityChange >= 0 ? '+' : '' }}{{ equityChange }}%
        </view>
      </view>
      <view class="card unrealized-pnl">
        <view class="card-label">浮动盈亏</view>
        <view class="card-value" :class="unrealizedPnl >= 0 ? 'profit' : 'loss'">
          {{ formatMoney(unrealizedPnl) }}
        </view>
      </view>
      <view class="card positions-count">
        <view class="card-label">持仓数量</view>
        <view class="card-value">{{ positionsCount }}</view>
      </view>
    </view>
    
    <view class="equity-chart">
      <view class="chart-title">权益曲线</view>
      <view class="chart-container">
        <ec-canvas id="equity-chart" canvas-id="equityChart" :ec="equityEc"></ec-canvas>
      </view>
    </view>
  </view>
</template>

<script>
import * as echarts from 'echarts'
import dayjs from 'dayjs'
import api from '@/api'

export default {
  data() {
    return {
      username: '用户',
      totalEquity: 0,
      unrealizedPnl: 0,
      positionsCount: 0,
      equityChange: 0,
      equityEc: {
        lazyLoad: true
      }
    }
  },
  computed: {
    currentDate() {
      return dayjs().format('YYYY年MM月DD日')
    }
  },
  onLoad() {
    this.loadData()
  },
  onPullDownRefresh() {
    this.loadData()
  },
  methods: {
    formatMoney(val) {
      if (val === undefined || val === null) return '¥0'
      return `¥${val.toFixed(2)}`
    },
    async loadData() {
      try {
        const summary = await api.getPortfolioSummary()
        this.totalEquity = summary.total_equity
        this.unrealizedPnl = summary.unrealized_pnl
        this.positionsCount = summary.positions_count
        this.equityChange = summary.total_return
        
        const equityData = await api.getEquityCurve(30)
        this.initChart(equityData)
      } catch (error) {
        console.error('加载数据失败:', error)
        uni.showToast({ title: '加载失败', icon: 'none' })
      } finally {
        uni.stopPullDownRefresh()
      }
    },
    initChart(data) {
      if (!data || !data.dates || data.dates.length === 0) return
      
      const canvas = this.$refs['equity-chart']
      const chart = echarts.init(canvas, null, {
        renderer: 'canvas',
        width: canvas.width,
        height: canvas.height
      })
      
      const option = {
        tooltip: {
          trigger: 'axis'
        },
        xAxis: {
          type: 'category',
          data: data.dates
        },
        yAxis: {
          type: 'value',
          name: '权益'
        },
        series: [{
          data: data.values,
          type: 'line',
          smooth: true,
          lineStyle: {
            color: '#007AFF'
          },
          areaStyle: {
            color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
              { offset: 0, color: 'rgba(0,122,255,0.3)' },
              { offset: 1, color: 'rgba(0,122,255,0.0)' }
            ])
          }
        }]
      }
      
      chart.setOption(option)
    }
  }
}
</script>

<style lang="scss">
.dashboard {
  padding: 20rpx;
  
  .header {
    display: flex;
    justify-content: space-between;
    padding: 20rpx 0;
    
    .greeting {
      font-size: 32rpx;
      font-weight: bold;
    }
    .date {
      font-size: 24rpx;
      color: #999;
    }
  }
  
  .summary-cards {
    display: flex;
    justify-content: space-between;
    margin-bottom: 30rpx;
    
    .card {
      flex: 1;
      background: #fff;
      border-radius: 16rpx;
      padding: 20rpx;
      margin-right: 10rpx;
      box-shadow: 0 2rpx 8rpx rgba(0,0,0,0.05);
      
      &:last-child {
        margin-right: 0;
      }
      
      .card-label {
        font-size: 24rpx;
        color: #999;
      }
      .card-value {
        font-size: 36rpx;
        font-weight: bold;
        margin-top: 10rpx;
      }
      .card-change {
        font-size: 20rpx;
        margin-top: 10rpx;
        &.up { color: #f5222d; }
        &.down { color: #52c41a; }
      }
    }
    
    .total-equity .card-value { color: #007AFF; }
    .unrealized-pnl {
      .profit { color: #52c41a; }
      .loss { color: #f5222d; }
    }
    .positions-count .card-value { color: #faad14; }
  }
  
  .equity-chart {
    background: #fff;
    border-radius: 16rpx;
    padding: 20rpx;
    box-shadow: 0 2rpx 8rpx rgba(0,0,0,0.05);
    
    .chart-title {
      font-size: 28rpx;
      font-weight: bold;
      margin-bottom: 20rpx;
    }
    .chart-container {
      height: 400rpx;
    }
  }
}
</style>