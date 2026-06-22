<!-- File: src/uni_app/project/pages/positions/index.vue -->
<template>
    <view class="positions">
        <view class="position-list" v-if="hasPositions">
            <view class="position-item" v-for="(pos, symbol) in positions" :key="symbol">
                <view class="position-info">
                    <view class="symbol">
                        <uni-icons type="wallet" size="18" color="#007AFF"></uni-icons>
                        <text>{{ symbol }}</text>
                    </view>
                    <view class="direction" :class="pos.direction || 'long'">
                        {{ (pos.direction || 'long') === 'long' ? '多头' : '空头' }}
                    </view>
                </view>
                <view class="position-detail">
                    <view class="detail-item">
                        <view class="label">数量</view>
                        <view class="value">{{ pos.qty || 0 }}</view>
                    </view>
                    <view class="detail-item">
                        <view class="label">成本价</view>
                        <view class="value">{{ (pos.avg_price || 0).toFixed(2) }}</view>
                    </view>
                    <view class="detail-item">
                        <view class="label">当前价</view>
                        <view class="value">{{ (pos.current_price || 0).toFixed(2) }}</view>
                    </view>
                    <view class="detail-item">
                        <view class="label">浮动盈亏</view>
                        <view class="value" :class="(pos.unrealized_pnl || 0) >= 0 ? 'profit' : 'loss'">
                            {{ formatMoney(pos.unrealized_pnl || 0) }}
                        </view>
                    </view>
                </view>
                <view class="position-actions">
                    <button class="btn-close" @click="closePosition(symbol)">
                        <uni-icons type="close" size="16" color="#fff"></uni-icons>
                        <text>平仓</text>
                    </button>
                </view>
            </view>
        </view>

        <EmptyState
            v-else
            icon="wallet"
            title="暂无持仓"
            hint="去交易页面开启您的第一笔交易"
            actionText="去交易"
            @action="goToTrades"
        />
    </view>
</template>

<script>
import api from '@/api'
import EmptyState from '@/components/EmptyState.vue'

export default {
    components: { EmptyState },
    data() {
        return {
            positions: {}
        }
    },
    computed: {
        hasPositions() {
            return Object.keys(this.positions).length > 0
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
                this.positions = data || {}
            } catch (error) {
                console.error('加载持仓失败:', error)
                uni.showToast({ title: '加载失败', icon: 'none' })
            }
        },
        goToTrades() {
            uni.switchTab({ url: '/pages/trades/index' })
        },
        async closePosition(symbol) {
            uni.showModal({
                title: '确认',
                content: `确定要平仓 ${symbol} 吗？`,
                success: async (res) => {
                    if (res.confirm) {
                        uni.showLoading({ title: '平仓中...' })
                        try {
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

<style lang="scss" scoped>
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
                    display: flex;
                    align-items: center;
                    gap: 10rpx;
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
                    display: flex;
                    align-items: center;
                    gap: 8rpx;
                }
            }
        }
    }
}
</style>