<template>
  <div class="page-container">
    <!-- 加载状态 -->
    <div v-if="loading" class="loading-overlay">
      <div class="spinner"></div>
      <p style="margin-top:12px; color:var(--gray-600)">正在加载学情报告...</p>
    </div>

    <template v-else-if="htmlContent">
      <h1 class="page-title">📊 学情报告</h1>

      <!-- 使用 iframe 渲染 HTML 报告（隔离样式，防止冲突） -->
      <div class="report-frame-wrapper card">
        <iframe
          ref="iframeRef"
          class="report-iframe"
          :srcdoc="htmlContent"
          sandbox="allow-same-origin"
          @load="adjustIframeHeight"
        ></iframe>
      </div>

      <!-- 底部按钮 -->
      <div class="bottom-actions">
        <button class="btn btn-primary btn-lg" @click="router.push({ name: 'extension' })">
          📖 拓展阅读
        </button>
        <button class="btn btn-outline btn-lg" @click="router.push({ name: 'student-home' })">
          🏠 返回首页
        </button>
      </div>
    </template>

    <template v-else>
      <div class="empty-state card">
        <p>未找到该报告，可能已被删除。</p>
        <button class="btn btn-primary" @click="router.push({ name: 'student-home' })">返回首页</button>
      </div>
    </template>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { getReport } from '@/api/student.js'

const router = useRouter()
const route = useRoute()

const htmlContent = ref('')
const loading = ref(true)
const iframeRef = ref(null)

onMounted(async () => {
  const reportId = route.params.reportId
  if (!reportId) {
    loading.value = false
    return
  }
  try {
    const res = await getReport(reportId)
    htmlContent.value = res.html || ''
  } catch (err) {
    console.error('加载报告失败:', err)
  } finally {
    loading.value = false
  }
})

// 自适应 iframe 高度
function adjustIframeHeight() {
  const iframe = iframeRef.value
  if (iframe && iframe.contentDocument) {
    try {
      const height = iframe.contentDocument.documentElement.scrollHeight
      iframe.style.height = Math.max(height + 40, 500) + 'px'
    } catch {
      iframe.style.height = '800px'
    }
  }
}
</script>

<style scoped>
.report-frame-wrapper {
  padding: 0;
  overflow: hidden;
  margin-bottom: 24px;
}
.report-iframe {
  width: 100%;
  min-height: 500px;
  border: none;
  display: block;
}

.empty-state {
  text-align: center;
  padding: 40px;
  color: var(--gray-600);
}
.empty-state p { margin-bottom: 16px; }

.bottom-actions {
  display: flex;
  gap: 16px;
  justify-content: center;
  padding-bottom: 32px;
}
</style>
