<!-- File: src/uni_app/project/pages/login/index.vue -->
<template>
    <view class="login">
        <view class="login-header">
            <image class="logo-image" src="/static/images/logo.png" mode="aspectFit"></image>
            <view class="title">AgiQuant</view>
            <view class="subtitle">吉宽 · 量化交易系统</view>
        </view>

        <view class="login-form">
            <view class="form-group">
                <view class="input-wrapper">
                    <uni-icons type="person" size="20" color="#999"></uni-icons>
                    <input class="form-input" v-model="username" placeholder="请输入用户名" />
                </view>
            </view>
            <view class="form-group">
                <view class="input-wrapper">
                    <uni-icons type="locked" size="20" color="#999"></uni-icons>
                    <input class="form-input" v-model="password" type="password" placeholder="请输入密码" />
                </view>
            </view>
            <button class="login-btn" @click="handleLogin">登录</button>
        </view>
    </view>
</template>

<script>
import auth from '@/utils/auth'

export default {
    data() {
        return {
            username: '',
            password: ''
        }
    },
    methods: {
        async handleLogin() {
            if (!this.username || !this.password) {
                uni.showToast({ title: '请输入用户名和密码', icon: 'none' })
                return
            }

            uni.showLoading({ title: '登录中...' })
            try {
                const response = await uni.request({
                    url: 'http://localhost:8000/api/v1/auth/login',
                    method: 'POST',
                    data: {
                        username: this.username,
                        password: this.password
                    }
                })

                if (response.data && response.data.status === 'success') {
                    auth.setToken(response.data.token)
                    uni.showToast({ title: '登录成功' })
                    uni.reLaunch({ url: '/pages/index/index' })
                } else {
                    uni.showToast({ title: response.data?.message || '登录失败', icon: 'none' })
                }
            } catch (error) {
                console.error('登录失败:', error)
                uni.showToast({ title: '网络错误', icon: 'none' })
            } finally {
                uni.hideLoading()
            }
        }
    }
}
</script>

<style lang="scss" scoped>
.login {
    display: flex;
    flex-direction: column;
    height: 100vh;
    background: #fff;

    .login-header {
        flex: 1.5;
        display: flex;
        flex-direction: column;
        align-items: center;
        justify-content: center;

        .logo-image {
            width: 120rpx;
            height: 120rpx;
            margin-bottom: 20rpx;
        }
        .title {
            font-size: 48rpx;
            font-weight: bold;
            color: #007AFF;
        }
        .subtitle {
            font-size: 28rpx;
            color: #999;
            margin-top: 10rpx;
        }
    }

    .login-form {
        flex: 1;
        padding: 0 40rpx;

        .form-group {
            margin-bottom: 30rpx;

            .input-wrapper {
                display: flex;
                align-items: center;
                border: 1px solid #ddd;
                border-radius: 8rpx;
                padding: 0 20rpx;

                .form-input {
                    flex: 1;
                    height: 80rpx;
                    padding: 0 20rpx;
                    font-size: 28rpx;
                    border: none;
                }
            }
        }

        .login-btn {
            width: 100%;
            height: 80rpx;
            background: #007AFF;
            color: #fff;
            font-size: 32rpx;
            border-radius: 8rpx;
            border: none;
            display: flex;
            align-items: center;
            justify-content: center;
        }
    }
}
</style>