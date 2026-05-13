<template>
  <div class="page-container">
    <div class="header-row">
      <button class="btn-back" @click="router.back()">← 返回</button>
      <h1 class="page-title" style="margin:0">🕸️ 知识图谱</h1>
      <div class="controls">
        <!-- 视图切换 -->
        <div class="view-toggle">
          <button
            class="toggle-btn"
            :class="{ active: viewMode === 'graph' }"
            @click="viewMode = 'graph'"
          >关系图谱</button>
          <button
            class="toggle-btn"
            :class="{ active: viewMode === 'heatmap' }"
            @click="switchToHeatmap"
          >🔥 热力图</button>
        </div>
        <!-- 章节筛选（仅关系图谱模式显示） -->
        <select v-if="viewMode === 'graph'" v-model="selectedChapter" class="chapter-select">
          <option value="">全部章节</option>
          <option v-for="cat in categories" :key="cat.name" :value="cat.name">{{ cat.name }}</option>
        </select>
      </div>
    </div>

    <!-- ── 关系图谱模式 ── -->
    <template v-if="viewMode === 'graph'">
      <div class="graph-tip">
        点击节点查看知识点详情 · 滚轮缩放 · 拖拽移动 · 下拉筛选章节
      </div>

      <div v-if="loadingGraph" class="loading-box">
        <span class="spinner"></span> 加载知识图谱中...
      </div>

      <div v-else class="graph-wrapper">
        <v-chart class="graph-chart" :option="graphOption" autoresize @click="onNodeClick" />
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
      <div v-if="selected" class="drawer-mask" @click="selected = null"></div>
    </template>

    <!-- ── 热力图模式 ── -->
    <template v-else>
      <div v-if="loadingHeat" class="loading-box">
        <span class="spinner"></span> 加载热度数据中...
      </div>

      <template v-else>
        <!-- 章节热度总览柱状图 -->
        <div class="card heat-card">
          <h3 class="section-title">📊 各章节热度总览</h3>
          <p class="heat-tip">热度 = 学生点击该章节知识点的总次数</p>
          <div class="chapter-chart-wrap">
            <v-chart class="chapter-chart" :option="chapterBarOption" autoresize />
          </div>
        </div>

        <!-- 知识点热度明细 -->
        <div class="card heat-card">
          <div class="detail-header">
            <h3 class="section-title">🔍 知识点热度明细</h3>
            <select v-model="heatChapter" class="chapter-select">
              <option value="">全部章节</option>
              <option v-for="ch in heatChapters" :key="ch.chapter" :value="ch.chapter">
                {{ ch.chapter }}
              </option>
            </select>
          </div>
          <div class="kp-chart-wrap">
            <v-chart class="kp-chart" :option="kpBarOption" autoresize />
          </div>
        </div>
      </template>
    </template>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { marked } from 'marked'
import katex from 'katex'
import 'katex/dist/katex.min.css'
import api from '@/api/index.js'

const router = useRouter()
const route = useRoute()

// ── 视图模式 ────────────────────────────────────────────────────────────────
const viewMode = ref('graph')  // 'graph' | 'heatmap'

// ── 关系图谱数据 ────────────────────────────────────────────────────────────
const loadingGraph = ref(true)
const allNodes = ref([])
const allEdges = ref([])
const categories = ref([])
const selected = ref(null)
const selectedChapter = ref(route.query.chapter || '')

// ── 热力图数据 ────────────────────────────────────────────────────────────
const loadingHeat = ref(false)
const heatLoaded = ref(false)
const heatChapters = ref([])   // [{chapter, total_clicks, kp_count}]
const heatKpList = ref([])     // [{kp_id, name, chapter, clicks}]
const heatChapter = ref('')    // 热力图章节筛选

// ── Markdown + LaTeX 渲染 ───────────────────────────────────────────────────
const renderer = new marked.Renderer()
marked.setOptions({ renderer, breaks: true })

function renderMarkdownWithLatex(src) {
  if (!src) return ''
  src = src.replace(/\$\$([\s\S]+?)\$\$/g, (_, tex) => {
    try {
      return `<div class="katex-block">${katex.renderToString(tex.trim(), { displayMode: true, throwOnError: false })}</div>`
    } catch { return `<code>$$${tex}$$</code>` }
  })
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

// ── 加载关系图谱 ────────────────────────────────────────────────────────────
onMounted(async () => {
  try {
    const res = await api.get('/knowledge-graph')
    allNodes.value = res.nodes
    allEdges.value = res.edges
    categories.value = res.categories
  } finally {
    loadingGraph.value = false
  }
})

// ── 切换到热力图（懒加载）──────────────────────────────────────────────────
async function switchToHeatmap() {
  viewMode.value = 'heatmap'
  if (heatLoaded.value) return
  loadingHeat.value = true
  try {
    const res = await api.get('/knowledge-graph/heatmap')
    heatChapters.value = res.chapters
    heatKpList.value = res.kp_list
    heatLoaded.value = true
  } finally {
    loadingHeat.value = false
  }
}

// ── 关系图谱计算属性 ─────────────────────────────────────────────────────────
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

const graphOption = computed(() => ({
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
  series: [{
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
  }],
}))

function onNodeClick(params) {
  if (params.dataType === 'node') {
    const raw = allNodes.value.find(n => n.id === params.data.id)
    selected.value = raw || null
    // 教师端不记录热度
  }
}

// ── 热力图：章节柱状图 ──────────────────────────────────────────────────────
const chapterBarOption = computed(() => {
  const sorted = [...heatChapters.value].sort((a, b) => b.total_clicks - a.total_clicks)
  const names = sorted.map(c => c.chapter)
  const vals = sorted.map(c => c.total_clicks)
  const maxVal = Math.max(...vals, 1)

  return {
    backgroundColor: '#fff',
    tooltip: {
      trigger: 'axis',
      formatter: (p) => {
        const d = sorted[p[0].dataIndex]
        return `${d.chapter}<br/>总热度：${d.total_clicks} 次<br/>知识点数：${d.kp_count}`
      }
    },
    grid: { left: 16, right: 24, top: 16, bottom: 60, containLabel: true },
    xAxis: {
      type: 'category',
      data: names,
      axisLabel: { rotate: 30, fontSize: 11, color: '#555', interval: 0 },
    },
    yAxis: {
      type: 'value',
      name: '点击次数',
      nameTextStyle: { fontSize: 11, color: '#888' },
    },
    series: [{
      type: 'bar',
      data: vals.map((v, i) => ({
        value: v,
        itemStyle: {
          color: {
            type: 'linear', x: 0, y: 0, x2: 0, y2: 1,
            colorStops: [
              { offset: 0, color: heatColor(v, maxVal, 0) },
              { offset: 1, color: heatColor(v, maxVal, 1) },
            ]
          },
          borderRadius: [4, 4, 0, 0],
        }
      })),
      label: { show: true, position: 'top', fontSize: 11 },
    }],
  }
})

// ── 热力图：知识点明细柱状图 ────────────────────────────────────────────────
const filteredKpList = computed(() => {
  const list = heatChapter.value
    ? heatKpList.value.filter(k => k.chapter === heatChapter.value)
    : heatKpList.value
  return [...list].sort((a, b) => b.clicks - a.clicks).slice(0, 40)
})

const kpBarOption = computed(() => {
  const list = filteredKpList.value
  const names = list.map(k => k.name.length > 8 ? k.name.slice(0, 7) + '…' : k.name)
  const vals = list.map(k => k.clicks)
  const maxVal = Math.max(...vals, 1)

  return {
    backgroundColor: '#fff',
    tooltip: {
      trigger: 'axis',
      formatter: (p) => {
        const k = list[p[0].dataIndex]
        return `${k.name}<br/>章节：${k.chapter}<br/>热度：${k.clicks} 次`
      }
    },
    grid: { left: 16, right: 24, top: 16, bottom: 80, containLabel: true },
    xAxis: {
      type: 'category',
      data: names,
      axisLabel: { rotate: 40, fontSize: 10, color: '#555', interval: 0 },
    },
    yAxis: {
      type: 'value',
      name: '点击次数',
      nameTextStyle: { fontSize: 11, color: '#888' },
    },
    series: [{
      type: 'bar',
      data: vals.map((v) => ({
        value: v,
        itemStyle: {
          color: {
            type: 'linear', x: 0, y: 0, x2: 0, y2: 1,
            colorStops: [
              { offset: 0, color: heatColor(v, maxVal, 0) },
              { offset: 1, color: heatColor(v, maxVal, 1) },
            ]
          },
          borderRadius: [4, 4, 0, 0],
        }
      })),
      label: { show: true, position: 'top', fontSize: 10 },
    }],
  }
})

/**
 * 根据热度值占比生成颜色（冷→热：蓝→黄→红）
 * @param v 当前值
 * @param max 最大值
 * @param shade 0=亮色顶端 1=暗色底端
 */
function heatColor(v, max, shade) {
  const ratio = max > 0 ? v / max : 0
  if (ratio < 0.33) {
    return shade === 0 ? '#60a5fa' : '#3b82f6'   // 蓝（低热）
  } else if (ratio < 0.66) {
    return shade === 0 ? '#fbbf24' : '#f59e0b'   // 黄（中热）
  } else {
    return shade === 0 ? '#f87171' : '#ef4444'   // 红（高热）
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
.controls {
  margin-left: auto;
  display: flex;
  align-items: center;
  gap: 12px;
  flex-wrap: wrap;
}

/* 视图切换 */
.view-toggle {
  display: flex;
  background: var(--gray-100);
  border-radius: 8px;
  padding: 3px;
}
.toggle-btn {
  padding: 6px 16px;
  border: none;
  border-radius: 6px;
  font-size: 13px;
  font-weight: 500;
  cursor: pointer;
  background: transparent;
  color: var(--gray-600);
  transition: all 0.2s;
  white-space: nowrap;
}
.toggle-btn.active {
  background: white;
  color: var(--primary);
  box-shadow: 0 1px 4px rgba(0,0,0,0.12);
}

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

/* 热力图 */
.heat-card { margin-bottom: 20px; }
.section-title { font-size: 17px; font-weight: 600; margin: 0 0 6px; }
.heat-tip { font-size: 13px; color: var(--gray-500); margin: 0 0 14px; }
.chapter-chart-wrap { height: 320px; }
.chapter-chart { width: 100%; height: 100%; }

.detail-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 14px;
  flex-wrap: wrap;
  gap: 10px;
}
.kp-chart-wrap { height: 340px; }
.kp-chart { width: 100%; height: 100%; }

/* 抽屉遮罩 */
.drawer-mask {
  position: fixed;
  inset: 0;
  background: rgba(0,0,0,0.25);
  z-index: 199;
}
/* 右侧抽屉 */
.detail-drawer {
  position: fixed;
  top: 0; right: 0;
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
  background: none; border: none;
  font-size: 20px; cursor: pointer;
  color: var(--gray-400); line-height: 1; padding: 0 4px;
}
.detail-close:hover { color: var(--gray-800); }
.detail-name { font-size: 20px; font-weight: 700; margin: 0 0 8px; color: var(--gray-900); line-height: 1.3; }
.detail-desc { font-size: 13px; color: var(--gray-500); margin: 0; line-height: 1.6; }
.drawer-body { flex: 1; overflow-y: auto; padding: 20px 24px 32px; }
.detail-loading {
  display: flex; align-items: center; gap: 10px;
  color: var(--gray-400); font-size: 14px;
  padding: 40px 0; justify-content: center;
}
.detail-content { font-size: 14px; line-height: 1.8; color: var(--gray-800); }
.drawer-enter-active, .drawer-leave-active {
  transition: transform 0.28s cubic-bezier(0.4, 0, 0.2, 1);
}
.drawer-enter-from, .drawer-leave-to { transform: translateX(100%); }
</style>

<!-- 全局 Markdown 样式 -->
<style>
.detail-content h1, .detail-content h2, .detail-content h3 {
  font-weight: 700; margin: 16px 0 8px; color: #1a1a2e;
}
.detail-content h3 { font-size: 15px; }
.detail-content p { margin: 8px 0; }
.detail-content ul, .detail-content ol { padding-left: 20px; margin: 8px 0; }
.detail-content li { margin: 4px 0; }
.detail-content strong { color: #1e3a8a; font-weight: 600; }
.detail-content code {
  background: #f1f5f9; padding: 1px 5px; border-radius: 4px;
  font-family: 'Fira Code', 'Courier New', monospace; font-size: 13px; color: #c026d3;
}
.detail-content pre {
  background: #1e293b; color: #e2e8f0;
  border-radius: 8px; padding: 14px 16px; overflow-x: auto; margin: 12px 0;
}
.detail-content pre code { background: none; color: inherit; padding: 0; font-size: 13px; }
.detail-content blockquote {
  border-left: 3px solid #6366f1; margin: 12px 0; padding: 6px 14px;
  color: #64748b; background: #f8fafc; border-radius: 0 6px 6px 0;
}
.katex-block { overflow-x: auto; padding: 10px 0; text-align: center; }
.detail-content .katex { font-size: 1.05em; }
</style>
