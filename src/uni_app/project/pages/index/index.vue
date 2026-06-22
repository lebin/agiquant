<!-- File: src/uni_app/project/pages/index/index.vue -->
<template>
    <view class="dashboard">
        <view class="header">
            <view class="greeting">
                <uni-icons type="person" size="20" color="#007AFF"></uni-icons>
                <text>你好，{{ username }}</text>
            </view>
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
            <view class="chart-title">
                <uni-icons type="chart" size="18" color="#333"></uni-icons>
                <text>权益曲线</text>
            </view>
            <view class="chart-container">
                <canvas canvas-id="equityChart" id="equity-chart" style="width:100%;height:400rpx;"></canvas>
            </view>
        </view>
    </view>
</template>

<script>
import dayjs from 'dayjs'
import api from '@/api'

export default {
    data() {
        return {
            username: '用户',
            totalEquity: 0,
            unrealizedPnl: 0,
            positionsCount: 0,
            equityChange: 0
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
                this.totalEquity = summary.total_equity || 0
                this.unrealizedPnl = summary.unrealized_pnl || 0
                this.positionsCount = summary.positions_count || 0
                this.equityChange = summary.total_return || 0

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

            const ctx = uni.createCanvasContext('equityChart', this)
            const width = 375
            const height = 400
            const padding = { top: 20, bottom: 30, left: 40, right: 20 }
            const chartWidth = width - padding.left - padding.right
            const chartHeight = height - padding.top - padding.bottom

            const values = data.values
            const maxVal = Math.max(...values) * 1.1
            const minVal = Math.min(...values) * 0.9
            const range = maxVal - minVal || 1

            ctx.clearRect(0, 0, width, height)

            // 网格线
            ctx.setStrokeStyle('#e8e8e8')
            ctx.setLineWidth(0.5)
            for (let i = 0; i < 4; i++) {
                const y = padding.top + (chartHeight / 4) * i
                ctx.beginPath()
                ctx.moveTo(padding.left, y)
                ctx.lineTo(width - padding.right, y)
                ctx.stroke()
            }

            // 权益曲线
            ctx.setStrokeStyle('#007AFF')
            ctx.setLineWidth(2)
            ctx.beginPath()
            values.forEach((val, index) => {
                const x = padding.left + (chartWidth / (values.length - 1)) * index
                const y = padding.top + chartHeight - ((val - minVal) / range) * chartHeight
                if (index === 0) {
                    ctx.moveTo(x, y)
                } else {
                    ctx.lineTo(x, y)
                }
            })
            ctx.stroke()

            // 填充区域
            const lastX = padding.left + chartWidth
            ctx.setFillStyle('rgba(0, 122, 255, 0.1)')
            ctx.beginPath()
            ctx.moveTo(padding.left, padding.top + chartHeight)
            values.forEach((val, index) => {
                const x = padding.left + (chartWidth / (values.length - 1)) * index
                const y = padding.top + chartHeight - ((val - minVal) / range) * chartHeight
                ctx.lineTo(x, y)
            })
            ctx.lineTo(lastX, padding.top + chartHeight)
            ctx.closePath()
            ctx.fill()

            // X轴标签
            ctx.setFillStyle('#999')
            ctx.setFontSize(10)
            const step = Math.max(1, Math.floor(values.length / 6))
            values.forEach((val, index) => {
                if (index % step === 0 || index === values.length - 1) {
                    const x = padding.left + (chartWidth / (values.length - 1)) * index
                    const label = data.dates[index] || ''
                    ctx.fillText(label.substring(5), x - 15, height - 5)
                }
            })

            ctx.draw()
        }
    }
}
</script>

<style lang="scss" scoped>
.dashboard {
    padding: 20rpx;

    .header {
        display: flex;
        justify-content: space-between;
        padding: 20rpx 0;

        .greeting {
            font-size: 32rpx;
            font-weight: bold;
            display: flex;
            align-items: center;
            gap: 10rpx;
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
            display: flex;
            align-items: center;
            gap: 10rpx;
        }
        .chart-container {
            height: 400rpx;
        }
    }
}
</style>