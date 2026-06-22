<!-- File: src/uni_app/project/pages/trades/index.vue -->
<template>
    <view class="trades">
        <view class="trade-list" v-if="trades.length > 0">
            <view class="trade-item" v-for="trade in trades" :key="trade.id">
                <view class="trade-header">
                    <view class="trade-symbol">
                        <uni-icons type="list" size="18" color="#007AFF"></uni-icons>
                        <text>{{ trade.symbol }}</text>
                    </view>
                    <view class="trade-side" :class="trade.side">
                        {{ trade.side === 'buy' ? '买入' : '卖出' }}
                    </view>
                </view>
                <view class="trade-detail">
                    <view class="detail-item">
                        <view class="label">数量</view>
                        <view class="value">{{ trade.quantity || 0 }}</view>
                    </view>
                    <view class="detail-item">
                        <view class="label">价格</view>
                        <view class="value">{{ (trade.price || 0).toFixed(2) }}</view>
                    </view>
                    <view class="detail-item">
                        <view class="label">盈亏</view>
                        <view class="value" :class="(trade.pnl || 0) >= 0 ? 'profit' : 'loss'">
                            {{ formatMoney(trade.pnl || 0) }}
                        </view>
                    </view>
                    <view class="detail-item">
                        <view class="label">时间</view>
                        <view class="value">{{ formatTime(trade.timestamp) }}</view>
                    </view>
                </view>
            </view>
        </view>

        <EmptyState
            v-else
            icon="list"
            title="暂无交易记录"
            hint="开始交易后将在此显示记录"
        />
    </view>
</template>

<script>
import api from '@/api'
import dayjs from 'dayjs'
import EmptyState from '@/components/EmptyState.vue'

export default {
    components: { EmptyState },
    data() {
        return {
            trades: []
        }
    },
    onLoad() {
        this.loadTrades()
    },
    methods: {
        formatMoney(val) {
            if (val === undefined || val === null) return '¥0'
            return `¥${val.toFixed(2)}`
        },
        formatTime(val) {
            if (!val) return '-'
            return dayjs(val).format('MM-DD HH:mm')
        },
        async loadTrades() {
            try {
                const data = await api.getTrades(50)
                this.trades = data || []
            } catch (error) {
                console.error('加载交易记录失败:', error)
                uni.showToast({ title: '加载失败', icon: 'none' })
            }
        }
    }
}
</script>

<style lang="scss" scoped>
.trades {
    padding: 20rpx;

    .trade-list {
        .trade-item {
            background: #fff;
            border-radius: 16rpx;
            padding: 20rpx;
            margin-bottom: 20rpx;
            box-shadow: 0 2rpx 8rpx rgba(0,0,0,0.05);

            .trade-header {
                display: flex;
                justify-content: space-between;
                align-items: center;
                margin-bottom: 15rpx;

                .trade-symbol {
                    font-size: 32rpx;
                    font-weight: bold;
                    display: flex;
                    align-items: center;
                    gap: 10rpx;
                }
                .trade-side {
                    font-size: 24rpx;
                    padding: 4rpx 16rpx;
                    border-radius: 8rpx;
                    &.buy {
                        background: #f5222d;
                        color: #fff;
                    }
                    &.sell {
                        background: #52c41a;
                        color: #fff;
                    }
                }
            }

            .trade-detail {
                display: flex;
                flex-wrap: wrap;
                gap: 20rpx;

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
        }
    }
}
</style>