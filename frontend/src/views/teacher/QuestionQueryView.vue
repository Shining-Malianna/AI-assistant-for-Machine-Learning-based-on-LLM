<template>
  <div class="page-container">
    <h1 class="page-title">📋 题目查询</h1>

    <!-- 筛选栏 -->
    <div class="filter-bar card">
      <div class="filter-group">
        <label class="form-label">章节</label>
        <select v-model="filterChapter" class="form-select" @change="fetchQuestions">
          <option value="">全部章节</option>
          <option v-for="ch in chapters" :key="ch" :value="ch">{{ ch }}</option>
        </select>
      </div>
      <div class="filter-group">
        <label class="form-label">难度</label>
        <select v-model="filterDifficulty" class="form-select" @change="fetchQuestions">
          <option value="">全部难度</option>
          <option value="easy">简单</option>
          <option value="medium">中等</option>
          <option value="hard">困难</option>
        </select>
      </div>
      <div class="filter-group">
        <label class="form-label">关键词</label>
        <input
          v-model="filterKeyword"
          class="form-input"
          placeholder="搜索题目内容..."
          @keyup.enter="fetchQuestions"
        />
      </div>
      <button class="btn btn-primary filter-search-btn" @click="fetchQuestions">搜索</button>
    </div>

    <!-- 结果计数 -->
    <p class="result-count">共找到 {{ questions.length }} 道题目</p>

    <!-- 加载状态 -->
    <div v-if="loading" class="loading-box">
      <div class="spinner"></div>
      <p>加载中...</p>
    </div>

    <!-- 题目列表 -->
    <div v-else class="question-table card">
      <table>
        <thead>
          <tr>
            <th>题目ID</th>
            <th>章节</th>
            <th>知识点</th>
            <th>题目内容</th>
            <th>正确答案</th>
            <th>难度</th>
            <th>作答次数</th>
            <th>错误次数</th>
            <th>错误率</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="q in questions" :key="q.question_id">
            <td class="mono">{{ q.question_id }}</td>
            <td>{{ q.chapter }}</td>
            <td class="kp-cell">{{ q.knowledge_point }}</td>
            <td class="text-cell" :title="q.question_text">{{ truncate(q.question_text, 60) }}</td>
            <td class="center">{{ q.correct_answer }}</td>
            <td>
              <span class="diff-badge" :class="`diff-${q.difficulty}`">
                {{ diffMap[q.difficulty] || q.difficulty }}
              </span>
            </td>
            <td class="center">{{ q.attempt_count }}</td>
            <td class="center">{{ q.wrong_count }}</td>
            <td class="center">
              <span :class="errorRateClass(q)">
                {{ errorRate(q) }}%
              </span>
            </td>
          </tr>
        </tbody>
      </table>
    </div>

    <!-- 返回按钮 -->
    <div class="bottom-actions">
      <button class="btn btn-outline" @click="router.push({ name: 'teacher-home' })">
        ← 返回主页
      </button>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { getQuestions } from '@/api/teacher.js'

const router = useRouter()

const questions = ref([])
const chapters = ref([])
const filterChapter = ref('')
const filterDifficulty = ref('')
const filterKeyword = ref('')
const loading = ref(true)

const diffMap = { easy: '简单', medium: '中等', hard: '困难' }

function truncate(text, maxLen) {
  return text && text.length > maxLen ? text.slice(0, maxLen) + '...' : text
}

function errorRate(q) {
  if (!q.attempt_count || q.attempt_count === 0) return 0
  return Math.round(q.wrong_count / q.attempt_count * 100)
}

function errorRateClass(q) {
  const rate = errorRate(q)
  if (rate >= 60) return 'rate-high'
  if (rate >= 30) return 'rate-mid'
  return 'rate-low'
}

async function fetchQuestions() {
  loading.value = true
  try {
    const params = {}
    if (filterChapter.value) params.chapter = filterChapter.value
    if (filterDifficulty.value) params.difficulty = filterDifficulty.value
    if (filterKeyword.value) params.keyword = filterKeyword.value

    const res = await getQuestions(params)
    questions.value = res.questions || []

    // 提取所有唯一章节（用于筛选器）
    if (chapters.value.length === 0) {
      const chSet = new Set(questions.value.map(q => q.chapter))
      chapters.value = [...chSet]
    }
  } catch (err) {
    alert('加载题目失败：' + (err?.message || '未知错误'))
  } finally {
    loading.value = false
  }
}

onMounted(() => fetchQuestions())
</script>

<style scoped>
.filter-bar {
  display: flex;
  gap: 16px;
  align-items: flex-end;
  flex-wrap: wrap;
  margin-bottom: 16px;
}
.filter-group { flex: 1; min-width: 150px; }
.filter-search-btn { align-self: flex-end; height: 42px; }

.result-count { font-size: 14px; color: var(--gray-600); margin-bottom: 12px; }

.loading-box { text-align: center; padding: 40px; color: var(--gray-600); }
.loading-box .spinner { margin: 0 auto 12px; }

.question-table { overflow-x: auto; }
table { width: 100%; border-collapse: collapse; font-size: 13px; }
thead { background: var(--gray-50); }
th, td { padding: 10px; text-align: left; border-bottom: 1px solid var(--gray-100); }
th { font-weight: 600; color: var(--gray-700); white-space: nowrap; }
.mono { font-family: monospace; font-size: 12px; color: var(--gray-600); }
.kp-cell { max-width: 120px; font-size: 12px; color: var(--gray-600); }
.text-cell {
  max-width: 250px;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.center { text-align: center; }

.diff-badge {
  padding: 2px 8px;
  border-radius: 10px;
  font-size: 12px;
  font-weight: 500;
}
.diff-easy { background: #dcfce7; color: #166534; }
.diff-medium { background: #fef9c3; color: #854d0e; }
.diff-hard { background: #fee2e2; color: #991b1b; }

.rate-high { color: var(--danger); font-weight: 700; }
.rate-mid { color: var(--warning); font-weight: 600; }
.rate-low { color: var(--success); }

.bottom-actions { margin-top: 24px; }
</style>
