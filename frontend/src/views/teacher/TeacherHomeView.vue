<template>
  <div class="page-container">
    <h1 class="page-title">👨‍🏫 教师主页</h1>
    <p class="welcome-text">欢迎，{{ auth.displayName }} 老师！请选择管理模块：</p>

    <div class="module-grid">
      <!-- 题目查询 -->
      <div class="module-card" @click="router.push({ name: 'teacher-questions' })">
        <div class="module-icon blue">📋</div>
        <div class="module-info">
          <h3>题目查询</h3>
          <p>查看所有题目详情，支持按章节和难度筛选</p>
        </div>
        <span class="arrow">→</span>
      </div>

      <!-- 学生监测 -->
      <div class="module-card" @click="router.push({ name: 'teacher-students' })">
        <div class="module-icon green">👥</div>
        <div class="module-info">
          <h3>学生监测</h3>
          <p>查看每位学生的做题情况和历史学情报告</p>
        </div>
        <span class="arrow">→</span>
      </div>

      <!-- 章节统计 -->
      <div class="module-card" @click="router.push({ name: 'teacher-stats' })">
        <div class="module-icon orange">📊</div>
        <div class="module-info">
          <h3>章节监测</h3>
          <p>按章节查看每题错误率，可视化统计分析</p>
        </div>
        <span class="arrow">→</span>
      </div>

      <!-- 知识图谱 -->
      <div class="module-card" @click="router.push({ name: 'teacher-knowledge-graph' })">
        <div class="module-icon purple">🕸️</div>
        <div class="module-info">
          <h3>知识图谱</h3>
          <p>可视化知识点关系网络，辅助教学设计</p>
        </div>
        <span class="arrow">→</span>
      </div>
    </div>
  </div>
</template>

<script setup>
import { useRouter } from 'vue-router'
import { useAuthStore } from '@/store/auth.js'

const router = useRouter()
const auth = useAuthStore()
</script>

<style scoped>
.welcome-text {
  font-size: 16px;
  color: var(--gray-600);
  margin-bottom: 28px;
}
.module-grid {
  display: flex;
  flex-direction: column;
  gap: 16px;
}
.module-card {
  display: flex;
  align-items: center;
  gap: 20px;
  background: white;
  border-radius: var(--radius);
  padding: 24px;
  cursor: pointer;
  border: 2px solid var(--gray-200);
  transition: all 0.25s;
}
.module-card:hover {
  border-color: var(--primary);
  box-shadow: var(--shadow-lg);
  transform: translateX(6px);
}
.module-icon {
  width: 56px;
  height: 56px;
  border-radius: 14px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 26px;
  flex-shrink: 0;
}
.module-icon.blue { background: #ede9fe; }
.module-icon.green { background: #dcfce7; }
.module-icon.orange { background: #fef3c7; }
.module-icon.purple { background: #f3e8ff; }
.module-info { flex: 1; }
.module-info h3 { font-size: 18px; margin-bottom: 4px; }
.module-info p { font-size: 14px; color: var(--gray-600); }
.arrow { color: var(--gray-300); font-size: 24px; }
</style>
