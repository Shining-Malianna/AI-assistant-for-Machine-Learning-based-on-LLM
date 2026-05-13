<template>
  <div class="home-page">
    <!-- 背景装饰 -->
    <div class="bg-decoration"></div>

    <!-- 登录注册卡片 -->
    <div class="auth-card card">
      <!-- 系统标题 -->
      <div class="auth-header">
        <div class="logo">🤖</div>
        <h1 class="system-title">机器学习课程管理系统</h1>
        <p class="system-sub">ML Course Management System</p>
      </div>

      <!-- Tab 切换 -->
      <div class="tab-bar">
        <button
          class="tab-btn"
          :class="{ active: activeTab === 'login' }"
          @click="activeTab = 'login'"
        >登录</button>
        <button
          class="tab-btn"
          :class="{ active: activeTab === 'register' }"
          @click="activeTab = 'register'"
        >注册</button>
      </div>

      <!-- 错误/成功提示 -->
      <div v-if="message" class="alert" :class="messageClass">{{ message }}</div>

      <!-- ── 登录表单 ─────────────────────────────────────────────────────── -->
      <form v-if="activeTab === 'login'" @submit.prevent="handleLogin" class="auth-form">
        <div class="form-group">
          <label class="form-label">用户ID</label>
          <input
            v-model="loginForm.user_id"
            class="form-input"
            placeholder="请输入用户ID"
            maxlength="10"
            required
          />
        </div>
        <div class="form-group">
          <label class="form-label">密码</label>
          <input
            v-model="loginForm.password"
            type="password"
            class="form-input"
            placeholder="请输入密码"
            required
          />
        </div>
        <button type="submit" class="btn btn-primary btn-lg w-full" :disabled="loading">
          {{ loading ? '登录中...' : '登录' }}
        </button>
        <p class="form-footer">还没有账号？<a href="#" @click.prevent="activeTab = 'register'">立即注册</a></p>
      </form>

      <!-- ── 注册表单 ─────────────────────────────────────────────────────── -->
      <form v-else @submit.prevent="handleRegister" class="auth-form">
        <!-- 用户类型选择 -->
        <div class="form-group">
          <label class="form-label">用户类型 <span class="required">*</span></label>
          <div class="type-selector">
            <label
              class="type-option"
              :class="{ active: registerForm.user_type === 'stu' }"
            >
              <input type="radio" v-model="registerForm.user_type" value="stu" />
              <span>👨‍🎓 学生</span>
            </label>
            <label
              class="type-option"
              :class="{ active: registerForm.user_type === 'teacher' }"
            >
              <input type="radio" v-model="registerForm.user_type" value="teacher" />
              <span>👨‍🏫 教师</span>
            </label>
          </div>
        </div>

        <!-- 用户ID -->
        <div class="form-group">
          <label class="form-label">
            用户ID
            <span class="hint">
              {{ registerForm.user_type === 'stu' ? '（学生：7位）' : registerForm.user_type === 'teacher' ? '（教师：10位）' : '（请先选择用户类型）' }}
            </span>
          </label>
          <input
            v-model="registerForm.user_id"
            class="form-input"
            :placeholder="idPlaceholder"
            :maxlength="registerForm.user_type === 'stu' ? 7 : 10"
            required
          />
        </div>

        <!-- 用户名 -->
        <div class="form-group">
          <label class="form-label">用户名 <span class="hint">（最多20个字符）</span></label>
          <input
            v-model="registerForm.name"
            class="form-input"
            placeholder="请输入用户名"
            maxlength="20"
            required
          />
        </div>

        <!-- 密码 -->
        <div class="form-group">
          <label class="form-label">密码 <span class="hint">（8~16位）</span></label>
          <input
            v-model="registerForm.password"
            type="password"
            class="form-input"
            placeholder="请输入密码（8~16位）"
            minlength="8"
            maxlength="16"
            required
          />
        </div>

        <!-- 确认密码 -->
        <div class="form-group">
          <label class="form-label">确认密码</label>
          <input
            v-model="registerForm.confirm_password"
            type="password"
            class="form-input"
            placeholder="请再次输入密码"
            required
          />
        </div>

        <!-- 图形验证码 -->
        <div class="form-group">
          <label class="form-label">验证码</label>
          <CaptchaInput
            ref="captchaRef"
            v-model="registerForm.captcha"
          />
        </div>

        <button type="submit" class="btn btn-primary btn-lg w-full" :disabled="loading">
          {{ loading ? '注册中...' : '立即注册' }}
        </button>
        <p class="form-footer">已有账号？<a href="#" @click.prevent="activeTab = 'login'">立即登录</a></p>
      </form>
    </div>
  </div>
</template>

<script setup>
import { ref, computed } from 'vue'
import { useRouter } from 'vue-router'
import { useAuthStore } from '@/store/auth.js'
import { login, register } from '@/api/auth.js'
import CaptchaInput from '@/components/CaptchaInput.vue'

const router = useRouter()
const auth = useAuthStore()

const activeTab = ref('login')
const loading = ref(false)
const message = ref('')
const messageType = ref('error')  // 'error' | 'success'
const captchaRef = ref(null)

const messageClass = computed(() =>
  messageType.value === 'success' ? 'alert-success' : 'alert-error'
)

const loginForm = ref({ user_id: '', password: '' })
const registerForm = ref({
  user_type: '',
  user_id: '',
  name: '',
  password: '',
  confirm_password: '',
  captcha: '',
})

const idPlaceholder = computed(() => {
  if (registerForm.value.user_type === 'stu') return '请输入7位学生ID'
  if (registerForm.value.user_type === 'teacher') return '请输入10位教师ID'
  return '请先选择用户类型'
})

function showMessage(msg, type = 'error') {
  message.value = msg
  messageType.value = type
  setTimeout(() => { message.value = '' }, 4000)
}

// ── 登录处理 ──────────────────────────────────────────────────────────────────
async function handleLogin() {
  loading.value = true
  try {
    const res = await login(loginForm.value)
    auth.login(res.token, res.user)
    // 根据角色跳转
    if (res.user.user_type === 'stu') router.push({ name: 'student-home' })
    else router.push({ name: 'teacher-home' })
  } catch (err) {
    showMessage(err?.message || '登录失败，请检查用户ID和密码')
  } finally {
    loading.value = false
  }
}

// ── 注册处理 ──────────────────────────────────────────────────────────────────
async function handleRegister() {
  const form = registerForm.value

  // 前端校验
  if (!form.user_type) return showMessage('请选择用户类型')

  const expectedLen = form.user_type === 'stu' ? 7 : 10
  if (form.user_id.length !== expectedLen)
    return showMessage(`${form.user_type === 'stu' ? '学生' : '教师'}ID必须为${expectedLen}位`)

  if (!form.name.trim()) return showMessage('请输入用户名')
  if (form.name.length > 20) return showMessage('用户名不超过20个字符')

  if (form.password.length < 8 || form.password.length > 16)
    return showMessage('密码长度必须为8~16位')

  if (form.password !== form.confirm_password)
    return showMessage('两次输入的密码不一致')

  // 验证码校验
  if (!captchaRef.value?.validate(form.captcha)) {
    captchaRef.value?.refresh()
    return showMessage('验证码错误，已刷新')
  }

  loading.value = true
  try {
    await register({
      user_id: form.user_id,
      name: form.name,
      password: form.password,
      user_type: form.user_type,
    })
    showMessage('注册成功！请登录', 'success')
    // 清空表单，切换到登录
    Object.assign(form, { user_type: '', user_id: '', name: '', password: '', confirm_password: '', captcha: '' })
    activeTab.value = 'login'
  } catch (err) {
    showMessage(err?.message || '注册失败')
    captchaRef.value?.refresh()
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
.home-page {
  min-height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 20px;
  position: relative;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
}
.bg-decoration {
  position: absolute;
  inset: 0;
  background: url("data:image/svg+xml,%3Csvg width='60' height='60' viewBox='0 0 60 60' xmlns='http://www.w3.org/2000/svg'%3E%3Cg fill='none' fill-rule='evenodd'%3E%3Cg fill='%23ffffff' fill-opacity='0.05'%3E%3Ccircle cx='30' cy='30' r='4'/%3E%3C/g%3E%3C/g%3E%3C/svg%3E");
}
.auth-card {
  position: relative;
  width: 100%;
  max-width: 440px;
  padding: 36px;
  border-radius: 20px;
  box-shadow: 0 25px 50px -12px rgb(0 0 0 / 0.4);
}
.auth-header { text-align: center; margin-bottom: 28px; }
.logo { font-size: 48px; margin-bottom: 10px; }
.system-title { font-size: 20px; font-weight: 700; color: var(--gray-900); }
.system-sub { font-size: 13px; color: var(--gray-600); margin-top: 4px; }

.tab-bar {
  display: flex;
  background: var(--gray-100);
  border-radius: 10px;
  padding: 4px;
  margin-bottom: 24px;
}
.tab-btn {
  flex: 1;
  padding: 8px;
  border: none;
  border-radius: 8px;
  font-size: 15px;
  font-weight: 500;
  cursor: pointer;
  background: transparent;
  color: var(--gray-600);
  transition: all 0.2s;
}
.tab-btn.active {
  background: white;
  color: var(--primary);
  box-shadow: var(--shadow);
}

.auth-form { display: flex; flex-direction: column; }

.type-selector {
  display: flex;
  gap: 12px;
}
.type-option {
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
  padding: 10px;
  border: 2px solid var(--gray-200);
  border-radius: var(--radius-sm);
  cursor: pointer;
  font-size: 15px;
  font-weight: 500;
  transition: all 0.2s;
}
.type-option input { display: none; }
.type-option.active {
  border-color: var(--primary);
  background: #ede9fe;
  color: var(--primary);
}
.type-option:not(.active):hover { border-color: var(--gray-300); background: var(--gray-50); }

.hint { font-size: 12px; color: var(--gray-600); font-weight: 400; }
.required { color: var(--danger); }

.w-full { width: 100%; }

.form-footer {
  text-align: center;
  font-size: 13px;
  color: var(--gray-600);
  margin-top: 16px;
}
</style>
