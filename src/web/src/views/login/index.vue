<!-- File: src/web/src/views/login/index.vue -->

<template>
  <div class="login-container">
    <div class="login-box">
      <div class="login-header">
        <img src="@/assets/images/logo.svg" alt="AgiQuant" class="logo" />
        <h1>AgiQuant</h1>
        <p class="subtitle">量化交易管理后台</p>
      </div>

      <el-form
        ref="loginFormRef"
        :model="loginForm"
        :rules="loginRules"
        class="login-form"
        @keyup.enter="handleLogin"
      >
        <el-form-item prop="username">
          <el-input
            v-model="loginForm.username"
            placeholder="用户名"
            prefix-icon="User"
            size="large"
            clearable
          />
        </el-form-item>

        <el-form-item prop="password">
          <el-input
            v-model="loginForm.password"
            type="password"
            placeholder="密码"
            prefix-icon="Lock"
            size="large"
            show-password
          />
        </el-form-item>

        <el-form-item v-if="captchaEnabled" prop="code">
          <el-row :gutter="10">
            <el-col :span="16">
              <el-input
                v-model="loginForm.code"
                placeholder="验证码"
                prefix-icon="Key"
                size="large"
                clearable
              />
            </el-col>
            <el-col :span="8">
              <div class="captcha-img" @click="getCaptcha">
                <img v-if="captchaUrl" :src="captchaUrl" alt="验证码" />
                <span v-else>点击获取</span>
              </div>
            </el-col>
          </el-row>
        </el-form-item>

        <el-form-item>
          <el-checkbox v-model="loginForm.rememberMe">记住我</el-checkbox>
        </el-form-item>

        <el-form-item>
          <el-button
            type="primary"
            size="large"
            :loading="loading"
            class="login-btn"
            @click="handleLogin"
          >
            {{ loading ? '登录中...' : '登 录' }}
          </el-button>
        </el-form-item>

        <div class="login-tips">
          <p>默认账号: admin / 123456</p>
          <p>首次使用请先修改密码</p>
        </div>
      </el-form>
    </div>

    <div class="login-footer">
      <p>© 2026 AgiQuant. All rights reserved.</p>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, type FormInstance, type FormRules } from 'element-plus'
import { login, getCodeImg } from '@/api/auth'
import { useUserStore } from '@/store/modules/user'

const router = useRouter()
const userStore = useUserStore()

// 表单引用
const loginFormRef = ref<FormInstance>()

// 登录表单
const loginForm = reactive({
  username: '',
  password: '',
  code: '',
  uuid: '',
  rememberMe: false
})

// 表单验证规则
const loginRules: FormRules = {
  username: [
    { required: true, message: '请输入用户名', trigger: 'blur' }
  ],
  password: [
    { required: true, message: '请输入密码', trigger: 'blur' },
    { min: 6, message: '密码长度不能少于6位', trigger: 'blur' }
  ],
  code: [
    { required: true, message: '请输入验证码', trigger: 'blur' }
  ]
}

// 状态
const loading = ref(false)
const captchaEnabled = ref(true)
const captchaUrl = ref('')

// 获取验证码
const getCaptcha = async () => {
  try {
    const res = await getCodeImg()
    captchaUrl.value = res.data?.img || ''
    loginForm.uuid = res.data?.uuid || ''
  } catch (error) {
    console.error('获取验证码失败', error)
    // 如果后端没有实现验证码，可以禁用
    captchaEnabled.value = false
  }
}

// 登录处理
const handleLogin = async () => {
  if (!loginFormRef.value) return

  await loginFormRef.value.validate(async (valid) => {
    if (!valid) return

    loading.value = true
    try {
      const res = await login({
        username: loginForm.username,
        password: loginForm.password,
        code: loginForm.code,
        uuid: loginForm.uuid
      })

      // 保存Token和用户信息
      userStore.setToken(res.token)
      userStore.setUserInfo(res.user_info)

      // 如果选择记住我，保存到localStorage
      if (loginForm.rememberMe) {
        localStorage.setItem('username', loginForm.username)
      } else {
        localStorage.removeItem('username')
      }

      ElMessage.success('登录成功')
      
      // 跳转到首页
      router.push('/')
    } catch (error: any) {
      ElMessage.error(error.message || '登录失败，请检查用户名和密码')
      // 刷新验证码
      if (captchaEnabled.value) {
        getCaptcha()
      }
    } finally {
      loading.value = false
    }
  })
}

onMounted(() => {
  // 从localStorage恢复用户名
  const savedUsername = localStorage.getItem('username')
  if (savedUsername) {
    loginForm.username = savedUsername
    loginForm.rememberMe = true
  }
  
  // 获取验证码
  getCaptcha()
})
</script>

<style scoped lang="scss">
.login-container {
  min-height: 100vh;
  display: flex;
  flex-direction: column;
  justify-content: center;
  align-items: center;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  padding: 20px;
}

.login-box {
  width: 100%;
  max-width: 420px;
  background: white;
  border-radius: 12px;
  box-shadow: 0 10px 40px rgba(0, 0, 0, 0.1);
  padding: 40px;
  animation: slideUp 0.5s ease-out;
}

@keyframes slideUp {
  from {
    opacity: 0;
    transform: translateY(30px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}

.login-header {
  text-align: center;
  margin-bottom: 30px;

  .logo {
    width: 80px;
    height: 80px;
    margin-bottom: 15px;
  }

  h1 {
    font-size: 28px;
    color: #303133;
    margin: 0 0 8px 0;
    font-weight: 600;
  }

  .subtitle {
    font-size: 14px;
    color: #909399;
    margin: 0;
  }
}

.login-form {
  .el-form-item {
    margin-bottom: 20px;
  }

  .captcha-img {
    height: 40px;
    border: 1px solid #dcdfe6;
    border-radius: 4px;
    overflow: hidden;
    cursor: pointer;
    display: flex;
    align-items: center;
    justify-content: center;
    background: #f5f7fa;
    
    img {
      width: 100%;
      height: 100%;
      object-fit: cover;
    }
    
    span {
      font-size: 12px;
      color: #909399;
    }

    &:hover {
      border-color: #409EFF;
    }
  }

  .login-btn {
    width: 100%;
    height: 44px;
    font-size: 16px;
    font-weight: 500;
  }

  .login-tips {
    margin-top: 15px;
    padding: 12px;
    background: #f4f4f5;
    border-radius: 4px;
    
    p {
      margin: 4px 0;
      font-size: 12px;
      color: #909399;
      text-align: center;
    }
  }
}

.login-footer {
  margin-top: 30px;
  text-align: center;
  
  p {
    color: rgba(255, 255, 255, 0.8);
    font-size: 14px;
  }
}

// 移动端适配
@media (max-width: 768px) {
  .login-box {
    padding: 30px 20px;
  }

  .login-header {
    .logo {
      width: 60px;
      height: 60px;
    }

    h1 {
      font-size: 24px;
    }
  }
}
</style>
