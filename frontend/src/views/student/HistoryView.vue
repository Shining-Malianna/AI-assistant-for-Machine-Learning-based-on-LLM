<template>
  <div class="page-container">
    <h1 class="page-title">📊 历史记录</h1>

    <!-- Tab 切换 -->
    <div class="tab-bar">
      <button
        class="tab-btn"
        :class="{ active: activeTab === 'records' }"
        @click="activeTab = 'records'"
      >做题记录</button>
      <button
        class="tab-btn"
        :class="{ active: activeTab === 'reports' }"
        @click="activeTab = 'reports'"
      >学情报告</button>
    </div>

    <!-- ── 做题记录 Tab ────────────────────────────────────────────────── -->
    <div v-if="activeTab === 'records'">
      <!-- 统计概览 -->
      <div v-if="stats" class="stats-bar card">
        <div class="stat-box">
          <span class="stat-num">{{ stats.total }}</span>
          <span class="stat-text">总题数</span>
        </div>
        <div class="stat-box">
          <span class="stat-num correct">{{ stats.correct_count }}</span>
          <span class="stat-text">正确</span>
        </div>
        <div class="stat-box">
          <span class="stat-num wrong">{{ stats.wrong_count }}</span>
          <span class="stat-text">错误</span>
        </div>
        <div class="stat-box">
          <span class="stat-num">{{ stats.accuracy }}%</span>
          <span class="stat-text">正确率</span>
        </div>
      </div>

      <!-- 记录列表 -->
      <div v-if="loading" class="loading-box">
        <div class="spinner"></div>
        <p>加载中...</p>
      </div>

      <div v-else-if="records.length === 0" class="empty-state card">
        <p>暂无做题记录，快去练习吧！</p>
        <button class="btn btn-primary" @click="router.push({ name: 'practice-select' })">开始练习</button>
      </div>

      <div v-else class="records-table card">
        <table>
          <thead>
            <tr>
              <th>题目</th>
              <th>章节</th>
              <th>你的答案</th>
              <th>正确答案</th>
              <th>结果</th>
              <th>时间</th>
              <th>操作</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="r in records" :key="r.question_id" :class="{ 'row-wrong': !r.correct }">
              <td
                class="text-ellipsis question-link"
                :title="r.question_text"
                @click="router.push({ name: 'question-detail', params: { questionId: r.question_id }, query: { answer: r.answer } })"
              >{{ r.question_text }}</td>
              <td>{{ r.chapter }}</td>
              <td>{{ r.answer || '未作答' }}</td>
              <td>{{ r.correct_answer }}</td>
              <td>
                <span :class="r.correct ? 'badge-correct' : 'badge-wrong'">
                  {{ r.correct ? '✓ 正确' : '✗ 错误' }}
                </span>
              </td>
              <td class="time-cell">{{ formatTime(r.timestamp) }}</td>
              <td class="action-cell">
                <button
                  v-if="!r.correct"
                  class="btn-analysis"
                  @click="openAnalysis(r.question_id)"
                  :disabled="analyzing === r.question_id"
                >
                  {{ analyzing === r.question_id ? '分析中...' : '解析' }}
                </button>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>

    <!-- 解析弹窗 -->
    <div v-if="showAnalysisModal" class="modal-overlay" @click="closeAnalysis">
      <div class="modal-content" @click.stop>
        <div class="modal-header">
          <h3>错题解析</h3>
          <button class="modal-close" @click="closeAnalysis">✕</button>
        </div>
        <div class="modal-body">
          <div v-if="analysisLoading" class="analysis-loading">
            <div class="spinner"></div>
            <p>AI 正在分析中，请稍候...</p>
          </div>
          <div v-else-if="analysisError" class="analysis-error">
            <p>{{ analysisError }}</p>
          </div>
          <div v-else class="analysis-content">
            <pre>{{ currentAnalysis }}</pre>
          </div>
        </div>
        <div class="modal-footer">
          <button class="btn btn-outline" @click="closeAnalysis">关闭</button>
        </div>
      </div>
    </div>

    <!-- ── 学情报告 Tab ────────────────────────────────────────────────── -->
    <div v-else>
      <div v-if="loadingReports" class="loading-box">
        <div class="spinner"></div>
        <p>加载中...</p>
      </div>

      <div v-else-if="reports.length === 0" class="empty-state card">
        <p>暂无学情报告，完成练习后可生成报告</p>
      </div>

      <div v-else class="reports-list">
        <div
          v-for="report in reports"
          :key="report.report_id"
          class="report-item card"
          @click="router.push({ name: 'report', params: { reportId: report.report_id } })"
        >
          <div class="report-icon">📄</div>
          <div class="report-info">
            <h4>学情报告</h4>
            <p class="report-id">ID: {{ report.report_id }}</p>
            <p class="report-time">生成时间：{{ report.created_at }}</p>
          </div>
          <span class="arrow">→</span>
        </div>
      </div>
    </div>

    <!-- 返回按钮 -->
    <div class="bottom-actions">
      <button class="btn btn-outline" @click="router.push({ name: 'student-home' })">
        ← 返回主页
      </button>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { getHistory, getReports, getRagAnalysis } from '@/api/student.js'

const router = useRouter()

const activeTab = ref('records')
const records = ref([])
const stats = ref(null)
const reports = ref([])
const loading = ref(true)
const loadingReports = ref(true)

// 解析弹窗相关
const showAnalysisModal = ref(false)
const analyzing = ref(null)
const analysisLoading = ref(false)
const analysisError = ref('')
const currentAnalysis = ref('')

function formatTime(ts) {
  if (!ts) return '-'
  try {
    return new Date(ts).toLocaleString('zh-CN')
  } catch {
    return ts
  }
}

async function openAnalysis(questionId) {
  showAnalysisModal.value = true
  analyzing.value = questionId
  analysisLoading.value = true
  analysisError.value = ''
  currentAnalysis.value = ''

  try {
    const res = await getRagAnalysis(questionId)
    if (res.success) {
      currentAnalysis.value = res.analysis
    } else {
      analysisError.value = res.message || '分析失败'
    }
  } catch (err) {
    analysisError.value = err.message || '网络错误，请重试'
  } finally {
    analysisLoading.value = false
    analyzing.value = null
  }
}

function closeAnalysis() {
  showAnalysisModal.value = false
  currentAnalysis.value = ''
  analysisError.value = ''
}

onMounted(async () => {
  // 并行加载做题记录和报告列表
  const loadRecords = async () => {
    try {
      const res = await getHistory()
      records.value = res.history || []
      stats.value = res.stats || null
    } catch { /* ignore */ }
    loading.value = false
  }

  const loadReports = async () => {
    try {
      const res = await getReports()
      reports.value = res.reports || []
    } catch { /* ignore */ }
    loadingReports.value = false
  }

  await Promise.all([loadRecords(), loadReports()])
})
</script>

<style scoped>
.tab-bar {
  display: flex;
  background: var(--gray-100);
  border-radius: 10px;
  padding: 4px;
  margin-bottom: 20px;
  max-width: 300px;
}
.tab-btn {
  flex: 1;
  padding: 8px 16px;
  border: none;
  border-radius: 8px;
  font-size: 14px;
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

.stats-bar {
  display: flex;
  justify-content: space-around;
  margin-bottom: 20px;
}
.stat-box { text-align: center; }
.stat-num { display: block; font-size: 24px; font-weight: 700; color: var(--primary); }
.stat-num.correct { color: var(--success); }
.stat-num.wrong { color: var(--danger); }
.stat-text { font-size: 13px; color: var(--gray-600); }

.records-table { overflow-x: auto; }
table { width: 100%; border-collapse: collapse; font-size: 14px; }
thead { background: var(--gray-50); }
th, td { padding: 10px 12px; text-align: left; border-bottom: 1px solid var(--gray-100); }
th { font-weight: 600; color: var(--gray-700); font-size: 13px; }
.row-wrong { background: #fef2f2; }
.text-ellipsis {
  max-width: 300px;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.question-link {
  color: var(--primary);
  cursor: pointer;
  text-decoration: underline;
  text-decoration-color: transparent;
  transition: text-decoration-color 0.15s;
}
.question-link:hover {
  text-decoration-color: var(--primary);
}

.badge-correct { color: var(--success); font-weight: 600; font-size: 13px; }
.badge-wrong { color: var(--danger); font-weight: 600; font-size: 13px; }
.time-cell { font-size: 12px; color: var(--gray-600); white-space: nowrap; }

.action-cell {
  text-align: center;
  white-space: nowrap;
}

.btn-analysis {
  padding: 6px 12px;
  font-size: 12px;
  background: var(--primary);
  color: white;
  border: none;
  border-radius: 4px;
  cursor: pointer;
  transition: all 0.2s;
}

.btn-analysis:hover:not(:disabled) {
  background: var(--primary-dark);
  box-shadow: var(--shadow);
}

.btn-analysis:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

/* 模态框样式 */
.modal-overlay {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: rgba(0, 0, 0, 0.5);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 1000;
}

.modal-content {
  background: white;
  border-radius: 12px;
  box-shadow: 0 10px 40px rgba(0, 0, 0, 0.2);
  max-width: 700px;
  width: 90%;
  max-height: 80vh;
  display: flex;
  flex-direction: column;
}

.modal-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 20px;
  border-bottom: 1px solid var(--gray-100);
}

.modal-header h3 {
  margin: 0;
  font-size: 18px;
  font-weight: 600;
}

.modal-close {
  background: none;
  border: none;
  font-size: 24px;
  cursor: pointer;
  color: var(--gray-400);
  transition: color 0.2s;
}

.modal-close:hover {
  color: var(--gray-600);
}

.modal-body {
  flex: 1;
  overflow-y: auto;
  padding: 20px;
}

.analysis-loading {
  text-align: center;
  padding: 40px 20px;
  color: var(--gray-600);
}

.analysis-loading .spinner {
  margin: 0 auto 12px;
}

.analysis-error {
  padding: 20px;
  background: #fef2f2;
  border: 1px solid var(--danger);
  border-radius: 8px;
  color: var(--danger);
}

.analysis-content pre {
  background: var(--gray-50);
  padding: 16px;
  border-radius: 8px;
  overflow-x: auto;
  font-size: 13px;
  line-height: 1.6;
  color: var(--gray-800);
  white-space: pre-wrap;
  word-wrap: break-word;
}

.modal-footer {
  padding: 16px 20px;
  border-top: 1px solid var(--gray-100);
  display: flex;
  justify-content: flex-end;
  gap: 12px;
}

.loading-box { text-align: center; padding: 40px; color: var(--gray-600); }
.loading-box .spinner { margin: 0 auto 12px; }

.empty-state { text-align: center; padding: 40px; color: var(--gray-600); }
.empty-state p { margin-bottom: 16px; }

.reports-list { display: flex; flex-direction: column; gap: 12px; }
.report-item {
  display: flex;
  align-items: center;
  gap: 16px;
  cursor: pointer;
  transition: all 0.2s;
  border: 1.5px solid transparent;
}
.report-item:hover { border-color: var(--primary); box-shadow: var(--shadow); }
.report-icon { font-size: 28px; flex-shrink: 0; }
.report-info { flex: 1; }
.report-info h4 { font-size: 15px; margin-bottom: 2px; }
.report-id { font-size: 12px; color: var(--gray-600); font-family: monospace; }
.report-time { font-size: 13px; color: var(--gray-600); }
.arrow { color: var(--gray-300); font-size: 18px; }

.bottom-actions { margin-top: 32px; }
</style>
