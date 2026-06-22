<!-- File: src/uni_app/project/components/EmptyState.vue -->
<template>
    <view class="empty-state">
        <view class="empty-icon-wrapper">
            <uni-icons
                :type="icon"
                :size="iconSize"
                :color="iconColor"
            ></uni-icons>
        </view>
        <view class="empty-title">{{ title }}</view>
        <view class="empty-hint" v-if="hint">{{ hint }}</view>
        <view class="empty-action" v-if="actionText" @click="$emit('action')">
            <button class="empty-btn" type="default" size="mini">
                {{ actionText }}
            </button>
        </view>
    </view>
</template>

<script>
export default {
    name: 'EmptyState',
    props: {
        icon: {
            type: String,
            default: 'wallet'
        },
        title: {
            type: String,
            default: '暂无数据'
        },
        hint: {
            type: String,
            default: ''
        },
        actionText: {
            type: String,
            default: ''
        },
        iconSize: {
            type: Number,
            default: 60
        },
        iconColor: {
            type: String,
            default: '#d9d9d9'
        }
    }
}
</script>

<style lang="scss" scoped>
.empty-state {
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    padding: 120rpx 40rpx;

    .empty-icon-wrapper {
        margin-bottom: 30rpx;
    }

    .empty-title {
        font-size: 32rpx;
        font-weight: bold;
        color: #333;
        margin-bottom: 12rpx;
    }

    .empty-hint {
        font-size: 26rpx;
        color: #999;
        margin-bottom: 30rpx;
        text-align: center;
    }

    .empty-action {
        .empty-btn {
            background: #007AFF;
            color: #fff;
            font-size: 28rpx;
            padding: 16rpx 48rpx;
            border-radius: 8rpx;
            border: none;
        }
    }
}
</style>