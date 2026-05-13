<template>
  <div class="page-container">
    <h1 class="page-title">👥 学生监测</h1>

    <div class="monitor-layout">
      <!-- 左侧：学生列表 -->
      <div class="student-list card">
        <h3 class="section-title">学生列表</h3>

        <div v-if="loadingStudents" class="loading-box">
          <div class="spinner"></div>
        </div>

        <div v-else-if="students.length === 0" class="empty-hint">暂无注册学生</div>

        <div v-else>
          <div
            v-for="stu in students"
            :key="stu.user_id"
            class="student-item"
            :class="{ active: selectedId === stu.user_id }"
            @click="selectStudent(stu.user_id)"
          >
            <div class="stu-avatar">{{ stu.name[0] }}</div>
            <div class="stu-info">
              <span class="stu-name">{{ stu.name }}</span>
              <span class="stu-id">{{ stu.user_id }}</span>
            </div>
            <div class="stu-stats-mini">
              <span class="accuracy-badge" :class="accuracyLevel(stu.accuracy)">
                {{ stu.accuracy }}%
              </span>
            </div>
          </div>
        </div>
      </div>

      <!-- 右侧：学生详情 -->
      <div class="student-detail">
        <div v-if="!selectedId" class="empty-state card">
          <p>👈 请在左侧选择一位学生查看详情</p>
        </div>

        <template v-else>
          <!-- 学生基本信息 -->
          <div class="detail-header card">
            <h3>{{ selectedStudent?.name }} <span class="detail-id">（{{ selectedId }}）</span></h3>
            <div v-if="detailStats" class="detail-stats">
              <span>答题 {{ detailStats.total }} 题</span>
              <span class="stat-sep">|</span>
              <span class="text-success">正确 {{ detailStats.correct_count }}</span>
              <span class="stat-sep">|</span>
              <span class="text-danger">错误 {{ detailStats.wrong_count }}</span>
              <span class="stat-sep">|</span>
              <span>正确率 {{ detailStats.accuracy }}%</span>
            </div>
          </div>

          <!-- Tab 切换 -->
          <div class="detail-tabs">
            <button
              class="tab-btn"
              :class="{ active: detailTab === 'records' }"
              @click="detailTab = 'records'"
            >做题记录</button>
            <button
              class="tab-btn"
              :class="{ active: detailTab === 'reports' }"
              @click="loadReports"
            >学情报告</button>
          </div>

          <!-- 做题记录表 -->
          <div v-if="detailTab === 'records'" class="card">
            <div v-if="loadingDetail" class="loading-box"><div class="spinner"></div></div>
            <div v-else-if="detailRecords.length === 0" class="empty-hint">该学生暂无做题记录</div>
            <table v-else class="detail-table">
              <thead>
                <tr>
                  <th>题目</th>
                  <th>章节</th>
                  <th>答案</th>
                  <th>正确答案</th>
                  <th>结果</th>
                  <th>时间</th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="r in detailRecords" :key="r.question_id" :class="{ 'row-wrong': !r.correct }">
                  <td class="text-ellipsis" :title="r.question_text">{{ r.question_text }}</td>
                  <td>{{ r.chapter }}</td>
                  <td>{{ r.answer || '-' }}</td>
                  <td>{{ r.correct_answer }}</td>
                  <td>
                    <span :class="r.correct ? 'badge-correct' : 'badge-wrong'">
                      {{ r.correct ? '✓' : '✗' }}
                    </span>
                  </td>
                  <td class="time-cell">{{ formatTime(r.timestamp) }}</td>
                </tr>
              </tbody>
            </table>
          </div>

          <!-- 学情报告列表 -->
          <div v-else class="card">
            <div v-if="loadingReports" class="loading-box"><div class="spinner"></div></div>
            <div v-else-if="detailReports.length === 0" class="empty-hint">该学生暂无学情报告</div>
            <div v-else class="report-list">
              <div
                v-for="rpt in detailReports"
                :key="rpt.report_id"
                class="report-row"
                @click="viewReport(rpt.report_id)"
              >
                <span class="report-icon">📄</span>
                <span class="report-rid">{{ rpt.report_id }}</span>
                <span class="report-time">{{ rpt.created_at }}</span>
                <span class="arrow">→</span>
              </div>
            </div>
          </div>

          <!-- 报告查看弹窗 -->
          <div v-if="showReportModal" class="modal-overlay" @click.self="showReportModal = false">
            <div class="modal-large card">
              <div class="modal-header">
                <h3>学情报告</h3>
                <button class="btn btn-sm btn-outline" @click="showReportModal = false">关闭</button>
              </div>
              <iframe
                v-if="reportHtml"
                class="report-iframe"
                :srcdoc="reportHtml"
                sandbox="allow-same-origin"
              ></iframe>
            </div>
          </div>
        </template>
      </div>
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
import { ref, onMounted, computed } from 'vue'
import { useRouter } from 'vue-router'
import { getStudents, getStudentRecords, getStudentReports, getStudentReport } from '@/api/teacher.js'

const router = useRouter()

const students = ref([])
const loadingStudents = ref(true)
const selectedId = ref(null)
const detailTab = ref('records')

// 详情数据
const detailRecords = ref([])
const detailStats = ref(null)
const detailReports = ref([])
const loadingDetail = ref(false)
const loadingReports = ref(false)

// 报告弹窗
const showReportModal = ref(false)
const reportHtml = ref('')

const selectedStudent = computed(() =>
  students.value.find(s => s.user_id === selectedId.value)
)

function accuracyLevel(acc) {
  if (acc >= 80) return 'level-high'
  if (acc >= 60) return 'level-mid'
  return 'level-low'
}

function formatTime(ts) {
  if (!ts) return '-'
  try { return new Date(ts).toLocaleString('zh-CN') } catch { return ts }
}

onMounted(async () => {
  try {
    const res = await getStudents()
    students.value = res.students || []
  } catch { /* ignore */ }
  loadingStudents.value = false
})

async function selectStudent(uid) {
  selectedId.value = uid
  detailTab.value = 'records'
  loadingDetail.value = true
  try {
    const res = await getStudentRecords(uid)
    detailRecords.value = res.records || []
    detailStats.value = res.stats || null
  } catch { /* ignore */ }
  loadingDetail.value = false
}

async function loadReports() {
  detailTab.value = 'reports'
  if (!selectedId.value) return
  loadingReports.value = true
  try {
    const res = await getStudentReports(selectedId.value)
    detailReports.value = res.reports || []
  } catch { /* ignore */ }
  loadingReports.value = false
}

async function viewReport(reportId) {
  try {
    const res = await getStudentReport(selectedId.value, reportId)
    reportHtml.value = res.html || '<p>报告内容为空</p>'
    showReportModal.value = true
  } catch (err) {
    alert('加载报告失败: ' + (err?.message || ''))
  }
}
</script>

<style scoped>
.monitor-layout {
  display: grid;
  grid-template-columns: 300px 1fr;
  gap: 20px;
  align-items: start;
}
@media (max-width: 768px) {
  .monitor-layout { grid-template-columns: 1fr; }
}

.student-list {
  position: sticky;
  top: 76px;
  max-height: calc(100vh - 100px);
  overflow-y: auto;
}
.section-title { font-size: 16px; font-weight: 600; margin-bottom: 12px; }

.student-item {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 10px;
  border-radius: var(--radius-sm);
  cursor: pointer;
  transition: all 0.15s;
  margin-bottom: 4px;
}
.student-item:hover { background: var(--gray-50); }
.student-item.active { background: #ede9fe; }
.stu-avatar {
  width: 36px;
  height: 36px;
  border-radius: 50%;
  background: var(--primary);
  color: white;
  display: flex;
  align-items: center;
  justify-content: center;
  font-weight: 700;
  font-size: 14px;
  flex-shrink: 0;
}
.stu-info { flex: 1; }
.stu-name { display: block; font-size: 14px; font-weight: 500; }
.stu-id { display: block; font-size: 12px; color: var(--gray-600); font-family: monospace; }
.accuracy-badge {
  font-size: 12px;
  font-weight: 700;
  padding: 2px 8px;
  border-radius: 10px;
}
.level-high { background: #dcfce7; color: #15803d; }
.level-mid { background: #fef9c3; color: #854d0e; }
.level-low { background: #fee2e2; color: #b91c1c; }

.detail-header { margin-bottom: 12px; }
.detail-header h3 { font-size: 18px; }
.detail-id { font-size: 14px; color: var(--gray-600); font-weight: 400; }
.detail-stats {
  margin-top: 8px;
  font-size: 14px;
  color: var(--gray-600);
}
.stat-sep { margin: 0 6px; color: var(--gray-300); }
.text-success { color: var(--success); font-weight: 600; }
.text-danger { color: var(--danger); font-weight: 600; }

.detail-tabs {
  display: flex;
  gap: 4px;
  margin-bottom: 12px;
  background: var(--gray-100);
  border-radius: 10px;
  padding: 4px;
  max-width: 250px;
}
.tab-btn {
  flex: 1;
  padding: 6px 14px;
  border: none;
  border-radius: 8px;
  font-size: 13px;
  font-weight: 500;
  cursor: pointer;
  background: transparent;
  color: var(--gray-600);
  transition: all 0.15s;
}
.tab-btn.active {
  background: white;
  color: var(--primary);
  box-shadow: var(--shadow);
}

.detail-table { width: 100%; border-collapse: collapse; font-size: 13px; }
.detail-table thead { background: var(--gray-50); }
.detail-table th, .detail-table td {
  padding: 8px 10px;
  text-align: left;
  border-bottom: 1px solid var(--gray-100);
}
.detail-table th { font-weight: 600; font-size: 12px; color: var(--gray-700); }
.row-wrong { background: #fef2f2; }
.text-ellipsis {
  max-width: 200px;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.badge-correct { color: var(--success); font-weight: 700; }
.badge-wrong { color: var(--danger); font-weight: 700; }
.time-cell { font-size: 12px; color: var(--gray-600); white-space: nowrap; }

.loading-box { text-align: center; padding: 24px; }
.loading-box .spinner { margin: 0 auto; }
.empty-hint { text-align: center; padding: 20px; color: var(--gray-600); font-size: 14px; }
.empty-state { text-align: center; padding: 60px 20px; color: var(--gray-600); font-size: 16px; }

.report-list { display: flex; flex-direction: column; gap: 6px; }
.report-row {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 10px;
  border-radius: 6px;
  cursor: pointer;
  transition: background 0.15s;
}
.report-row:hover { background: var(--gray-50); }
.report-icon { font-size: 18px; }
.report-rid { flex: 1; font-size: 13px; font-family: monospace; color: var(--gray-700); }
.report-time { font-size: 12px; color: var(--gray-600); }
.arrow { color: var(--gray-300); }

/* 报告弹窗 */
.modal-overlay {
  position: fixed;
  inset: 0;
  background: rgba(0,0,0,0.5);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 200;
}
.modal-large {
  width: 90%;
  max-width: 900px;
  max-height: 85vh;
  display: flex;
  flex-direction: column;
}
.modal-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 12px;
}
.report-iframe {
  flex: 1;
  width: 100%;
  min-height: 500px;
  border: 1px solid var(--gray-200);
  border-radius: 8px;
}

.bottom-actions { margin-top: 24px; }
</style>
