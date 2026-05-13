// src/api/teacher.js - 教师端接口
import api from './index.js'

/** 查询题目（questions_teacher视图） */
export const getQuestions = (params = {}) =>
  api.get('/teacher/questions', { params })

/** 获取学生列表 */
export const getStudents = () => api.get('/teacher/students')

/** 获取指定学生的做题记录 */
export const getStudentRecords = (studentId) =>
  api.get(`/teacher/student/${studentId}/records`)

/** 获取指定学生的历史报告列表 */
export const getStudentReports = (studentId) =>
  api.get(`/teacher/student/${studentId}/reports`)

/** 读取指定学生的指定报告HTML */
export const getStudentReport = (studentId, reportId) =>
  api.get(`/teacher/student/${studentId}/report/${reportId}`)

/** 获取章节错误率统计数据（供ECharts使用） */
export const getChapterStats = () => api.get('/teacher/chapters/stats')
