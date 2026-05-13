<template>
  <!-- 单题卡片组件：展示题目内容和选项 -->
  <div class="question-card" :class="{ answered: userAnswer !== null }">
    <!-- 题目头部信息 -->
    <div class="q-header">
      <span class="q-num">第 {{ index + 1 }} 题</span>
      <span class="q-chapter">{{ question.chapter }}</span>
      <span class="q-difficulty" :class="`diff-${question.difficulty}`">
        {{ difficultyLabel }}
      </span>
      <span v-if="userAnswer !== null" class="q-status" :class="statusClass">
        {{ isCorrect ? '✓ 正确' : '✗ 错误' }}
      </span>
    </div>

    <!-- 题目正文 -->
    <p class="q-text">{{ question.question_text }}</p>

    <!-- 选项列表 -->
    <div class="options-list">
      <label
        v-for="(option, i) in question.options"
        :key="i"
        class="option-item"
        :class="optionClass(optionKey(i))"
      >
        <input
          type="radio"
          :name="`q-${question.question_id}`"
          :value="optionKey(i)"
          :checked="userAnswer === optionKey(i)"
          :disabled="readonly"
          @change="handleSelect(optionKey(i))"
        />
        <span class="option-text">{{ option }}</span>
      </label>
    </div>

    <!-- 解析模式：显示正确答案和错误解析 -->
    <div v-if="readonly && showAnalysis" class="analysis-section">
      <div class="correct-answer">✅ 正确答案：{{ question.correct_answer }}</div>
      <div v-if="analysis" class="error-analysis">
        <p class="analysis-title">📚 错误解析</p>
        <div v-for="(err, i) in analysis.errors" :key="i" class="error-item">
          <p class="err-desc">{{ err.description }}</p>
          <p class="err-strategy">💡 {{ err.strategy }}</p>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({
  question: { type: Object, required: true },
  index: { type: Number, default: 0 },
  userAnswer: { type: String, default: null },   // 用户选择
  readonly: { type: Boolean, default: false },    // 是否只读（解析模式）
  showAnalysis: { type: Boolean, default: false }, // 是否显示解析
  analysis: { type: Object, default: null },       // 错误解析数据
})

const emit = defineEmits(['select'])

// 选项字母键（A/B/C/D）
const optionKey = (index) => String.fromCharCode(65 + index)

const difficultyLabel = computed(() => {
  const map = { easy: '简单', medium: '中等', hard: '困难' }
  return map[props.question.difficulty] || props.question.difficulty
})

// 是否答对（readonly 模式下有效）
const isCorrect = computed(
  () => props.userAnswer === props.question.correct_answer
)

const statusClass = computed(() =>
  isCorrect.value ? 'status-correct' : 'status-wrong'
)

// 每个选项的样式
function optionClass(key) {
  if (!props.readonly) {
    return { 'option-selected': props.userAnswer === key }
  }
  // 解析模式：高亮正确答案和错误选择
  if (key === props.question.correct_answer) return 'option-correct'
  if (key === props.userAnswer && !isCorrect.value) return 'option-wrong'
  return ''
}

function handleSelect(key) {
  if (!props.readonly) emit('select', { question_id: props.question.question_id, answer: key })
}
</script>

<style scoped>
.question-card {
  background: white;
  border-radius: var(--radius);
  padding: 20px;
  margin-bottom: 16px;
  border: 2px solid var(--gray-200);
  transition: border-color 0.2s, box-shadow 0.2s;
}
.question-card.answered { border-color: var(--primary-light); }

.q-header {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 12px;
  flex-wrap: wrap;
}
.q-num {
  font-weight: 700;
  color: var(--primary);
  font-size: 14px;
}
.q-chapter {
  font-size: 12px;
  background: var(--gray-100);
  padding: 2px 8px;
  border-radius: 20px;
  color: var(--gray-600);
}
.q-difficulty {
  font-size: 12px;
  padding: 2px 8px;
  border-radius: 20px;
  font-weight: 500;
}
.diff-easy { background: #dcfce7; color: #166534; }
.diff-medium { background: #fef9c3; color: #854d0e; }
.diff-hard { background: #fee2e2; color: #991b1b; }

.q-status {
  font-size: 12px;
  font-weight: 600;
  padding: 2px 10px;
  border-radius: 20px;
  margin-left: auto;
}
.status-correct { background: #dcfce7; color: #15803d; }
.status-wrong { background: #fee2e2; color: #b91c1c; }

.q-text {
  font-size: 16px;
  line-height: 1.7;
  color: var(--gray-900);
  margin-bottom: 16px;
}

.options-list { display: flex; flex-direction: column; gap: 8px; }

.option-item {
  display: flex;
  align-items: flex-start;
  gap: 10px;
  padding: 10px 14px;
  border-radius: var(--radius-sm);
  border: 1.5px solid var(--gray-200);
  cursor: pointer;
  transition: all 0.15s;
}
.option-item:not(.option-correct):not(.option-wrong):hover {
  border-color: var(--primary-light);
  background: #f5f3ff;
}
.option-item input[type="radio"] { margin-top: 2px; flex-shrink: 0; }
.option-text { font-size: 15px; line-height: 1.5; }

.option-selected { border-color: var(--primary); background: #ede9fe; }
.option-correct { border-color: var(--success); background: #f0fdf4; }
.option-wrong { border-color: var(--danger); background: #fef2f2; }

/* 解析区域 */
.analysis-section {
  margin-top: 16px;
  padding-top: 16px;
  border-top: 1px dashed var(--gray-200);
}
.correct-answer {
  font-size: 14px;
  font-weight: 600;
  color: #15803d;
  margin-bottom: 10px;
}
.analysis-title {
  font-size: 14px;
  font-weight: 600;
  color: var(--gray-700);
  margin-bottom: 8px;
}
.error-item {
  background: #fffbeb;
  border-left: 3px solid var(--warning);
  padding: 10px;
  border-radius: 0 6px 6px 0;
  margin-bottom: 8px;
}
.err-desc { font-size: 14px; color: var(--gray-700); margin-bottom: 4px; }
.err-strategy { font-size: 13px; color: #92400e; }
</style>
