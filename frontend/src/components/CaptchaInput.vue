<template>
  <!-- 图形验证码组件：Canvas 绘制数字验证码 -->
  <div class="captcha-container">
    <canvas
      ref="canvasRef"
      width="120"
      height="40"
      class="captcha-canvas"
      title="点击刷新验证码"
      @click="refresh"
    />
    <input
      v-model="inputValue"
      class="form-input captcha-input"
      placeholder="验证码"
      maxlength="4"
      autocomplete="off"
    />
  </div>
</template>

<script setup>
import { ref, onMounted, watch } from 'vue'

// ── Props & Emits ─────────────────────────────────────────────────────────────
const props = defineProps({
  modelValue: { type: String, default: '' }
})
const emit = defineEmits(['update:modelValue', 'refresh'])

// ── 内部状态 ───────────────────────────────────────────────────────────────────
const canvasRef = ref(null)
const captchaText = ref('')   // 正确答案（内部保存，不暴露）
const inputValue = ref('')

// 同步输入值到父组件
watch(inputValue, (val) => emit('update:modelValue', val))

// ── 验证码生成与绘制 ───────────────────────────────────────────────────────────
function generateText() {
  // 生成 4 位数字验证码
  return String(Math.floor(1000 + Math.random() * 9000))
}

function drawCaptcha() {
  const canvas = canvasRef.value
  if (!canvas) return
  const ctx = canvas.getContext('2d')
  const W = canvas.width
  const H = canvas.height

  // 背景渐变
  const gradient = ctx.createLinearGradient(0, 0, W, 0)
  gradient.addColorStop(0, '#e0e7ff')
  gradient.addColorStop(1, '#f0fdfa')
  ctx.fillStyle = gradient
  ctx.fillRect(0, 0, W, H)

  // 绘制干扰线（5条）
  for (let i = 0; i < 5; i++) {
    ctx.beginPath()
    ctx.strokeStyle = `hsla(${Math.random() * 360}, 50%, 70%, 0.6)`
    ctx.lineWidth = 1
    ctx.moveTo(Math.random() * W, Math.random() * H)
    ctx.lineTo(Math.random() * W, Math.random() * H)
    ctx.stroke()
  }

  // 绘制干扰点（30个）
  for (let i = 0; i < 30; i++) {
    ctx.beginPath()
    ctx.fillStyle = `hsla(${Math.random() * 360}, 50%, 60%, 0.5)`
    ctx.arc(Math.random() * W, Math.random() * H, 1, 0, 2 * Math.PI)
    ctx.fill()
  }

  // 绘制每个字符
  const text = captchaText.value
  const charWidth = W / (text.length + 1)
  for (let i = 0; i < text.length; i++) {
    ctx.save()
    ctx.font = `bold ${18 + Math.random() * 6}px Arial`
    ctx.fillStyle = `hsl(${Math.random() * 360}, 60%, 35%)`
    ctx.textAlign = 'center'
    ctx.textBaseline = 'middle'

    // 随机旋转 ±20 度
    const angle = (Math.random() - 0.5) * 0.7
    const x = charWidth * (i + 1)
    const y = H / 2 + (Math.random() - 0.5) * 8

    ctx.translate(x, y)
    ctx.rotate(angle)
    ctx.fillText(text[i], 0, 0)
    ctx.restore()
  }
}

function refresh() {
  captchaText.value = generateText()
  inputValue.value = ''
  emit('update:modelValue', '')
  emit('refresh')
  drawCaptcha()
}

// ── 对外暴露：验证方法 ─────────────────────────────────────────────────────────
function validate(input) {
  return input.trim() === captchaText.value
}

// 初始化
onMounted(() => {
  refresh()
})

defineExpose({ validate, refresh })
</script>

<style scoped>
.captcha-container {
  display: flex;
  align-items: center;
  gap: 10px;
}
.captcha-canvas {
  border-radius: 8px;
  cursor: pointer;
  border: 1.5px solid var(--gray-200);
  flex-shrink: 0;
  user-select: none;
  transition: opacity 0.2s;
}
.captcha-canvas:hover { opacity: 0.85; }
.captcha-input {
  flex: 1;
  min-width: 0;
}
</style>
