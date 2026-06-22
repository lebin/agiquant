<!-- File: src/uni_app/project/pages/strategy/index.vue -->
<template>
    <view class="strategy">
        <view class="strategy-list" v-if="hasStrategies">
            <view class="strategy-item" v-for="(info, id) in strategies" :key="id">
                <view class="strategy-header">
                    <view class="strategy-id">
                        <uni-icons type="gear" size="18" color="#007AFF"></uni-icons>
                        <text>{{ id }}</text>
                    </view>
                    <view class="strategy-status" :class="info.status || 'stopped'">
                        {{ (info.status || 'stopped') === 'running' ? '运行中' : '已停止' }}
                    </view>
                </view>
                <view class="strategy-info">
                    <view class="info-item">
                        <view class="label">品种</view>
                        <view class="value">{{ info.symbol || '-' }}</view>
                    </view>
                    <view class="info-item">
                        <view class="label">模式</view>
                        <view class="value">{{ info.mode === 'sim' ? '模拟' : '实盘' }}</view>
                    </view>
                    <view class="info-item">
                        <view class="label">持仓数</view>
                        <view class="value">{{ info.positions_count || 0 }}</view>
                    </view>
                </view>
                <view class="strategy-actions">
                    <button class="btn-start" v-if="info.status !== 'running'" @click="startStrategy(id)">
                        <uni-icons type="play" size="16" color="#fff"></uni-icons>
                        <text>启动</text>
                    </button>
                    <button class="btn-stop" v-if="info.status === 'running'" @click="stopStrategy(id)">
                        <uni-icons type="stop" size="16" color="#fff"></uni-icons>
                        <text>停止</text>
                    </button>
                </view>
            </view>
        </view>

        <EmptyState
            v-else
            icon="gear"
            title="暂无策略"
            hint="请在 Web 控制台配置策略"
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
            strategies: {}
        }
    },
    computed: {
        hasStrategies() {
            return Object.keys(this.strategies).length > 0
        }
    },
    onLoad() {
        this.loadStrategies()
    },
    methods: {
        async loadStrategies() {
            try {
                const data = await api.getStrategies()
                this.strategies = data || {}
            } catch (error) {
                console.error('加载策略失败:', error)
                uni.showToast({ title: '加载失败', icon: 'none' })
            }
        },
        async startStrategy(id) {
            try {
                await api.startStrategy(id)
                uni.showToast({ title: '策略已启动' })
                this.loadStrategies()
            } catch (error) {
                uni.showToast({ title: '启动失败', icon: 'none' })
            }
        },
        async stopStrategy(id) {
            try {
                await api.stopStrategy(id)
                uni.showToast({ title: '策略已停止' })
                this.loadStrategies()
            } catch (error) {
                uni.showToast({ title: '停止失败', icon: 'none' })
            }
        }
    }
}
</script>

<style lang="scss" scoped>
.strategy {
    padding: 20rpx;

    .strategy-list {
        .strategy-item {
            background: #fff;
            border-radius: 16rpx;
            padding: 20rpx;
            margin-bottom: 20rpx;
            box-shadow: 0 2rpx 8rpx rgba(0,0,0,0.05);

            .strategy-header {
                display: flex;
                justify-content: space-between;
                align-items: center;
                margin-bottom: 15rpx;

                .strategy-id {
                    font-size: 32rpx;
                    font-weight: bold;
                    display: flex;
                    align-items: center;
                    gap: 10rpx;
                }
                .strategy-status {
                    font-size: 24rpx;
                    padding: 4rpx 16rpx;
                    border-radius: 8rpx;
                    &.running {
                        background: #52c41a;
                        color: #fff;
                    }
                    &.stopped {
                        background: #d9d9d9;
                        color: #666;
                    }
                }
            }

            .strategy-info {
                display: flex;
                gap: 30rpx;
                margin-bottom: 15rpx;

                .info-item {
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

            .strategy-actions {
                display: flex;
                justify-content: flex-end;
                gap: 20rpx;

                .btn-start {
                    background: #52c41a;
                    color: #fff;
                    font-size: 24rpx;
                    padding: 8rpx 32rpx;
                    border-radius: 8rpx;
                    border: none;
                    display: flex;
                    align-items: center;
                    gap: 8rpx;
                }
                .btn-stop {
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