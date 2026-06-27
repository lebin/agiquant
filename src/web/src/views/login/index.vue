<!--
  文件名: index.vue
  相对路径: src/web/src/views/login/index.vue
  功能: 登录页面，JWT认证+验证码
  开源协议: AGPL-3.0
  版权与作者: Copyright (c) 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
  创建日期: 2026-06-27
-->
<template>
  <div class="login-container">
    <div class="login-box">
      <h2>AgiQuant 量化交易系统</h2>
      <el-form ref="formRef" :model="form" :rules="rules" @submit.prevent="handleLogin">
        <el-form-item prop="username">
          <el-input v-model="form.username" placeholder="用户名" prefix-icon="User" size="large" />
        </el-form-item>
        <el-form-item prop="password">
          <el-input v-model="form.password" type="password" placeholder="密码" prefix-icon="Lock" size="large" show-password />
        </el-form-item>
        <el-form-item prop="captchaCode">
          <div class="captcha-row">
            <el-input v-model="form.captchaCode" placeholder="验证码" prefix-icon="Key" size="large" style="flex: 1" />
            <div class="captcha-img" @click="refreshCaptcha" v-html="captchaImage" title="点击刷新验证码"></div>
          </div>
        </el-form-item>
        <el-button type="primary" :loading="loading" @click="handleLogin" size="large" style="width: 100%">登 录</el-button>
      </el-form>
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
const captchaUuid = ref('')
const captchaImage = ref('')
const form = reactive({ username: '', password: '', captchaCode: '' })
const rules = {
  username: [{ required: true, message: '请输入用户名', trigger: 'blur' }],
  password: [{ required: true, message: '请输入密码', trigger: 'blur' }],
  captchaCode: [{ required: true, message: '请输入验证码', trigger: 'blur' }],
}

const refreshCaptcha = async () => {
  try {
    const res = await getCaptcha()
    captchaUuid.value = res.data.uuid
    captchaImage.value = res.data.image
  } catch (e) {
    console.error('获取验证码失败:', e)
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
.login-container { display: flex; justify-content: center; align-items: center; height: 100vh; background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); }
.login-box { width: 400px; padding: 40px; background: #fff; border-radius: 12px; box-shadow: 0 20px 60px rgba(0,0,0,0.3); }
.login-box h2 { text-align: center; margin-bottom: 30px; color: #303133; }
.captcha-row { display: flex; gap: 10px; width: 100%; }
.captcha-img { cursor: pointer; border: 1px solid #dcdfe6; border-radius: 4px; overflow: hidden; height: 40px; min-width: 120px; display: flex; align-items: center; justify-content: center; background: #f5f7fa; }
.captcha-img:hover { border-color: #409EFF; }
.captcha-img :deep(svg) { height: 100%; width: 100%; }
</style>
