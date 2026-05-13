// src/router/index.js - Vue Router 路由配置
import { createRouter, createWebHistory } from 'vue-router'
import { useAuthStore } from '@/store/auth.js'

const routes = [
  // ── 首页（注册/登录）──────────────────────────────────────────────────────
  {
    path: '/',
    name: 'home',
    component: () => import('@/views/HomeView.vue'),
  },

  // ── 学生端路由 ──────────────────────────────────────────────────────────────
  {
    path: '/student',
    name: 'student-home',
    component: () => import('@/views/student/StudentHomeView.vue'),
    meta: { requiresAuth: true, role: 'stu' },
  },
  {
    path: '/student/practice',
    name: 'practice-select',
    component: () => import('@/views/student/PracticeSelectView.vue'),
    meta: { requiresAuth: true, role: 'stu' },
  },
  {
    path: '/student/quiz',
    name: 'quiz',
    component: () => import('@/views/student/QuizView.vue'),
    meta: { requiresAuth: true, role: 'stu' },
  },
  {
    path: '/student/analysis',
    name: 'analysis',
    component: () => import('@/views/student/AnalysisView.vue'),
    meta: { requiresAuth: true, role: 'stu' },
  },
  {
    path: '/student/report/:reportId',
    name: 'report',
    component: () => import('@/views/student/ReportView.vue'),
    meta: { requiresAuth: true, role: 'stu' },
  },
  {
    path: '/student/extension',
    name: 'extension',
    component: () => import('@/views/student/ExtensionView.vue'),
    meta: { requiresAuth: true, role: 'stu' },
  },
  {
    path: '/student/question/:questionId',
    name: 'question-detail',
    component: () => import('@/views/student/QuestionDetailView.vue'),
    meta: { requiresAuth: true, role: 'stu' },
  },
  {
    path: '/student/history',
    name: 'history',
    component: () => import('@/views/student/HistoryView.vue'),
    meta: { requiresAuth: true, role: 'stu' },
  },
  {
    path: '/student/knowledge-graph',
    name: 'student-knowledge-graph',
    component: () => import('@/views/KnowledgeGraphView.vue'),
    meta: { requiresAuth: true, role: 'stu' },
  },

  // ── 教师端路由 ──────────────────────────────────────────────────────────────
  {
    path: '/teacher',
    name: 'teacher-home',
    component: () => import('@/views/teacher/TeacherHomeView.vue'),
    meta: { requiresAuth: true, role: 'teacher' },
  },
  {
    path: '/teacher/questions',
    name: 'teacher-questions',
    component: () => import('@/views/teacher/QuestionQueryView.vue'),
    meta: { requiresAuth: true, role: 'teacher' },
  },
  {
    path: '/teacher/students',
    name: 'teacher-students',
    component: () => import('@/views/teacher/StudentMonitorView.vue'),
    meta: { requiresAuth: true, role: 'teacher' },
  },
  {
    path: '/teacher/stats',
    name: 'teacher-stats',
    component: () => import('@/views/teacher/ChapterStatsView.vue'),
    meta: { requiresAuth: true, role: 'teacher' },
  },
  {
    path: '/teacher/knowledge-graph',
    name: 'teacher-knowledge-graph',
    component: () => import('@/views/teacher/TeacherKnowledgeGraphView.vue'),
    meta: { requiresAuth: true, role: 'teacher' },
  },

  // ── 404 重定向 ──────────────────────────────────────────────────────────────
  { path: '/:pathMatch(.*)*', redirect: '/' },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
  scrollBehavior: () => ({ top: 0 }),  // 切换路由时回到顶部
})

// ── 全局路由守卫 ────────────────────────────────────────────────────────────────
router.beforeEach((to, from, next) => {
  // 注意：必须在 beforeEach 内部调用 useAuthStore()，否则 Pinia 尚未初始化
  const auth = useAuthStore()

  // 1. 需要登录但未登录 → 重定向到首页
  if (to.meta.requiresAuth && !auth.isLoggedIn) {
    return next({ name: 'home' })
  }

  // 2. 角色不匹配 → 重定向到首页
  if (to.meta.role === 'stu' && !auth.isStudent) {
    return next({ name: 'home' })
  }
  if (to.meta.role === 'teacher' && !auth.isTeacher) {
    return next({ name: 'home' })
  }

  // 3. 已登录用户访问首页 → 重定向到对应端主页
  if (to.name === 'home' && auth.isLoggedIn) {
    if (auth.isStudent) return next({ name: 'student-home' })
    if (auth.isTeacher) return next({ name: 'teacher-home' })
  }

  next()
})

export default router
