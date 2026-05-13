<template>
  <div class="page-container">
    <div class="header-row">
      <button class="btn-back" @click="router.back()">← 返回</button>
      <h1 class="page-title" style="margin:0">🕸️ 知识图谱</h1>
      <div class="controls">
        <select v-model="selectedChapter" class="chapter-select">
          <option value="">全部章节</option>
          <option v-for="cat in categories" :key="cat.name" :value="cat.name">{{ cat.name }}</option>
        </select>
      </div>
    </div>

    <div class="graph-tip">
      点击节点查看知识点详情 · 滚轮缩放 · 拖拽移动 · 下拉筛选章节
    </div>

    <div v-if="loading" class="loading-box">
      <span class="spinner"></span> 加载知识图谱中...
    </div>

    <div v-else class="graph-wrapper">
      <v-chart
        class="graph-chart"
        :option="chartOption"
        autoresize
        @click="onNodeClick"
      />
    </div>

    <!-- 知识点详情抽屉 -->
    <transition name="drawer">
      <div v-if="selected" class="detail-drawer">
        <div class="drawer-header">
          <div class="drawer-title-row">
            <span class="detail-chapter-tag">{{ selected.chapter }}</span>
            <button class="detail-close" @click="selected = null">✕</button>
          </div>
          <h2 class="detail-name">{{ selected.name }}</h2>
          <p class="detail-desc">{{ selected.description }}</p>
        </div>

        <div class="drawer-body">
          <div v-if="selected.detail" class="detail-content" v-html="renderedDetail"></div>
          <div v-else class="detail-loading">
            <span class="spinner"></span> 详细解释尚未生成...
          </div>
        </div>
      </div>
    </transition>

    <!-- 遮罩层（点击关闭抽屉） -->
    <div v-if="selected" class="drawer-mask" @click="selected = null"></div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { marked } from 'marked'
import katex from 'katex'
import 'katex/dist/katex.min.css'
import api from '@/api/index.js'
import { useAuthStore } from '@/store/auth.js'

const router = useRouter()
const route = useRoute()
const auth = useAuthStore()
const loading = ref(true)
const allNodes = ref([])
const allEdges = ref([])
const categories = ref([])
const selected = ref(null)
const selectedChapter = ref(route.query.chapter || '')

// ── Marked 配置：自定义渲染器 ───────────────────────────────────────────────
const renderer = new marked.Renderer()
marked.setOptions({ renderer, breaks: true })

// 渲染 LaTeX：先替换 $$...$$ 和 $...$ 再交给 marked
function renderMarkdownWithLatex(src) {
  if (!src) return ''
  // 块公式 $$...$$ → <span class="katex-block">
  src = src.replace(/\$\$([\s\S]+?)\$\$/g, (_, tex) => {
    try {
      return `<div class="katex-block">${katex.renderToString(tex.trim(), { displayMode: true, throwOnError: false })}</div>`
    } catch { return `<code>$$${tex}$$</code>` }
  })
  // 行内公式 $...$
  src = src.replace(/\$([^\n$]+?)\$/g, (_, tex) => {
    try {
      return katex.renderToString(tex.trim(), { displayMode: false, throwOnError: false })
    } catch { return `<code>$${tex}$</code>` }
  })
  return marked.parse(src)
}

const renderedDetail = computed(() =>
  selected.value ? renderMarkdownWithLatex(selected.value.detail) : ''
)

onMounted(async () => {
  try {
    const res = await api.get('/knowledge-graph')
    allNodes.value = res.nodes
    allEdges.value = res.edges
    categories.value = res.categories
  } finally {
    loading.value = false
  }
})

const visibleNodes = computed(() => {
  if (!selectedChapter.value) return allNodes.value
  return allNodes.value.filter(n => n.chapter === selectedChapter.value)
})

const visibleNodeIds = computed(() => new Set(visibleNodes.value.map(n => n.id)))

const visibleEdges = computed(() => {
  if (!selectedChapter.value) return allEdges.value
  return allEdges.value.filter(
    e => visibleNodeIds.value.has(e.source) && visibleNodeIds.value.has(e.target)
  )
})

const visibleCategories = computed(() => {
  if (!selectedChapter.value) return categories.value
  return categories.value.filter(c => c.name === selectedChapter.value)
})

const chartOption = computed(() => ({
  backgroundColor: '#fafbfc',
  tooltip: {
    trigger: 'item',
    formatter: (params) => {
      if (params.dataType === 'node') {
        return `<b>${params.data.name}</b><br/><span style="color:#888">${params.data.chapter}</span>`
      }
      return ''
    },
  },
  legend: {
    type: 'scroll',
    orient: 'vertical',
    right: 16,
    top: 20,
    bottom: 20,
    data: visibleCategories.value.map(c => c.name),
    textStyle: { fontSize: 12, color: '#444' },
    pageIconSize: 12,
  },
  series: [
    {
      type: 'graph',
      layout: 'force',
      roam: true,
      draggable: true,
      animation: true,
      categories: visibleCategories.value,
      data: visibleNodes.value.map(n => ({
        ...n,
        category: visibleCategories.value.findIndex(c => c.name === n.chapter),
      })),
      links: visibleEdges.value.map(e => ({
        source: e.source,
        target: e.target,
        lineStyle: {
          color: e.type === 'parent' ? '#5470c6' : '#aaa',
          width: e.type === 'parent' ? 2 : 1,
          type: e.type === 'related' ? 'dashed' : 'solid',
        },
      })),
      force: {
        repulsion: selectedChapter.value ? 200 : 120,
        edgeLength: selectedChapter.value ? 120 : 80,
        gravity: 0.1,
        layoutAnimation: true,
      },
      label: {
        show: true,
        position: 'right',
        fontSize: 11,
        color: '#333',
        formatter: (params) => {
          const name = params.data.name
          return name.length > 10 ? name.slice(0, 9) + '…' : name
        },
      },
      emphasis: {
        focus: 'adjacency',
        label: { show: true, fontSize: 13, fontWeight: 'bold' },
        lineStyle: { width: 3 },
      },
      edgeSymbol: ['none', 'arrow'],
      edgeSymbolSize: 8,
      lineStyle: { opacity: 0.7 },
    },
  ],
}))

function onNodeClick(params) {
  if (params.dataType === 'node') {
    const raw = allNodes.value.find(n => n.id === params.data.id)
    selected.value = raw || null
    // 学生端点击记录热度（教师端不记录）
    if (raw && auth.isStudent) {
      api.post('/knowledge-graph/click', { kp_id: raw.id }).catch(() => {})
    }
  }
}
</script>

<style scoped>
.header-row {
  display: flex;
  align-items: center;
  gap: 16px;
  margin-bottom: 8px;
  flex-wrap: wrap;
}
.btn-back {
  background: none;
  border: 1px solid var(--gray-300);
  border-radius: var(--radius-sm);
  padding: 6px 14px;
  cursor: pointer;
  font-size: 14px;
  color: var(--gray-700);
  white-space: nowrap;
}
.btn-back:hover { background: var(--gray-100); }
.controls { margin-left: auto; }
.chapter-select {
  padding: 6px 12px;
  border: 1px solid var(--gray-300);
  border-radius: var(--radius-sm);
  font-size: 14px;
  background: white;
  color: var(--gray-800);
  cursor: pointer;
}
.graph-tip {
  font-size: 13px;
  color: var(--gray-500);
  margin-bottom: 12px;
}
.loading-box {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 60px;
  justify-content: center;
  font-size: 16px;
  color: var(--gray-500);
}
.spinner {
  width: 20px; height: 20px;
  border: 3px solid var(--gray-200);
  border-top-color: var(--primary);
  border-radius: 50%;
  animation: spin 0.8s linear infinite;
  display: inline-block;
}
@keyframes spin { to { transform: rotate(360deg); } }

.graph-wrapper {
  background: white;
  border-radius: var(--radius);
  border: 1px solid var(--gray-200);
  overflow: hidden;
}
.graph-chart {
  width: 100%;
  height: 72vh;
  min-height: 480px;
}

/* ── 抽屉遮罩 ── */
.drawer-mask {
  position: fixed;
  inset: 0;
  background: rgba(0,0,0,0.25);
  z-index: 199;
}

/* ── 右侧抽屉 ── */
.detail-drawer {
  position: fixed;
  top: 0;
  right: 0;
  width: 480px;
  max-width: 92vw;
  height: 100vh;
  background: white;
  box-shadow: -4px 0 32px rgba(0,0,0,0.15);
  z-index: 200;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.drawer-header {
  padding: 24px 24px 16px;
  border-bottom: 1px solid var(--gray-200);
  flex-shrink: 0;
}
.drawer-title-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 10px;
}
.detail-chapter-tag {
  font-size: 12px;
  background: #ede9fe;
  color: var(--primary);
  padding: 3px 12px;
  border-radius: 20px;
  font-weight: 500;
}
.detail-close {
  background: none;
  border: none;
  font-size: 20px;
  cursor: pointer;
  color: var(--gray-400);
  line-height: 1;
  padding: 0 4px;
}
.detail-close:hover { color: var(--gray-800); }
.detail-name {
  font-size: 20px;
  font-weight: 700;
  margin: 0 0 8px;
  color: var(--gray-900);
  line-height: 1.3;
}
.detail-desc {
  font-size: 13px;
  color: var(--gray-500);
  margin: 0;
  line-height: 1.6;
}

.drawer-body {
  flex: 1;
  overflow-y: auto;
  padding: 20px 24px 32px;
}

.detail-loading {
  display: flex;
  align-items: center;
  gap: 10px;
  color: var(--gray-400);
  font-size: 14px;
  padding: 40px 0;
  justify-content: center;
}

/* ── Markdown 内容样式 ── */
.detail-content {
  font-size: 14px;
  line-height: 1.8;
  color: var(--gray-800);
}

/* 抽屉进出动画 */
.drawer-enter-active, .drawer-leave-active {
  transition: transform 0.28s cubic-bezier(0.4, 0, 0.2, 1);
}
.drawer-enter-from, .drawer-leave-to {
  transform: translateX(100%);
}
</style>

<!-- 全局样式：Markdown 内容渲染 -->
<style>
.detail-content h1, .detail-content h2, .detail-content h3 {
  font-weight: 700;
  margin: 16px 0 8px;
  color: #1a1a2e;
}
.detail-content h3 { font-size: 15px; }
.detail-content p { margin: 8px 0; }
.detail-content ul, .detail-content ol {
  padding-left: 20px;
  margin: 8px 0;
}
.detail-content li { margin: 4px 0; }
.detail-content strong { color: #1e3a8a; font-weight: 600; }
.detail-content code {
  background: #f1f5f9;
  padding: 1px 5px;
  border-radius: 4px;
  font-family: 'Fira Code', 'Courier New', monospace;
  font-size: 13px;
  color: #c026d3;
}
.detail-content pre {
  background: #1e293b;
  color: #e2e8f0;
  border-radius: 8px;
  padding: 14px 16px;
  overflow-x: auto;
  margin: 12px 0;
}
.detail-content pre code {
  background: none;
  color: inherit;
  padding: 0;
  font-size: 13px;
}
.detail-content blockquote {
  border-left: 3px solid #6366f1;
  margin: 12px 0;
  padding: 6px 14px;
  color: #64748b;
  background: #f8fafc;
  border-radius: 0 6px 6px 0;
}
.katex-block {
  overflow-x: auto;
  padding: 10px 0;
  text-align: center;
}
.detail-content .katex { font-size: 1.05em; }
</style>
