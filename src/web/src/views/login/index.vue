<!--
  文件名: index.vue
  相对路径: src/web/src/views/login/index.vue
  功能: 登录页面，JWT认证+验证码（美化版）
  开源协议: AGPL-3.0
  版权与作者: Copyright (c) 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
  创建日期: 2026-06-27
-->
<template>
  <div class="login-page">
    <div class="login-container">
      <div class="login-card">
        <!-- Logo区域 -->
        <div class="login-header">
          <img src="@/assets/logo/logo.png" alt="AgiQuant" class="login-logo" />
          <h1 class="login-title">AgiQuant</h1>
          <p class="login-subtitle">AI量化交易管理平台</p>
        </div>

        <!-- 登录表单 -->
        <el-form ref="formRef" :model="form" :rules="rules" @submit.prevent="handleLogin" class="login-form">
          <el-form-item prop="username">
            <el-input
              v-model="form.username"
              placeholder="请输入用户名"
              prefix-icon="User"
              size="large"
              clearable
            />
          </el-form-item>

          <el-form-item prop="password">
            <el-input
              v-model="form.password"
              type="password"
              placeholder="请输入密码"
              prefix-icon="Lock"
              size="large"
              show-password
              @keyup.enter="handleLogin"
            />
          </el-form-item>

          <el-form-item prop="captchaCode">
            <div class="captcha-row">
              <el-input
                v-model="form.captchaCode"
                placeholder="验证码"
                prefix-icon="Key"
                size="large"
                clearable
                @keyup.enter="handleLogin"
              />
              <div class="captcha-box" @click="refreshCaptcha" title="点击刷新验证码">
                <div v-if="loadingCaptcha" class="captcha-loading">
                  <span class="loading-spinner"></span>
                </div>
                <div v-else v-html="captchaImage" class="captcha-img"></div>
              </div>
            </div>
          </el-form-item>

          <el-button
            type="primary"
            :loading="loading"
            @click="handleLogin"
            size="large"
            class="login-btn"
          >
            {{ loading ? '登录中...' : '登 录' }}
          </el-button>
        </el-form>

        <!-- 底部信息 -->
        <div class="login-footer">
          <span>默认账号: admin / admin123</span>
        </div>
      </div>

      <!-- 版权信息 -->
      <div class="copyright">
        © 2026 AgiQuant · 基于江恩理论的AI量化交易系统
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { useAuthStore } from '../../stores/auth'
import { getCaptcha } from '../../api/auth'
import { ElMessage } from 'element-plus'

const router = useRouter()
const auth = useAuthStore()
const formRef = ref()
const loading = ref(false)
const loadingCaptcha = ref(false)
const captchaUuid = ref('')
const captchaImage = ref('')

const form = reactive({
  username: '',
  password: '',
  captchaCode: ''
})

const rules = {
  username: [{ required: true, message: '请输入用户名', trigger: 'blur' }],
  password: [{ required: true, message: '请输入密码', trigger: 'blur' }],
  captchaCode: [{ required: true, message: '请输入验证码', trigger: 'blur' }]
}

const refreshCaptcha = async () => {
  loadingCaptcha.value = true
  try {
    const res = await getCaptcha()
    captchaUuid.value = res.data.uuid
    captchaImage.value = res.data.image
  } catch (e) {
    console.error('获取验证码失败:', e)
  } finally {
    loadingCaptcha.value = false
  }
}

const handleLogin = async () => {
  await formRef.value.validate()
  loading.value = true
  try {
    await auth.login({
      username: form.username,
      password: form.password,
      captcha_uuid: captchaUuid.value,
      captcha_code: form.captchaCode,
    })
    ElMessage.success('登录成功')
    router.push('/dashboard')
  } catch (e) {
    ElMessage.error(e?.response?.data?.detail || e?.message || '登录失败')
    refreshCaptcha()
    form.captchaCode = ''
  } finally {
    loading.value = false
  }
}

onMounted(() => {
  refreshCaptcha()
})
</script>

<style scoped>
.login-page {
  min-height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  position: relative;
  overflow: hidden;
}

/* 背景装饰 */
.login-page::before {
  content: '';
  position: absolute;
  width: 600px;
  height: 600px;
  background: rgba(255,255,255,0.05);
  border-radius: 50%;
  top: -200px;
  right: -200px;
}
.login-page::after {
  content: '';
  position: absolute;
  width: 400px;
  height: 400px;
  background: rgba(255,255,255,0.05);
  border-radius: 50%;
  bottom: -100px;
  left: -100px;
}

.login-container {
  display: flex;
  flex-direction: column;
  align-items: center;
  z-index: 1;
}

/* 登录卡片 */
.login-card {
  width: 420px;
  padding: 48px 40px 36px;
  background: #fff;
  border-radius: 16px;
  box-shadow: 0 20px 60px rgba(0,0,0,0.3);
}

/* Logo区域 */
.login-header {
  text-align: center;
  margin-bottom: 36px;
}
.login-logo {
  font-size: 48px;
  margin-bottom: 12px;
}
.login-title {
  font-size: 28px;
  font-weight: 700;
  color: #303133;
  margin: 0 0 8px;
}
.login-subtitle {
  font-size: 14px;
  color: #909399;
  margin: 0;
}

/* 表单样式 */
.login-form {
  margin-bottom: 20px;
}
.login-form :deep(.el-input__wrapper) {
  border-radius: 8px;
}
.login-form :deep(.el-form-item) {
  margin-bottom: 22px;
}

/* 验证码行 */
.captcha-row {
  display: flex;
  gap: 12px;
  width: 100%;
}
.captcha-row .el-input {
  flex: 1;
}
.captcha-box {
  width: 130px;
  height: 40px;
  border: 1px solid #dcdfe6;
  border-radius: 8px;
  cursor: pointer;
  overflow: hidden;
  display: flex;
  align-items: center;
  justify-content: center;
  background: #f5f7fa;
  transition: border-color 0.2s;
  flex-shrink: 0;
}
.captcha-box:hover {
  border-color: #409EFF;
}
.captcha-img {
  width: 100%;
  height: 100%;
  display: flex;
  align-items: center;
  justify-content: center;
}
.captcha-img :deep(svg) {
  width: 100%;
  height: 100%;
}
.captcha-loading {
  display: flex;
  align-items: center;
  justify-content: center;
}

/* 登录按钮 */
.login-btn {
  width: 100%;
  height: 44px;
  font-size: 16px;
  border-radius: 8px;
  margin-top: 8px;
}

/* 底部信息 */
.login-footer {
  text-align: center;
  font-size: 12px;
  color: #c0c4cc;
}

/* 版权信息 */
.copyright {
  margin-top: 24px;
  font-size: 12px;
  color: rgba(255,255,255,0.6);
}
</style>
