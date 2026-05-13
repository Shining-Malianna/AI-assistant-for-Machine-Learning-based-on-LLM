// src/api/student.js - 学生端接口
import api from './index.js'

/** 获取所有章节列表 */
export const getChapters = () => api.get('/student/chapters')

/** 获取指定章节题目 */
export const getChapterQuestions = (chapter) =>
  api.get(`/student/questions/chapter/${encodeURIComponent(chapter)}`)

/** 获取综合练习题目（50题） */
export const getComprehensiveQuestions = () =>
  api.get('/student/questions/comprehensive')

/** 批量提交答案 */
export const submitAnswers = (answers) =>
  api.post('/student/submit', { answers })

/** 获取题目错误解析 */
export const getAnalysis = (questionIds) =>
  api.post('/student/analysis', { question_ids: questionIds })

/** 获取 RAG 错题解析（调用 Ollama） */
export const getRagAnalysis = (questionId) =>
  api.post('/student/rag-analysis', { question_id: questionId })

/** 获取历史做题记录 */
export const getHistory = () => api.get('/student/history')

/** 获取历史学情报告列表 */
export const getReports = () => api.get('/student/reports')

/** 生成学情报告（调用DeepSeek，较慢） */
export const generateReport = (submitResults) =>
  api.post('/student/report/generate', { submit_results: submitResults })

/** 获取指定报告HTML内容 */
export const getReport = (reportId) =>
  api.get(`/student/report/${reportId}`)

/** 生成拓展阅读推荐（调用DeepSeek） */
export const generateExtensions = () =>
  api.post('/student/extensions/generate')

/** 获取单题完整信息（含选项） */
export const getQuestionDetail = (questionId) =>
  api.get(`/student/question/${questionId}`)

/** DeepSeek 分析该题每个选项正确/错误原因 */
export const getOptionAnalysis = (questionId) =>
  api.get(`/student/question/${questionId}/option-analysis`)

/** 向AI助教提问，mode: 'rag'|'lora' */
export const askAssistant = (question, mode = 'rag') =>
  api.post('/student/chat', { question, mode })

/** 获取当前学生的提问历史 */
export const getChatHistory = () =>
  api.get('/student/chat/history')

/** 记录知识点点击（热度 +1） */
export const recordKpClick = (kpId) =>
  api.post('/knowledge-graph/click', { kp_id: kpId })

/** 获取知识点热力图数据（教师） */
export const getKpHeatmap = () =>
  api.get('/knowledge-graph/heatmap')
