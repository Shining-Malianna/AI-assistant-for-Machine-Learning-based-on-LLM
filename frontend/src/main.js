// src/main.js - Vue 应用入口
import { createApp } from 'vue'
import { createPinia } from 'pinia'
import App from './App.vue'
import router from './router/index.js'

// ECharts 全局注册（按需注册）
import ECharts from 'vue-echarts'
import { use } from 'echarts/core'
import { CanvasRenderer } from 'echarts/renderers'
import { BarChart, PieChart, LineChart, GraphChart } from 'echarts/charts'
import {
  TitleComponent,
  TooltipComponent,
  LegendComponent,
  GridComponent,
  ToolboxComponent
} from 'echarts/components'

use([
  CanvasRenderer,
  BarChart, PieChart, LineChart, GraphChart,
  TitleComponent, TooltipComponent, LegendComponent,
  GridComponent, ToolboxComponent
])

const app = createApp(App)
const pinia = createPinia()

app.use(pinia)
app.use(router)
app.component('v-chart', ECharts)  // 全局注册 ECharts 组件

app.mount('#app')
