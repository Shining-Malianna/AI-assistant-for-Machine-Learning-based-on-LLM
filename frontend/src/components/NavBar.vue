<template>
  <!-- 顶部导航栏 -->
  <nav class="navbar">
    <div class="navbar-inner">
      <!-- 左侧：Logo + 系统名称 -->
      <div class="navbar-brand">
        <span class="brand-icon">🤖</span>
        <span class="brand-text">ML 课程管理系统</span>
      </div>

      <!-- 右侧：用户信息 + 退出按钮 -->
      <div class="navbar-right">
        <span class="user-badge" :class="auth.isTeacher ? 'teacher' : 'student'">
          {{ auth.isTeacher ? '👨‍🏫 教师' : '👨‍🎓 学生' }}
        </span>
        <span class="user-name">{{ auth.displayName }}</span>
        <button class="btn btn-outline btn-sm logout-btn" @click="handleLogout">
          退出登录
        </button>
      </div>
    </div>
  </nav>
</template>

<script setup>
import { useRouter } from 'vue-router'
import { useAuthStore } from '@/store/auth.js'
import { logout } from '@/api/auth.js'

const router = useRouter()
const auth = useAuthStore()

async function handleLogout() {
  try {
    await logout()  // 通知后端（可选）
  } catch {
    // 即使后端请求失败，也继续本地退出
  }
  auth.logout()
  router.push({ name: 'home' })
}
</script>

<style scoped>
.navbar {
  background: white;
  border-bottom: 1px solid var(--gray-200);
  position: sticky;
  top: 0;
  z-index: 100;
  box-shadow: 0 1px 3px rgb(0 0 0 / 0.08);
}
.navbar-inner {
  max-width: 1200px;
  margin: 0 auto;
  padding: 0 16px;
  height: 60px;
  display: flex;
  align-items: center;
  justify-content: space-between;
}
.navbar-brand {
  display: flex;
  align-items: center;
  gap: 8px;
  cursor: pointer;
}
.brand-icon { font-size: 22px; }
.brand-text {
  font-size: 17px;
  font-weight: 700;
  color: var(--primary);
}
.navbar-right {
  display: flex;
  align-items: center;
  gap: 12px;
}
.user-badge {
  font-size: 12px;
  font-weight: 600;
  padding: 3px 10px;
  border-radius: 20px;
}
.user-badge.student {
  background: #ede9fe;
  color: #6d28d9;
}
.user-badge.teacher {
  background: #dcfce7;
  color: #15803d;
}
.user-name {
  font-size: 14px;
  font-weight: 500;
  color: var(--gray-700);
}
.logout-btn {
  font-size: 13px !important;
}
</style>
