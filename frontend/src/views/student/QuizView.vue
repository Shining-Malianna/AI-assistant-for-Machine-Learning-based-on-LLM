<template>
  <div class="quiz-page">
    <!-- 加载状态 -->
    <div v-if="loadingQuestions" class="loading-overlay">
      <div class="spinner"></div>
      <p style="margin-top:12px; color:var(--gray-600)">正在加载题目...</p>
    </div>

    <div v-else class="page-container">
      <!-- 顶部信息栏 -->
      <div class="quiz-header card">
        <div class="quiz-info">
          <h2>{{ mode === 'chapter' ? `章节练习：${chapter}` : '综合练习' }}</h2>
          <p>共 {{ questions.length }} 题，已作答 {{ answeredCount }} 题</p>
        </div>
        <!-- 进度条 -->
        <div class="progress-bar">
          <div
            class="progress-fill"
            :style="{ width: (answeredCount / questions.length * 100) + '%' }"
          ></div>
        </div>
      </div>

      <!-- 题目导航（快速跳转） -->
      <div class="question-nav card">
        <span class="nav-label">题目导航：</span>
        <div class="nav-grid">
          <button
            v-for="(q, idx) in questions"
            :key="q.question_id"
            class="nav-btn"
            :class="{
              answered: answers[q.question_id],
              active: currentIndex === idx
            }"
            @click="currentIndex = idx"
          >
            {{ idx + 1 }}
          </button>
        </div>
      </div>

      <!-- 当前题目 -->
      <QuestionCard
        v-if="currentQuestion"
        :question="currentQuestion"
        :index="currentIndex"
        :user-answer="answers[currentQuestion.question_id] || null"
        @select="handleSelect"
      />

      <!-- 翻页和提交按钮 -->
      <div class="quiz-actions">
        <button
          class="btn btn-outline"
          :disabled="currentIndex === 0"
          @click="currentIndex--"
        >← 上一题</button>

        <span class="page-indicator">{{ currentIndex + 1 }} / {{ questions.length }}</span>

        <button
          v-if="currentIndex < questions.length - 1"
          class="btn btn-outline"
          @click="currentIndex++"
        >下一题 →</button>

        <button
          v-else
          class="btn btn-primary"
          @click="showSubmitConfirm = true"
        >提交结果</button>
      </div>

      <!-- 底部提交按钮（固定） -->
      <div class="submit-bar">
        <button class="btn btn-primary btn-lg" @click="showSubmitConfirm = true">
          提交结果（{{ answeredCount }}/{{ questions.length }}）
        </button>
      </div>
    </div>

    <!-- 提交确认弹窗 -->
    <div v-if="showSubmitConfirm" class="modal-overlay" @click.self="showSubmitConfirm = false">
      <div class="modal card">
        <h3>确认提交</h3>
        <p v-if="unansweredCount > 0" class="warn-text">
          ⚠️ 还有 <strong>{{ unansweredCount }}</strong> 题未作答，确定要提交吗？
        </p>
        <p v-else>所有题目已作答完毕，确定提交？</p>
        <div class="modal-actions">
          <button class="btn btn-outline" @click="showSubmitConfirm = false">取消</button>
          <button class="btn btn-primary" :disabled="submitting" @click="handleSubmit">
            {{ submitting ? '提交中...' : '确认提交' }}
          </button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, watch } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import QuestionCard from '@/components/QuestionCard.vue'
import { getChapterQuestions, getComprehensiveQuestions, submitAnswers } from '@/api/student.js'

const router = useRouter()
const route = useRoute()

const mode = ref(route.query.mode || 'chapter')  // 'chapter' | 'comprehensive'
const chapter = ref(route.query.chapter || '')
const questions = ref([])
const answers = ref({})          // { question_id: 'A'|'B'|'C'|'D' }
const currentIndex = ref(0)
const loadingQuestions = ref(true)
const showSubmitConfirm = ref(false)
const submitting = ref(false)

const currentQuestion = computed(() => questions.value[currentIndex.value])
const answeredCount = computed(() => Object.keys(answers.value).length)
const unansweredCount = computed(() => questions.value.length - answeredCount.value)

// 从 sessionStorage 恢复答案（防刷新丢失）
const STORAGE_KEY = 'quiz_answers'
function saveAnswers() {
  sessionStorage.setItem(STORAGE_KEY, JSON.stringify({
    mode: mode.value,
    chapter: chapter.value,
    answers: answers.value,
    questionIds: questions.value.map(q => q.question_id),
  }))
}

function restoreAnswers() {
  try {
    const saved = JSON.parse(sessionStorage.getItem(STORAGE_KEY) || '{}')
    if (saved.mode === mode.value && saved.chapter === chapter.value && saved.answers) {
      answers.value = saved.answers
    }
  } catch { /* ignore */ }
}

// 监听答案变化，实时保存
watch(answers, saveAnswers, { deep: true })

// 加载题目
onMounted(async () => {
  try {
    let res
    if (mode.value === 'comprehensive') {
      res = await getComprehensiveQuestions()
    } else {
      res = await getChapterQuestions(chapter.value)
    }
    questions.value = res.questions || []

    // 尝试恢复之前的答案
    restoreAnswers()
  } catch (err) {
    alert('加载题目失败：' + (err?.message || '未知错误'))
    router.push({ name: 'practice-select' })
  } finally {
    loadingQuestions.value = false
  }
})

// 选择选项
function handleSelect({ question_id, answer }) {
  answers.value = { ...answers.value, [question_id]: answer }

  // 自动跳转到下一题（0.3秒延迟）
  if (currentIndex.value < questions.value.length - 1) {
    setTimeout(() => currentIndex.value++, 300)
  }
}

// 提交答案
async function handleSubmit() {
  submitting.value = true
  try {
    // 构建答案数组
    const answerList = questions.value.map(q => ({
      question_id: q.question_id,
      answer: answers.value[q.question_id] || '',
    }))

    const res = await submitAnswers(answerList)

    // 保存提交结果到 sessionStorage（供解析页使用）
    sessionStorage.setItem('quiz_results', JSON.stringify(res.results))
    sessionStorage.setItem('quiz_questions', JSON.stringify(questions.value))
    sessionStorage.setItem('quiz_score', JSON.stringify({
      total: res.total,
      correct_count: res.correct_count,
      wrong_count: res.wrong_count,
      score: res.score,
    }))

    // 清除答案缓存
    sessionStorage.removeItem(STORAGE_KEY)

    // 跳转到解析页
    router.push({ name: 'analysis' })
  } catch (err) {
    alert('提交失败：' + (err?.message || '未知错误'))
  } finally {
    submitting.value = false
    showSubmitConfirm.value = false
  }
}
</script>

<style scoped>
.quiz-page { min-height: 100vh; padding-bottom: 80px; }

.quiz-header {
  margin-bottom: 16px;
}
.quiz-info h2 { font-size: 18px; margin-bottom: 4px; }
.quiz-info p { font-size: 14px; color: var(--gray-600); }
.progress-bar {
  height: 6px;
  background: var(--gray-200);
  border-radius: 3px;
  margin-top: 12px;
  overflow: hidden;
}
.progress-fill {
  height: 100%;
  background: linear-gradient(90deg, var(--primary), var(--success));
  border-radius: 3px;
  transition: width 0.3s ease;
}

.question-nav {
  margin-bottom: 16px;
  display: flex;
  align-items: flex-start;
  gap: 10px;
}
.nav-label {
  font-size: 13px;
  color: var(--gray-600);
  white-space: nowrap;
  margin-top: 4px;
}
.nav-grid {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}
.nav-btn {
  width: 32px;
  height: 32px;
  border: 1.5px solid var(--gray-200);
  border-radius: 6px;
  background: white;
  font-size: 13px;
  font-weight: 500;
  cursor: pointer;
  transition: all 0.15s;
}
.nav-btn.answered { background: var(--primary-light); color: white; border-color: var(--primary-light); }
.nav-btn.active { border-color: var(--primary); box-shadow: 0 0 0 2px rgba(79,70,229,0.2); }
.nav-btn:hover { border-color: var(--primary); }

.quiz-actions {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 16px;
  margin-top: 20px;
}
.page-indicator { font-size: 14px; color: var(--gray-600); font-weight: 500; }

.submit-bar {
  position: fixed;
  bottom: 0;
  left: 0;
  right: 0;
  background: white;
  border-top: 1px solid var(--gray-200);
  padding: 12px 16px;
  text-align: center;
  box-shadow: 0 -2px 10px rgb(0 0 0 / 0.05);
}

/* 弹窗 */
.modal-overlay {
  position: fixed;
  inset: 0;
  background: rgba(0,0,0,0.5);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 200;
}
.modal {
  max-width: 400px;
  width: 90%;
  text-align: center;
}
.modal h3 { margin-bottom: 12px; }
.warn-text { color: var(--danger); }
.modal-actions {
  display: flex;
  gap: 12px;
  justify-content: center;
  margin-top: 20px;
}
</style>
