<template>
  <div class="page-container">
    <h1 class="page-title">📊 章节监测</h1>

    <!-- 加载状态 -->
    <div v-if="loading" class="loading-overlay">
      <div class="spinner"></div>
      <p style="margin-top:12px; color:var(--gray-600)">加载统计数据...</p>
    </div>

    <template v-else>
      <!-- 章节概览图（所有章节的平均错误率） -->
      <div class="card chart-card">
        <h3 class="section-title">各章节平均错误率</h3>
        <v-chart
          class="chart"
          :option="overviewOption"
          autoresize
          style="height: 350px"
        />
      </div>

      <!-- 章节选择器 -->
      <div class="chapter-selector">
        <label class="form-label">选择章节查看每题错误率：</label>
        <select v-model="selectedChapter" class="form-select" style="max-width:300px">
          <option v-for="ch in chapterList" :key="ch" :value="ch">{{ ch }}</option>
        </select>
      </div>

      <!-- 选中章节的每题错误率柱状图 -->
      <div v-if="selectedChapter" class="card chart-card">
        <h3 class="section-title">{{ selectedChapter }} - 每题错误率</h3>
        <v-chart
          class="chart"
          :option="detailOption"
          autoresize
          style="height: 400px"
        />

        <!-- 数据明细表 -->
        <div class="detail-table-wrapper">
          <table class="detail-table">
            <thead>
              <tr>
                <th>题目ID</th>
                <th>题目内容</th>
                <th>作答次数</th>
                <th>错误次数</th>
                <th>错误率</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="q in selectedQuestions" :key="q.question_id">
                <td class="mono">{{ q.question_id }}</td>
                <td class="text-cell" :title="q.question_text">{{ q.question_text }}</td>
                <td class="center">{{ q.attempt_count }}</td>
                <td class="center">{{ q.wrong_count }}</td>
                <td class="center">
                  <span :class="rateClass(q.error_rate)">{{ q.error_rate }}%</span>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </template>

    <!-- 返回按钮 -->
    <div class="bottom-actions">
      <button class="btn btn-outline" @click="router.push({ name: 'teacher-home' })">
        ← 返回主页
      </button>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { getChapterStats } from '@/api/teacher.js'

const router = useRouter()

const loading = ref(true)
const chaptersData = ref({})       // { chapter: [questions...] }
const chapterSummary = ref([])     // [{ chapter, avg_error_rate, ... }]
const selectedChapter = ref('')

const chapterList = computed(() => Object.keys(chaptersData.value))
const selectedQuestions = computed(() => chaptersData.value[selectedChapter.value] || [])

// 章节概览图配置（横向柱状图：各章节平均错误率）
const overviewOption = computed(() => {
  const sorted = [...chapterSummary.value].sort((a, b) => b.avg_error_rate - a.avg_error_rate)
  return {
    tooltip: {
      trigger: 'axis',
      axisPointer: { type: 'shadow' },
      formatter: (params) => {
        const p = params[0]
        const info = sorted[p.dataIndex]
        return `<b>${p.name}</b><br/>平均错误率: ${p.value}%<br/>总作答: ${info?.total_attempts || 0} 次`
      }
    },
    grid: { left: '20%', right: '8%', top: '8%', bottom: '8%' },
    xAxis: {
      type: 'value',
      max: 100,
      name: '错误率(%)',
      axisLabel: { formatter: '{value}%' }
    },
    yAxis: {
      type: 'category',
      data: sorted.map(s => s.chapter),
      axisLabel: { fontSize: 12 },
      inverse: true,
    },
    series: [{
      type: 'bar',
      data: sorted.map(s => s.avg_error_rate),
      barMaxWidth: 24,
      itemStyle: {
        borderRadius: [0, 4, 4, 0],
        color: (params) => {
          const v = params.value
          if (v >= 60) return '#ef4444'
          if (v >= 30) return '#f59e0b'
          return '#10b981'
        }
      },
      label: {
        show: true,
        position: 'right',
        formatter: '{c}%',
        fontSize: 12,
      }
    }]
  }
})

// 章节详情图配置（竖向柱状图：每题错误率）
const detailOption = computed(() => {
  const qs = selectedQuestions.value
  return {
    tooltip: {
      trigger: 'axis',
      formatter: (params) => {
        const p = params[0]
        const q = qs[p.dataIndex]
        return `<b>${q?.question_id}</b><br/>
                ${q?.question_text || ''}<br/>
                错误率: ${p.value}%<br/>
                作答: ${q?.attempt_count || 0} 次 | 错误: ${q?.wrong_count || 0} 次`
      }
    },
    toolbox: {
      feature: { saveAsImage: { title: '保存图片' } }
    },
    grid: { left: '6%', right: '6%', top: '12%', bottom: '15%' },
    xAxis: {
      type: 'category',
      data: qs.map(q => q.question_id),
      axisLabel: { rotate: 45, fontSize: 11 },
    },
    yAxis: {
      type: 'value',
      max: 100,
      name: '错误率(%)',
      axisLabel: { formatter: '{value}%' }
    },
    series: [{
      type: 'bar',
      data: qs.map(q => q.error_rate),
      barMaxWidth: 36,
      itemStyle: {
        borderRadius: [4, 4, 0, 0],
        color: (params) => {
          const v = params.value
          if (v >= 60) return '#ef4444'
          if (v >= 30) return '#f59e0b'
          return '#10b981'
        }
      },
      label: {
        show: true,
        position: 'top',
        formatter: '{c}%',
        fontSize: 11,
      }
    }]
  }
})

function rateClass(rate) {
  if (rate >= 60) return 'rate-high'
  if (rate >= 30) return 'rate-mid'
  return 'rate-low'
}

onMounted(async () => {
  try {
    const res = await getChapterStats()
    chaptersData.value = res.chapters || {}
    chapterSummary.value = res.chapter_summary || []

    // 默认选中第一个章节
    const keys = Object.keys(chaptersData.value)
    if (keys.length > 0) selectedChapter.value = keys[0]
  } catch (err) {
    alert('加载统计数据失败：' + (err?.message || ''))
  } finally {
    loading.value = false
  }
})
</script>

<style scoped>
.chart-card { margin-bottom: 24px; }
.section-title { font-size: 18px; font-weight: 600; margin-bottom: 16px; }
.chart { width: 100%; }

.chapter-selector { margin-bottom: 16px; }

.detail-table-wrapper { overflow-x: auto; margin-top: 20px; border-top: 1px solid var(--gray-200); padding-top: 16px; }
.detail-table { width: 100%; border-collapse: collapse; font-size: 13px; }
.detail-table thead { background: var(--gray-50); }
.detail-table th, .detail-table td { padding: 8px 10px; text-align: left; border-bottom: 1px solid var(--gray-100); }
.detail-table th { font-weight: 600; color: var(--gray-700); }
.mono { font-family: monospace; font-size: 12px; color: var(--gray-600); }
.text-cell {
  max-width: 300px;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.center { text-align: center; }
.rate-high { color: var(--danger); font-weight: 700; }
.rate-mid { color: var(--warning); font-weight: 600; }
.rate-low { color: var(--success); }

.bottom-actions { margin-top: 24px; }
</style>
