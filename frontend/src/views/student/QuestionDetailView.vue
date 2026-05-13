<template>
  <div class="page-container">
    <button class="btn-back" @click="router.back()">← 返回</button>

    <!-- 加载中 -->
    <div v-if="loadingQ" class="loading-box card">
      <div class="spinner"></div>
      <p>加载题目中...</p>
    </div>

    <!-- 题目不存在 -->
    <div v-else-if="!question" class="empty-state card">
      <p>题目不存在或加载失败</p>
    </div>

    <template v-else>
      <!-- ── 题目卡片 ── -->
      <div class="card question-card">
        <div class="meta-row">
          <span class="tag chapter-tag">{{ question.chapter }}</span>
          <span class="tag kp-tag">{{ question.knowledge_point }}</span>
          <span class="tag diff-tag" :class="`diff-${question.difficulty}`">
            {{ diffLabel(question.difficulty) }}
          </span>
          <span class="qid">{{ question.question_id }}</span>
        </div>

        <h2 class="question-text">{{ question.question_text }}</h2>

        <div class="options-list">
          <div
            v-for="(opt, idx) in question.options"
            :key="idx"
            class="option-item"
            :class="optionClass(idx)"
          >
            <span class="opt-label">{{ optLetter(idx) }}</span>
            <span class="opt-text">{{ opt }}</span>
            <span v-if="userAnswer === optLetter(idx) && optLetter(idx) !== question.correct_answer" class="opt-mark wrong">✗ 你的答案</span>
            <span v-if="optLetter(idx) === question.correct_answer" class="opt-mark correct">✓ 正确答案</span>
          </div>
        </div>
      </div>

      <!-- ── DeepSeek 选项分析 ── -->
      <div class="card analysis-card">
        <div class="section-header">
          <h3 class="section-title">🤖 DeepSeek 选项解析</h3>
          <button
            v-if="!optionAnalysis && !loadingAnalysis"
            class="btn-generate"
            @click="loadAnalysis"
          >
            生成解析
          </button>
        </div>

        <div v-if="loadingAnalysis" class="analysis-loading">
          <div class="spinner"></div>
          <p>DeepSeek 分析中，请稍候...</p>
        </div>

        <div v-else-if="analysisError" class="analysis-error">{{ analysisError }}</div>

        <div v-else-if="optionAnalysis" class="analysis-grid">
          <div
            v-for="(opt, idx) in question.options"
            :key="idx"
            class="analysis-item"
            :class="optionAnalysis[optLetter(idx)]?.correct ? 'analysis-correct' : 'analysis-wrong'"
          >
            <div class="analysis-item-header">
              <span class="opt-label-sm">{{ optLetter(idx) }}</span>
              <span class="analysis-verdict">
                {{ optionAnalysis[optLetter(idx)]?.correct ? '✓ 正确' : '✗ 错误' }}
              </span>
            </div>
            <p class="analysis-reason">{{ optionAnalysis[optLetter(idx)]?.reason || '暂无分析' }}</p>
          </div>
        </div>

        <p v-else class="hint-text">点击「生成解析」让 DeepSeek 分析每个选项的原因</p>
      </div>

      <!-- ── 知识图谱入口 ── -->
      <div class="card kp-card">
        <h3 class="section-title">🕸️ 相关知识点</h3>
        <p class="hint-text">此题考查知识点：<strong>{{ question.knowledge_point }}</strong>（所属章节：{{ question.chapter }}）</p>
        <div class="kp-buttons">
          <button
            class="btn-kp"
            @click="openGraph('chapter')"
          >
            查看「{{ question.chapter }}」章节知识图谱
          </button>
          <button
            class="btn-kp btn-kp--secondary"
            @click="openGraph('all')"
          >
            查看全局知识图谱
          </button>
        </div>
      </div>
    </template>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { getQuestionDetail, getOptionAnalysis } from '@/api/student.js'

const router = useRouter()
const route = useRoute()

const questionId = route.params.questionId
// 从路由 query 获取学生当时的答案（history 页跳转时可附带）
const userAnswer = route.query.answer || ''

const question = ref(null)
const loadingQ = ref(true)
const optionAnalysis = ref(null)
const loadingAnalysis = ref(false)
const analysisError = ref('')

onMounted(async () => {
  try {
    const res = await getQuestionDetail(questionId)
    if (res.success) {
      question.value = res.question
      // 自动加载缓存过的分析
      loadAnalysis(true)
    }
  } finally {
    loadingQ.value = false
  }
})

async function loadAnalysis(cacheOnly = false) {
  if (loadingAnalysis.value || optionAnalysis.value) return
  loadingAnalysis.value = true
  analysisError.value = ''
  try {
    const res = await getOptionAnalysis(questionId)
    if (res.success) {
      // 若是首次自动触发且没有缓存数据，不展示（等用户手动点按钮）
      if (cacheOnly && !res.cached) {
        return
      }
      optionAnalysis.value = res.analysis
    } else {
      if (!cacheOnly) analysisError.value = res.message || '解析失败'
    }
  } catch (e) {
    if (!cacheOnly) analysisError.value = '网络错误，请重试'
  } finally {
    loadingAnalysis.value = false
  }
}

function openGraph(mode) {
  const target = router.resolve({
    name: 'student-knowledge-graph',
    query: mode === 'chapter' ? { chapter: question.value.chapter } : {}
  })
  window.open(target.href, '_blank')
}

function optLetter(idx) {
  return String.fromCharCode(65 + idx)
}

function optionClass(idx) {
  const letter = optLetter(idx)
  if (letter === question.value.correct_answer) return 'option-correct'
  if (userAnswer && letter === userAnswer) return 'option-wrong'
  return ''
}

function diffLabel(d) {
  return { easy: '简单', medium: '中等', hard: '困难' }[d] || d
}
</script>

<style scoped>
.btn-back {
  display: inline-block;
  margin-bottom: 20px;
  background: none;
  border: 1px solid var(--gray-300);
  border-radius: var(--radius-sm);
  padding: 6px 16px;
  font-size: 14px;
  cursor: pointer;
  color: var(--gray-700);
}
.btn-back:hover { background: var(--gray-100); }

/* ── 题目卡片 ── */
.question-card { margin-bottom: 20px; }

.meta-row {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
  margin-bottom: 16px;
}
.tag {
  font-size: 12px;
  padding: 3px 10px;
  border-radius: 20px;
  font-weight: 500;
}
.chapter-tag { background: #ede9fe; color: #6d28d9; }
.kp-tag { background: #dbeafe; color: #1d4ed8; }
.diff-tag { background: var(--gray-100); color: var(--gray-600); }
.diff-easy { background: #d1fae5; color: #065f46; }
.diff-medium { background: #fef3c7; color: #92400e; }
.diff-hard { background: #fee2e2; color: #991b1b; }
.qid { font-size: 12px; color: var(--gray-400); font-family: monospace; margin-left: auto; }

.question-text {
  font-size: 18px;
  font-weight: 600;
  line-height: 1.6;
  color: var(--gray-900);
  margin-bottom: 20px;
}

.options-list { display: flex; flex-direction: column; gap: 10px; }
.option-item {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 12px 16px;
  border: 1.5px solid var(--gray-200);
  border-radius: var(--radius-sm);
  font-size: 15px;
  background: white;
}
.option-correct {
  border-color: var(--success);
  background: #f0fdf4;
}
.option-wrong {
  border-color: var(--danger);
  background: #fef2f2;
}
.opt-label {
  font-weight: 700;
  font-size: 15px;
  color: var(--primary);
  min-width: 22px;
}
.opt-text { flex: 1; }
.opt-mark {
  font-size: 12px;
  font-weight: 600;
  white-space: nowrap;
}
.opt-mark.correct { color: var(--success); }
.opt-mark.wrong { color: var(--danger); }

/* ── 选项分析 ── */
.analysis-card { margin-bottom: 20px; }
.section-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 16px;
}
.section-title { font-size: 17px; font-weight: 600; margin: 0; }

.btn-generate {
  padding: 7px 18px;
  background: var(--primary);
  color: white;
  border: none;
  border-radius: var(--radius-sm);
  font-size: 13px;
  font-weight: 600;
  cursor: pointer;
  transition: opacity 0.2s;
}
.btn-generate:hover { opacity: 0.85; }

.analysis-loading {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 24px 0;
  color: var(--gray-500);
  font-size: 14px;
}
.analysis-error {
  padding: 12px 16px;
  background: #fef2f2;
  border: 1px solid var(--danger);
  border-radius: var(--radius-sm);
  color: var(--danger);
  font-size: 14px;
}
.hint-text { font-size: 14px; color: var(--gray-500); margin: 0; }

.analysis-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(260px, 1fr));
  gap: 12px;
}
.analysis-item {
  border-radius: var(--radius-sm);
  padding: 14px 16px;
  border: 1.5px solid var(--gray-200);
}
.analysis-correct {
  border-color: var(--success);
  background: #f0fdf4;
}
.analysis-wrong {
  border-color: #fca5a5;
  background: #fef2f2;
}
.analysis-item-header {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 8px;
}
.opt-label-sm {
  font-weight: 700;
  font-size: 14px;
  color: var(--primary);
}
.analysis-verdict {
  font-size: 13px;
  font-weight: 600;
}
.analysis-correct .analysis-verdict { color: var(--success); }
.analysis-wrong .analysis-verdict { color: var(--danger); }
.analysis-reason {
  font-size: 13px;
  line-height: 1.6;
  color: var(--gray-700);
  margin: 0;
}

/* ── 知识图谱入口 ── */
.kp-card { margin-bottom: 20px; }
.kp-card .hint-text { margin: 8px 0 16px; }
.kp-buttons { display: flex; gap: 12px; flex-wrap: wrap; }
.btn-kp {
  padding: 9px 20px;
  background: var(--primary);
  color: white;
  border: none;
  border-radius: var(--radius-sm);
  font-size: 14px;
  font-weight: 600;
  cursor: pointer;
  transition: opacity 0.2s;
}
.btn-kp:hover { opacity: 0.85; }
.btn-kp--secondary {
  background: white;
  color: var(--primary);
  border: 1.5px solid var(--primary);
}
.btn-kp--secondary:hover { background: #ede9fe; opacity: 1; }

.spinner {
  width: 20px; height: 20px;
  border: 3px solid var(--gray-200);
  border-top-color: var(--primary);
  border-radius: 50%;
  animation: spin 0.8s linear infinite;
  flex-shrink: 0;
}
@keyframes spin { to { transform: rotate(360deg); } }

.loading-box {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 48px;
  justify-content: center;
  color: var(--gray-500);
}
.empty-state {
  text-align: center;
  padding: 48px;
  color: var(--gray-500);
}
</style>
