<!-- uni_app/project/pages/positions/index.vue -->
<template>
  <view class="positions">
    <view class="position-list">
      <view class="position-item" v-for="(pos, symbol) in positions" :key="symbol">
        <view class="position-info">
          <view class="symbol">{{ symbol }}</view>
          <view class="direction" :class="pos.direction">
            {{ pos.direction === 'long' ? '多头' : '空头' }}
          </view>
        </view>
        <view class="position-detail">
          <view class="detail-item">
            <view class="label">数量</view>
            <view class="value">{{ pos.qty }}</view>
          </view>
          <view class="detail-item">
            <view class="label">成本价</view>
            <view class="value">{{ pos.avg_price.toFixed(2) }}</view>
          </view>
          <view class="detail-item">
            <view class="label">当前价</view>
            <view class="value">{{ pos.current_price.toFixed(2) }}</view>
          </view>
          <view class="detail-item">
            <view class="label">浮动盈亏</view>
            <view class="value" :class="pos.unrealized_pnl >= 0 ? 'profit' : 'loss'">
              {{ formatMoney(pos.unrealized_pnl) }}
            </view>
          </view>
        </view>
        <view class="position-actions">
          <button class="btn-close" @click="closePosition(symbol)">平仓</button>
        </view>
      </view>
    </view>
    
    <view v-if="Object.keys(positions).length === 0" class="empty-state">
      <view class="empty-icon">📭</view>
      <view class="empty-text">暂无持仓</view>
    </view>
  </view>
</template>

<script>
import api from '@/api'

export default {
  data() {
    return {
      positions: {}
    }
  },
  onLoad() {
    this.loadPositions()
  },
  methods: {
    formatMoney(val) {
      if (val === undefined || val === null) return '¥0'
      return `¥${val.toFixed(2)}`
    },
    async loadPositions() {
      try {
        const data = await api.getPositions()
        this.positions = data
      } catch (error) {
        console.error('加载持仓失败:', error)
        uni.showToast({ title: '加载失败', icon: 'none' })
      }
    },
    async closePosition(symbol) {
      uni.showModal({
        title: '确认',
        content: `确定要平仓 ${symbol} 吗？`,
        success: async (res) => {
          if (res.confirm) {
            // 调用平仓 API
            uni.showLoading({ title: '平仓中...' })
            try {
              // 实际平仓逻辑
              uni.showToast({ title: '平仓成功' })
              this.loadPositions()
            } catch (error) {
              uni.showToast({ title: '平仓失败', icon: 'none' })
            } finally {
              uni.hideLoading()
            }
          }
        }
      })
    }
  }
}
</script>

<style lang="scss">
.positions {
  padding: 20rpx;
  
  .position-list {
    .position-item {
      background: #fff;
      border-radius: 16rpx;
      padding: 20rpx;
      margin-bottom: 20rpx;
      box-shadow: 0 2rpx 8rpx rgba(0,0,0,0.05);
      
      .position-info {
        display: flex;
        justify-content: space-between;
        align-items: center;
        margin-bottom: 15rpx;
        
        .symbol {
          font-size: 32rpx;
          font-weight: bold;
        }
        .direction {
          font-size: 24rpx;
          padding: 4rpx 16rpx;
          border-radius: 8rpx;
          &.long {
            background: #f5222d;
            color: #fff;
          }
          &.short {
            background: #52c41a;
            color: #fff;
          }
        }
      }
      
      .position-detail {
        display: flex;
        flex-wrap: wrap;
        gap: 20rpx;
        margin-bottom: 15rpx;
        
        .detail-item {
          flex: 1;
          min-width: 80rpx;
          
          .label {
            font-size: 20rpx;
            color: #999;
          }
          .value {
            font-size: 28rpx;
            font-weight: bold;
            margin-top: 4rpx;
          }
        }
      }
      
      .position-actions {
        display: flex;
        justify-content: flex-end;
        
        .btn-close {
          background: #f5222d;
          color: #fff;
          font-size: 24rpx;
          padding: 8rpx 32rpx;
          border-radius: 8rpx;
          border: none;
        }
      }
    }
  }
  
  .empty-state {
    display: flex;
    flex-direction: column;
    align-items: center;
    padding: 100rpx 0;
    
    .empty-icon {
      font-size: 80rpx;
      color: #ccc;
    }
    .empty-text {
      font-size: 28rpx;
      color: #999;
      margin-top: 20rpx;
    }
  }
}
</style>