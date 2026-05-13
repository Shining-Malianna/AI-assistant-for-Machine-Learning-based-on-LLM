<template>
  <div class="page-container">
    <h1 class="page-title">📚 选择练习模式</h1>

    <div class="mode-grid">
      <!-- 综合练习卡片 -->
      <div class="mode-card comprehensive" @click="startComprehensive">
        <div class="mode-icon">🎯</div>
        <h3>综合练习</h3>
        <p>从每个章节随机抽取题目，总计约50题，全面测试你的知识掌握情况</p>
        <span class="badge">推荐</span>
      </div>

      <!-- 章节练习标题 -->
      <div class="chapter-header">
        <h3>按章节练习</h3>
        <p>选择一个章节，集中训练该章节知识点</p>
      </div>
    </div>

    <!-- 加载状态 -->
    <div v-if="loading" class="loading-box">
      <div class="spinner"></div>
      <p>正在加载章节列表...</p>
    </div>

    <!-- 章节列表 -->
    <div v-else class="chapter-grid">
      <div
        v-for="(chapter, idx) in chapters"
        :key="chapter"
        class="chapter-card"
        @click="startChapter(chapter)"
      >
        <div class="chapter-num">{{ idx + 1 }}</div>
        <div class="chapter-info">
          <h4>{{ chapter }}</h4>
          <p>共 10 题</p>
        </div>
        <span class="arrow">→</span>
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
import { getChapters } from '@/api/student.js'

const router = useRouter()
const chapters = ref([])
const loading = ref(true)

onMounted(async () => {
  try {
    const res = await getChapters()
    chapters.value = res.chapters
  } catch (err) {
    alert('获取章节列表失败：' + (err?.message || '未知错误'))
  } finally {
    loading.value = false
  }
})

function startChapter(chapter) {
  router.push({ name: 'quiz', query: { mode: 'chapter', chapter } })
}

function startComprehensive() {
  router.push({ name: 'quiz', query: { mode: 'comprehensive' } })
}
</script>

<style scoped>
.mode-grid { margin-bottom: 24px; }

.mode-card {
  background: linear-gradient(135deg, #4f46e5, #7c3aed);
  color: white;
  border-radius: var(--radius);
  padding: 28px;
  cursor: pointer;
  transition: all 0.25s;
  position: relative;
  overflow: hidden;
  margin-bottom: 28px;
}
.mode-card:hover { transform: translateY(-3px); box-shadow: var(--shadow-lg); }
.mode-icon { font-size: 36px; margin-bottom: 10px; }
.mode-card h3 { font-size: 20px; margin-bottom: 8px; }
.mode-card p { font-size: 14px; opacity: 0.9; }
.badge {
  position: absolute;
  top: 16px;
  right: 16px;
  background: rgba(255,255,255,0.2);
  padding: 4px 12px;
  border-radius: 20px;
  font-size: 12px;
  font-weight: 600;
}

.chapter-header { margin-bottom: 16px; }
.chapter-header h3 { font-size: 18px; margin-bottom: 4px; }
.chapter-header p { font-size: 14px; color: var(--gray-600); }

.loading-box { text-align: center; padding: 40px; color: var(--gray-600); }
.loading-box .spinner { margin: 0 auto 12px; }

.chapter-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(280px, 1fr));
  gap: 12px;
}
.chapter-card {
  display: flex;
  align-items: center;
  gap: 14px;
  background: white;
  border-radius: var(--radius-sm);
  padding: 16px;
  cursor: pointer;
  border: 1.5px solid var(--gray-200);
  transition: all 0.2s;
}
.chapter-card:hover {
  border-color: var(--primary);
  background: #f5f3ff;
}
.chapter-num {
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
.chapter-info { flex: 1; }
.chapter-info h4 { font-size: 15px; margin-bottom: 2px; }
.chapter-info p { font-size: 13px; color: var(--gray-600); }
.arrow { color: var(--gray-300); font-size: 18px; }

.bottom-actions { margin-top: 32px; }
</style>
