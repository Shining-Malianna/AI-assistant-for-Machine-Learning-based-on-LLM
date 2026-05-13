<template>
  <div class="page-container">
    <h1 class="page-title">🎓 学生主页</h1>
    <p class="welcome-text">欢迎你，{{ auth.displayName }}！请选择要进行的操作：</p>

    <div class="action-grid">
      <!-- 开始练习 -->
      <div class="action-card" @click="router.push({ name: 'practice-select' })">
        <div class="action-icon">📝</div>
        <h3>开始练习</h3>
        <p>选择章节练习或综合练习，巩固机器学习知识</p>
      </div>

      <!-- 历史记录 -->
      <div class="action-card" @click="router.push({ name: 'history' })">
        <div class="action-icon">📊</div>
        <h3>历史记录</h3>
        <p>查看做题记录和历史学情报告</p>
      </div>

      <!-- 知识图谱 -->
      <div class="action-card" @click="router.push({ name: 'student-knowledge-graph' })">
        <div class="action-icon">🕸️</div>
        <h3>知识图谱</h3>
        <p>可视化探索机器学习知识点关系网络</p>
      </div>
    </div>

    <!-- 快速统计 -->
    <div class="stats-section card" v-if="stats">
      <h3 class="section-title">📈 学习概览</h3>
      <div class="stats-grid">
        <div class="stat-item">
          <span class="stat-value">{{ stats.total }}</span>
          <span class="stat-label">累计答题</span>
        </div>
        <div class="stat-item">
          <span class="stat-value correct">{{ stats.correct_count }}</span>
          <span class="stat-label">答对题数</span>
        </div>
        <div class="stat-item">
          <span class="stat-value wrong">{{ stats.wrong_count }}</span>
          <span class="stat-label">答错题数</span>
        </div>
        <div class="stat-item">
          <span class="stat-value">{{ stats.accuracy }}%</span>
          <span class="stat-label">正确率</span>
        </div>
      </div>
    </div>

    <!-- 提问助教 -->
    <div class="chat-section card" :class="{ 'chat-section--maximized': chatMaximized }">
      <div class="chat-header">
        <div>
          <h3 class="section-title">💬 提问助教</h3>
          <p class="chat-desc">
            {{ chatMode === 'rag'
              ? 'RAG 模式：检索知识库 + qwen:7b 精准回答'
              : 'LoRA 模式：领域微调 Qwen2-1.5B 直接生成' }}
          </p>
        </div>
        <div class="chat-header-actions">
          <!-- RAG / LoRA 模式切换 -->
          <div class="mode-switch">
            <button
              class="mode-btn"
              :class="{ 'mode-btn--active': chatMode === 'rag' }"
              @click="switchMode('rag')"
              title="RAG：检索知识库 + qwen:7b"
            >RAG</button>
            <button
              class="mode-btn"
              :class="{ 'mode-btn--active': chatMode === 'lora' }"
              @click="switchMode('lora')"
              title="LoRA：微调 Qwen2-1.5B"
            >LoRA</button>
          </div>
          <!-- 最大化按钮 -->
          <button class="btn-maximize" @click="chatMaximized = !chatMaximized" :title="chatMaximized ? '还原' : '最大化'">
            <svg v-if="!chatMaximized" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
              <polyline points="15 3 21 3 21 9"/>
              <polyline points="9 21 3 21 3 15"/>
              <line x1="21" y1="3" x2="14" y2="10"/>
              <line x1="3" y1="21" x2="10" y2="14"/>
            </svg>
            <svg v-else viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
              <polyline points="4 14 10 14 10 20"/>
              <polyline points="20 10 14 10 14 4"/>
              <line x1="10" y1="14" x2="3" y2="21"/>
              <line x1="21" y1="3" x2="14" y2="10"/>
            </svg>
          </button>
        </div>
      </div>

      <!-- 对话记录 -->
      <div class="chat-messages" ref="messagesEl">
        <div v-if="chatHistory.length === 0" class="chat-empty">
          还没有提问记录，快来提问吧！
        </div>
        <div
          v-for="msg in chatHistory"
          :key="msg.id"
          class="chat-msg"
          :class="msg.role === 'user' ? 'chat-msg--user' : 'chat-msg--assistant'"
        >
          <div class="chat-bubble">
            <div class="chat-role-row">
              <span class="chat-role">{{ msg.role === 'user' ? '我' : '助教' }}</span>
              <!-- 助教消息显示模式标签 -->
              <span v-if="msg.role === 'assistant' && msg.mode" class="mode-badge"
                :class="msg.mode === 'rag' ? 'mode-badge--rag' : 'mode-badge--lora'">
                {{ msg.mode === 'rag' ? 'RAG' : 'LoRA' }}
              </span>
            </div>
            <!-- 用户消息纯文本，助教消息渲染 Markdown -->
            <div
              v-if="msg.role === 'user'"
              class="chat-content"
              v-text="msg.content"
            ></div>
            <div
              v-else
              class="chat-content chat-content--md"
              v-html="renderMd(msg.content)"
            ></div>
            <!-- 知识点来源标签（RAG 模式） -->
            <div v-if="msg.sources && msg.sources.length" class="chat-sources">
              <span class="sources-label">📚 参考知识点：</span>
              <span v-for="s in msg.sources" :key="s" class="source-tag">{{ s }}</span>
            </div>
            <span class="chat-time">{{ msg.created_at }}</span>
          </div>
        </div>
        <!-- "正在思考"占位 -->
        <div v-if="thinking" class="chat-msg chat-msg--assistant">
          <div class="chat-bubble">
            <span class="chat-role">助教</span>
            <div class="chat-content thinking">
              <span class="dot-blink">●</span>
              {{ chatMode === 'rag' ? '正在检索知识库并思考中…' : '正在调用 LoRA 模型生成中…' }}
            </div>
          </div>
        </div>
      </div>

      <!-- 输入区域 -->
      <div class="chat-input-row">
        <textarea
          v-model="question"
          class="chat-textarea"
          placeholder="输入你的机器学习问题，按 Ctrl+Enter 发送"
          rows="3"
          :disabled="thinking"
          @keydown.ctrl.enter.prevent="sendQuestion"
        ></textarea>
        <button class="btn-send" @click="sendQuestion" :disabled="thinking || !question.trim()">
          {{ thinking ? '回答中…' : '发送' }}
        </button>
      </div>
      <div v-if="chatError" class="chat-error">{{ chatError }}</div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted, nextTick } from 'vue'
import { useRouter } from 'vue-router'
import { useAuthStore } from '@/store/auth.js'
import { getHistory, askAssistant, getChatHistory } from '@/api/student.js'
import { marked } from 'marked'

// 配置 marked：sanitize=false 配合 DOMPurify 可选，此处仅开启 gfm+breaks
marked.setOptions({ gfm: true, breaks: true })

const router = useRouter()
const auth = useAuthStore()
const stats = ref(null)

const chatHistory = ref([])
const question = ref('')
const thinking = ref(false)
const chatError = ref('')
const messagesEl = ref(null)
const chatMaximized = ref(false)
const chatMode = ref('rag')  // 'rag' | 'lora'

function switchMode(mode) {
  chatMode.value = mode
}

function renderMd(text) {
  return marked.parse(text || '')
}

onMounted(async () => {
  try {
    const res = await getHistory()
    stats.value = res.stats
  } catch { /* 首次使用，无历史数据 */ }

  try {
    const res = await getChatHistory()
    chatHistory.value = res.history || []
    scrollToBottom()
  } catch { /* 忽略 */ }
})

async function sendQuestion() {
  const q = question.value.trim()
  if (!q || thinking.value) return

  const now = new Date().toLocaleString('zh-CN', { hour12: false })
  chatHistory.value.push({ id: Date.now(), role: 'user', content: q, created_at: now })
  question.value = ''
  chatError.value = ''
  thinking.value = true
  scrollToBottom()

  try {
    const res = await askAssistant(q, chatMode.value)
    if (res.success) {
      chatHistory.value.push({
        id: Date.now() + 1,
        role: 'assistant',
        content: res.answer,
        sources: res.sources || [],
        mode: res.mode || chatMode.value,
        created_at: new Date().toLocaleString('zh-CN', { hour12: false })
      })
    } else {
      chatError.value = res.message || '助教回答失败'
    }
  } catch (e) {
    chatError.value = '网络错误，请稍后重试'
  } finally {
    thinking.value = false
    scrollToBottom()
  }
}

function scrollToBottom() {
  nextTick(() => {
    if (messagesEl.value) {
      messagesEl.value.scrollTop = messagesEl.value.scrollHeight
    }
  })
}
</script>

<style scoped>
.welcome-text {
  font-size: 16px;
  color: var(--gray-600);
  margin-bottom: 28px;
}
.action-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(260px, 1fr));
  gap: 20px;
  margin-bottom: 32px;
}
.action-card {
  background: white;
  border-radius: var(--radius);
  padding: 28px;
  text-align: center;
  cursor: pointer;
  border: 2px solid var(--gray-200);
  transition: all 0.25s;
}
.action-card:hover {
  border-color: var(--primary);
  box-shadow: var(--shadow-lg);
  transform: translateY(-4px);
}
.action-icon { font-size: 40px; margin-bottom: 12px; }
.action-card h3 { font-size: 18px; margin-bottom: 8px; color: var(--gray-900); }
.action-card p { font-size: 14px; color: var(--gray-600); }

.section-title { font-size: 18px; font-weight: 600; margin-bottom: 16px; }
.stats-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 16px;
}
.stat-item {
  text-align: center;
  padding: 12px;
  background: var(--gray-50);
  border-radius: var(--radius-sm);
}
.stat-value {
  display: block;
  font-size: 28px;
  font-weight: 700;
  color: var(--primary);
}
.stat-value.correct { color: var(--success); }
.stat-value.wrong { color: var(--danger); }
.stat-label {
  font-size: 13px;
  color: var(--gray-600);
  margin-top: 4px;
  display: block;
}

/* 提问助教 */
.chat-section {
  margin-top: 32px;
  transition: all 0.3s ease;
}
.chat-section--maximized {
  position: fixed;
  inset: 0;
  margin: 0;
  border-radius: 0;
  z-index: 1000;
  display: flex;
  flex-direction: column;
  padding: 24px 28px;
  overflow: hidden;
}
.chat-section--maximized .chat-messages {
  flex: 1;
  height: auto;
}
.chat-header {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 0;
}
.chat-header .section-title {
  margin-bottom: 4px;
}
.chat-header-actions {
  display: flex;
  align-items: center;
  gap: 10px;
  flex-shrink: 0;
}

/* RAG / LoRA 模式切换 */
.mode-switch {
  display: flex;
  border: 1px solid var(--gray-200);
  border-radius: var(--radius-sm);
  overflow: hidden;
}
.mode-btn {
  padding: 5px 14px;
  font-size: 13px;
  font-weight: 600;
  background: white;
  border: none;
  cursor: pointer;
  color: var(--gray-500);
  transition: background 0.15s, color 0.15s;
}
.mode-btn + .mode-btn {
  border-left: 1px solid var(--gray-200);
}
.mode-btn--active {
  background: var(--primary);
  color: white;
}
.mode-btn:not(.mode-btn--active):hover {
  background: var(--gray-100);
}

/* 消息角色行（含模式标签） */
.chat-role-row {
  display: flex;
  align-items: center;
  gap: 6px;
}
.mode-badge {
  font-size: 10px;
  font-weight: 700;
  padding: 1px 6px;
  border-radius: 8px;
  letter-spacing: 0.5px;
}
.mode-badge--rag {
  background: #e8f4fd;
  color: #1a6fb3;
  border: 1px solid #b3d7f5;
}
.mode-badge--lora {
  background: #fef3e2;
  color: #b45309;
  border: 1px solid #fcd68a;
}

.btn-maximize {
  flex-shrink: 0;
  width: 32px;
  height: 32px;
  padding: 6px;
  background: var(--gray-100);
  border: 1px solid var(--gray-200);
  border-radius: var(--radius-sm);
  cursor: pointer;
  color: var(--gray-500);
  display: flex;
  align-items: center;
  justify-content: center;
  transition: background 0.15s, color 0.15s;
  margin-top: 2px;
}
.btn-maximize:hover {
  background: var(--primary);
  color: white;
  border-color: var(--primary);
}
.btn-maximize svg {
  width: 16px;
  height: 16px;
  stroke-linecap: round;
  stroke-linejoin: round;
}
.chat-desc {
  font-size: 14px;
  color: var(--gray-500);
  margin-bottom: 0;
}
.chat-messages {
  height: 360px;
  overflow-y: auto;
  border: 1px solid var(--gray-200);
  border-radius: var(--radius-sm);
  padding: 16px;
  background: var(--gray-50);
  display: flex;
  flex-direction: column;
  gap: 12px;
  margin-top: 16px;
  margin-bottom: 14px;
}
.chat-empty {
  text-align: center;
  color: var(--gray-400);
  font-size: 14px;
  margin: auto;
}
.chat-msg {
  display: flex;
}
.chat-msg--user {
  justify-content: flex-end;
}
.chat-msg--assistant {
  justify-content: flex-start;
}
.chat-bubble {
  max-width: 72%;
  display: flex;
  flex-direction: column;
  gap: 4px;
}
.chat-role {
  font-size: 12px;
  font-weight: 600;
  color: var(--gray-500);
}
.chat-msg--user .chat-role {
  text-align: right;
}
.chat-content {
  background: white;
  border: 1px solid var(--gray-200);
  border-radius: var(--radius-sm);
  padding: 10px 14px;
  font-size: 14px;
  line-height: 1.65;
  white-space: pre-wrap;
  word-break: break-word;
  color: var(--gray-800);
}
.chat-msg--user .chat-content {
  background: var(--primary);
  color: white;
  border-color: var(--primary);
}
.chat-content.thinking {
  color: var(--gray-400);
  font-style: italic;
}

/* Markdown 渲染样式 */
.chat-content--md {
  line-height: 1.7;
}
.chat-content--md :deep(p) { margin: 0 0 8px; }
.chat-content--md :deep(p:last-child) { margin-bottom: 0; }
.chat-content--md :deep(h1),
.chat-content--md :deep(h2),
.chat-content--md :deep(h3) {
  font-size: 14px;
  font-weight: 700;
  margin: 10px 0 4px;
}
.chat-content--md :deep(ul),
.chat-content--md :deep(ol) {
  margin: 4px 0 8px;
  padding-left: 20px;
}
.chat-content--md :deep(li) { margin-bottom: 2px; }
.chat-content--md :deep(code) {
  background: var(--gray-100);
  border-radius: 3px;
  padding: 1px 5px;
  font-size: 12px;
  font-family: 'Courier New', monospace;
}
.chat-content--md :deep(pre) {
  background: var(--gray-100);
  border-radius: 6px;
  padding: 10px 12px;
  overflow-x: auto;
  margin: 8px 0;
}
.chat-content--md :deep(pre code) {
  background: none;
  padding: 0;
}
.chat-content--md :deep(strong) { font-weight: 700; }
.chat-content--md :deep(blockquote) {
  border-left: 3px solid var(--primary);
  margin: 6px 0;
  padding-left: 10px;
  color: var(--gray-600);
}

/* 知识点来源标签 */
.chat-sources {
  margin-top: 8px;
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 6px;
}
.sources-label {
  font-size: 11px;
  color: var(--gray-500);
}
.source-tag {
  display: inline-block;
  background: #e8f4fd;
  color: #1a6fb3;
  border: 1px solid #b3d7f5;
  border-radius: 12px;
  padding: 2px 10px;
  font-size: 11px;
  line-height: 1.6;
}

/* 打点动画 */
@keyframes blink {
  0%, 100% { opacity: 1; }
  50% { opacity: 0.2; }
}
.dot-blink { animation: blink 1.2s ease-in-out infinite; }
.chat-time {
  font-size: 11px;
  color: var(--gray-400);
}
.chat-msg--user .chat-time {
  text-align: right;
}

.chat-input-row {
  display: flex;
  gap: 10px;
  align-items: flex-end;
}
.chat-textarea {
  flex: 1;
  resize: none;
  border: 1px solid var(--gray-300);
  border-radius: var(--radius-sm);
  padding: 10px 12px;
  font-size: 14px;
  font-family: inherit;
  line-height: 1.5;
  outline: none;
  transition: border-color 0.2s;
}
.chat-textarea:focus {
  border-color: var(--primary);
}
.chat-textarea:disabled {
  background: var(--gray-100);
  color: var(--gray-400);
}
.btn-send {
  padding: 10px 22px;
  background: var(--primary);
  color: white;
  border: none;
  border-radius: var(--radius-sm);
  font-size: 14px;
  font-weight: 600;
  cursor: pointer;
  transition: opacity 0.2s;
  white-space: nowrap;
  height: fit-content;
}
.btn-send:hover:not(:disabled) {
  opacity: 0.85;
}
.btn-send:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}
.chat-error {
  margin-top: 8px;
  color: var(--danger);
  font-size: 13px;
}
</style>
