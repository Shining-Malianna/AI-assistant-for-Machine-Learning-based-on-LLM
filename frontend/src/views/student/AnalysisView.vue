<template>
  <div class="page-container">
    <!-- 加载中 -->
    <div v-if="loading" class="loading-overlay">
      <div class="spinner"></div>
      <p style="margin-top:12px; color:var(--gray-600)">正在加载解析...</p>
    </div>

    <template v-else>
      <!-- 成绩概览 -->
      <div class="score-card card">
        <div class="score-circle" :class="scoreLevel">
          <span class="score-value">{{ score.score }}</span>
          <span class="score-unit">分</span>
        </div>
        <div class="score-detail">
          <h2>答题结果</h2>
          <div class="score-stats">
            <span class="stat-correct">✓ 正确 {{ score.correct_count }} 题</span>
            <span class="stat-wrong">✗ 错误 {{ score.wrong_count }} 题</span>
            <span class="stat-total">共 {{ score.total }} 题</span>
          </div>
        </div>
      </div>

      <!-- 题目解析列表 -->
      <h3 class="section-title">📋 题目解析</h3>

      <!-- 筛选切换 -->
      <div class="filter-bar">
        <button
          class="filter-btn"
          :class="{ active: filter === 'all' }"
          @click="filter = 'all'"
        >全部 ({{ results.length }})</button>
        <button
          class="filter-btn"
          :class="{ active: filter === 'wrong' }"
          @click="filter = 'wrong'"
        >错题 ({{ wrongResults.length }})</button>
        <button
          class="filter-btn"
          :class="{ active: filter === 'correct' }"
          @click="filter = 'correct'"
        >正确 ({{ correctResults.length }})</button>
      </div>

      <!-- 题目卡片列表 -->
      <div v-for="(result, idx) in filteredResults" :key="result.question_id">
        <QuestionCard
          :question="getQuestion(result.question_id)"
          :index="getOriginalIndex(result.question_id)"
          :user-answer="result.user_answer"
          :readonly="true"
          :show-analysis="true"
          :analysis="analysisMap[result.question_id]"
        />
      </div>

      <!-- 底部操作 -->
      <div class="bottom-actions">
        <button
          class="btn btn-primary btn-lg"
          :disabled="generatingReport"
          @click="handleGenerateReport"
        >
          {{ generatingReport ? '🤖 AI 正在生成报告...' : '📊 生成学情报告' }}
        </button>
        <button class="btn btn-outline btn-lg" @click="router.push({ name: 'practice-select' })">
          🔄 重新练习
        </button>
      </div>
    </template>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import QuestionCard from '@/components/QuestionCard.vue'
import { getAnalysis, generateReport } from '@/api/student.js'

const router = useRouter()

const results = ref([])       // 判题结果
const questions = ref([])     // 题目列表
const score = ref({ total: 0, correct_count: 0, wrong_count: 0, score: 0 })
const analysisMap = ref({})   // { question_id: { errors: [...] } }
const filter = ref('all')
const loading = ref(true)
const generatingReport = ref(false)

const wrongResults = computed(() => results.value.filter(r => !r.is_correct))
const correctResults = computed(() => results.value.filter(r => r.is_correct))
const filteredResults = computed(() => {
  if (filter.value === 'wrong') return wrongResults.value
  if (filter.value === 'correct') return correctResults.value
  return results.value
})

const scoreLevel = computed(() => {
  const s = score.value.score
  if (s >= 80) return 'level-high'
  if (s >= 60) return 'level-mid'
  return 'level-low'
})

function getQuestion(questionId) {
  return questions.value.find(q => q.question_id === questionId) || {
    question_id: questionId, question_text: '', options: [], correct_answer: '',
    chapter: '', difficulty: '', knowledge_point: ''
  }
}

function getOriginalIndex(questionId) {
  return questions.value.findIndex(q => q.question_id === questionId)
}

onMounted(async () => {
  try {
    // 从 sessionStorage 恢复数据
    results.value = JSON.parse(sessionStorage.getItem('quiz_results') || '[]')
    questions.value = JSON.parse(sessionStorage.getItem('quiz_questions') || '[]')
    score.value = JSON.parse(sessionStorage.getItem('quiz_score') || '{}')

    if (results.value.length === 0) {
      alert('没有找到答题数据，请先完成练习')
      router.push({ name: 'practice-select' })
      return
    }

    // 获取错题解析（来自 errors 表）
    const wrongIds = wrongResults.value.map(r => r.question_id)
    if (wrongIds.length > 0) {
      const res = await getAnalysis(wrongIds)
      const map = {}
      for (const item of (res.analysis || [])) {
        map[item.question_id] = item
      }
      analysisMap.value = map
    }
  } catch (err) {
    console.error('加载解析失败:', err)
  } finally {
    loading.value = false
  }
})

// 生成学情报告
async function handleGenerateReport() {
  generatingReport.value = true
  try {
    const res = await generateReport(results.value)
    alert('学情报告生成成功！')
    router.push({ name: 'report', params: { reportId: res.report_id } })
  } catch (err) {
    alert('报告生成失败：' + (err?.message || '请检查网络后重试'))
  } finally {
    generatingReport.value = false
  }
}
</script>

<style scoped>
.score-card {
  display: flex;
  align-items: center;
  gap: 24px;
  margin-bottom: 28px;
}
.score-circle {
  width: 100px;
  height: 100px;
  border-radius: 50%;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}
.level-high { background: linear-gradient(135deg, #10b981, #059669); color: white; }
.level-mid { background: linear-gradient(135deg, #f59e0b, #d97706); color: white; }
.level-low { background: linear-gradient(135deg, #ef4444, #dc2626); color: white; }
.score-value { font-size: 32px; font-weight: 800; line-height: 1; }
.score-unit { font-size: 14px; opacity: 0.9; }
.score-detail h2 { font-size: 20px; margin-bottom: 8px; }
.score-stats { display: flex; gap: 16px; flex-wrap: wrap; }
.stat-correct { color: var(--success); font-weight: 600; }
.stat-wrong { color: var(--danger); font-weight: 600; }
.stat-total { color: var(--gray-600); }

.section-title { font-size: 18px; font-weight: 600; margin-bottom: 12px; }

.filter-bar { display: flex; gap: 8px; margin-bottom: 16px; }
.filter-btn {
  padding: 6px 16px;
  border: 1.5px solid var(--gray-200);
  border-radius: 20px;
  background: white;
  font-size: 13px;
  font-weight: 500;
  cursor: pointer;
  transition: all 0.15s;
}
.filter-btn.active {
  background: var(--primary);
  color: white;
  border-color: var(--primary);
}

.bottom-actions {
  display: flex;
  gap: 16px;
  justify-content: center;
  margin-top: 32px;
  padding-bottom: 32px;
}
</style>
