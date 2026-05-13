<template>
  <div class="page-container">
    <!-- 加载状态 -->
    <div v-if="loading" class="loading-overlay">
      <div class="spinner"></div>
      <p style="margin-top:12px; color:var(--gray-600)">🤖 AI 正在生成个性化拓展阅读推荐...</p>
      <p style="font-size:13px; color:var(--gray-400); margin-top:4px">预计需要 1~5 分钟，请耐心等待</p>
    </div>

    <template v-else-if="htmlContent">
      <h1 class="page-title">📖 拓展阅读</h1>

      <!-- 薄弱知识点标签 -->
      <div v-if="weakPoints.length > 0" class="weak-tags card">
        <p class="tag-label">📍 基于你的薄弱知识点生成推荐：</p>
        <div class="tag-list">
          <span v-for="kp in weakPoints" :key="kp" class="kp-tag">{{ kp }}</span>
        </div>
      </div>

      <!-- AI 生成的 HTML 内容 -->
      <div class="extension-frame-wrapper card">
        <iframe
          ref="iframeRef"
          class="extension-iframe"
          :srcdoc="htmlContent"
          sandbox="allow-same-origin"
          @load="adjustIframeHeight"
        ></iframe>
      </div>

      <!-- 数据库拓展资源列表 -->
      <div v-if="resources.length > 0" class="resources-section card">
        <h3>📚 推荐学习资源</h3>
        <div v-for="(res, idx) in resources" :key="idx" class="resource-card">
          <h4>{{ res.name || res.kp_id }}</h4>
          <p v-if="res.description" class="res-desc">{{ res.description }}</p>

          <div v-if="res.reading && res.reading.length" class="res-block">
            <h5>📖 推荐阅读</h5>
            <ul>
              <li v-for="(book, i) in res.reading" :key="i">{{ book }}</li>
            </ul>
          </div>

          <div v-if="res.practice && res.practice.length" class="res-block">
            <h5>💻 推荐实践</h5>
            <ul>
              <li v-for="(proj, i) in res.practice" :key="i">{{ proj }}</li>
            </ul>
          </div>

          <div v-if="res.next_steps && res.next_steps.length" class="res-block">
            <h5>➡️ 下一步学习</h5>
            <div class="next-steps">
              <span v-for="(ns, i) in res.next_steps" :key="i" class="next-tag">{{ ns }}</span>
            </div>
          </div>
        </div>
      </div>

      <!-- 底部按钮 -->
      <div class="bottom-actions">
        <button class="btn btn-outline btn-lg" @click="router.push({ name: 'student-home' })">
          🏠 返回首页
        </button>
      </div>
    </template>

    <!-- 生成失败 -->
    <template v-else>
      <div class="empty-state card">
        <div class="error-icon">⚠️</div>
        <h3>拓展阅读生成失败</h3>
        <p class="error-message">{{ errorMessage || '未知错误，请重试' }}</p>
        <div class="error-actions">
          <button class="btn btn-primary" @click="retryGenerate">🔄 重试</button>
          <button class="btn btn-outline" @click="router.push({ name: 'student-home' })">返回首页</button>
        </div>
      </div>
    </template>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { generateExtensions } from '@/api/student.js'

const router = useRouter()

const htmlContent = ref('')
const resources = ref([])
const weakPoints = ref([])
const loading = ref(true)
const errorMessage = ref('')
const iframeRef = ref(null)

async function fetchExtensions() {
  loading.value = true
  errorMessage.value = ''
  htmlContent.value = ''

  try {
    const res = await generateExtensions()
    htmlContent.value = res.html || ''
    resources.value = res.resources || []
    weakPoints.value = res.weak_points || []
  } catch (err) {
    console.error('拓展阅读生成失败:', err)

    // 提取详细的错误信息
    if (err.response?.data?.message) {
      errorMessage.value = err.response.data.message
    } else if (err.message) {
      errorMessage.value = err.message
    } else {
      errorMessage.value = '网络连接失败,请检查网络后重试'
    }
  } finally {
    loading.value = false
  }
}

function retryGenerate() {
  fetchExtensions()
}

onMounted(() => {
  fetchExtensions()
})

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
.weak-tags { margin-bottom: 16px; }
.tag-label { font-size: 14px; color: var(--gray-600); margin-bottom: 8px; }
.tag-list { display: flex; flex-wrap: wrap; gap: 8px; }
.kp-tag {
  padding: 4px 12px;
  background: #fef3c7;
  color: #92400e;
  border-radius: 20px;
  font-size: 13px;
  font-weight: 500;
}

.extension-frame-wrapper {
  padding: 0;
  overflow: hidden;
  margin-bottom: 24px;
}
.extension-iframe {
  width: 100%;
  min-height: 500px;
  border: none;
  display: block;
}

.resources-section { margin-bottom: 24px; }
.resources-section h3 { font-size: 18px; margin-bottom: 16px; }
.resource-card {
  background: var(--gray-50);
  border-radius: var(--radius-sm);
  padding: 16px;
  margin-bottom: 12px;
  border-left: 3px solid var(--primary);
}
.resource-card h4 { font-size: 16px; color: var(--primary); margin-bottom: 6px; }
.res-desc { font-size: 14px; color: var(--gray-600); margin-bottom: 10px; }
.res-block { margin-top: 10px; }
.res-block h5 { font-size: 14px; font-weight: 600; margin-bottom: 6px; }
.res-block ul {
  list-style: disc;
  padding-left: 20px;
  font-size: 14px;
  color: var(--gray-700);
}
.res-block li { margin-bottom: 4px; }
.next-steps { display: flex; flex-wrap: wrap; gap: 6px; }
.next-tag {
  padding: 3px 10px;
  background: #ede9fe;
  color: #6d28d9;
  border-radius: 12px;
  font-size: 13px;
}

.empty-state {
  text-align: center;
  padding: 60px 40px;
  color: var(--gray-600);
}
.empty-state h3 {
  font-size: 20px;
  color: var(--gray-800);
  margin-bottom: 12px;
}
.error-icon {
  font-size: 48px;
  margin-bottom: 16px;
}
.error-message {
  font-size: 15px;
  color: var(--gray-600);
  margin-bottom: 24px;
  line-height: 1.6;
  max-width: 500px;
  margin-left: auto;
  margin-right: auto;
}
.error-actions {
  display: flex;
  gap: 12px;
  justify-content: center;
  flex-wrap: wrap;
}

.bottom-actions {
  display: flex;
  gap: 16px;
  justify-content: center;
  padding-bottom: 32px;
}
</style>
