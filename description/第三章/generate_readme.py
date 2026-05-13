#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
生成毕业设计文档 - 架构图说明书
"""

doc_content = """
# 机器学习 AI 助教系统 - 本科毕业设计

## 架构图总览

本项目包含 **4 张核心架构图**，适配 **A4 纸张** (可直接用于毕业设计论文)：

---

## 📊 图1：前端架构图 (01_frontend_architecture.png)

### 概述
展示 **Vue 3 + Vite** 前端的完整组件架构和数据流向。

### 主要内容

#### 层级结构：
```
main.js (应用入口)
    ↓
Router (15条路由)
    ↓
Pinia Store (状态管理) ← Components (可复用组件)
    ↓
Views (11个学生页面 + 4个教师页面)
    ↓
API Services Layer (HTTP请求)
    ↓
HTTP (Axios + JWT Token)
    ↓
Flask 后端 API (8070端口)
    ↓
SQLite 数据库
```

#### 关键组件：
- **Pinia Store**: auth.js, user.js
  - 认证状态管理
  - 用户信息持久化

- **Components**: NavBar, QuestionCard, CaptchaInput
  - 可复用UI组件
  - 跨页面共享逻辑

- **学生页面** (7个):
  - HomeView - 主页
  - PracticeView - 练习选择
  - QuizView - 答题界面
  - AnalysisView - 错题解析
  - ReportView - 学情报告
  - ExtensionView - 拓展阅读
  - HistoryView - 历史记录

- **教师页面** (4个):
  - HomeView - 教师主页
  - QuestionsView - 题目查询
  - StudentsView - 学生监测
  - StatsView - 章节统计(ECharts)

#### 技术栈：
✓ Vue 3 - 渐进式框架
✓ Pinia - 状态管理（代替Vuex）
✓ Vite - 极速构建工具（开发时毫秒级）
✓ Vue Router - 客户端路由（15条路由）
✓ Axios - HTTP客户端（带拦截器）
✓ ECharts - 数据可视化（教师端统计）

#### 启动方式：
```bash
cd frontend
npm run dev
# 访问 http://localhost:5173
```

---

## ⚙️ 图2：后端架构图 (02_backend_architecture.png)

### 概述
展示 **Flask + SQLite** 后端的完整服务架构、分层设计和API流程。

### 主要内容

#### 分层架构：

**第1层 - 应用入口**
- app.py: Flask应用（端口8070）

**第2层 - 路由层 (Routes)**
- auth.py: 注册/登录/登出 (3个API)
- student.py: 学生业务 (11个API)
- teacher.py: 教师业务 (6个API)

**第3层 - 业务逻辑层 (Services)**
- auth_service.py: 密码哈希、注册校验
- question_service.py: 题目获取、综合抽题算法
- answer_service.py: 答题UPSERT、精确统计
- report_service.py: DeepSeek学情报告生成
- extension_service.py: DeepSeek拓展推荐生成
- rag_service.py: RAG + Ollama qwen:7b 错题解析

**第4层 - 数据访问层 (Models)**
- db.py: 数据库连接、JSON字段解析
- 7张表映射

**第5层 - 工具层 (Utils)**
- deepseek.py: DeepSeek API 封装
- ollama.py: Ollama qwen:7b 集成
- jwt_helper.py: JWT Token 生成/验证
- decorators.py: 权限装饰器

**第6层 - 外部服务**
- DeepSeek API (云端): 学情报告、拓展推荐
- SQLite ml_course.db: 本地数据库 (150题，7张表)
- Ollama (本地): qwen:7b 模型，RAG错题解析

#### 认证机制：
- JWT Token (7天有效期)
- 装饰器控制权限:
  - @login_required: 需要登录
  - @student_required: 仅学生
  - @teacher_required: 仅教师

#### UPSERT 答题逻辑：
```
同一学生重做同一题 → 只更新 attempt_count/wrong_count
不重复插入新记录 → 精确统计
```

#### 启动方式：
```bash
cd backend
python3 app.py
# 后端运行在 http://localhost:8070
```

---

## 💾 图3：数据库 ER 图 (03_database_er_diagram.png)

### 概述
展示 **SQLite** 数据库的完整表结构、字段、关系和数据规模。

### 7张核心表

#### 1. users (用户表)
```
🔑 user_id (主键, PK)
  password (密码哈希)
  user_type (stu/teacher)
  created_at (创建时间)
```

#### 2. questions (150道题库)
```
🔑 question_id (主键, PK)
  question_text (题目内容)
  options (JSON数组，4个选项)
  correct_answer (正确答案)
  knowledge_point (关联知识点)
  chapter (所属章节，1-15)
  difficulty (难度等级)
  attempt_count (尝试次数统计)
  wrong_count (错误次数统计)
```

#### 3. user_answers (答题记录)
```
🔑 answer_id (主键, PK)
🗝️ user_id (外键 → users)
🗝️ question_id (外键 → questions)
  user_answer (用户选择)
  is_correct (正确标志, 0/1)
  submitted_at (提交时间)
```

#### 4. knowledge_points (知识点图谱)
```
🔑 kp_id (主键, PK)
  name (知识点名称)
  description (简短描述)
  detail (详细说明)
  parent (父知识点)
  children (JSON数组，子知识点)
  related_kp (JSON数组，关联知识点)
```

#### 5. errors (错误类型库)
```
🔑 error_id (主键, PK)
  description (错误描述)
  strategy (解决策略)
  related_kp (JSON数组，关联的知识点)
    → 支持一个错误关联多个知识点
```

#### 6. diagnosis_rules (诊断规则)
```
🔑 rule_id (主键, PK)
  criteria (触发条件)
  analysis (诊断分析)
  suggestion (改进建议)
```

#### 7. extensions (拓展阅读资源)
```
🔑 ext_id (主键, PK)
🗝️ knowledge_point (外键 → knowledge_points)
  resource_title (资源标题)
  resource_url (资源链接)
  description (资源描述)
```

### 关系设计

**关键关系：**
- user_answers → users (1:N): 一个用户多次答题
- user_answers → questions (1:N): 一道题被多个学生答
- knowledge_points → questions (隐含1:N): 一个知识点对应多道题
- errors → knowledge_points (N:M): 错误类型按JSON related_kp关联
- extensions → knowledge_points (1:N): 拓展资源按知识点分类

### 特殊设计

**JSON字段存储：**
- questions.options: ["A选项", "B选项", "C选项", "D选项"]
- knowledge_points.children: ["child_id_1", "child_id_2", ...]
- knowledge_points.related_kp: ["kp_1", "kp_2", ...]
- errors.related_kp: ["kp_1", "kp_2", ...]

**UPSERT逻辑：**
```sql
INSERT INTO user_answers (user_id, question_id, user_answer, is_correct)
VALUES (?, ?, ?, ?)
ON CONFLICT(user_id, question_id) DO UPDATE SET
  user_answer = excluded.user_answer,
  is_correct = excluded.is_correct,
  submitted_at = CURRENT_TIMESTAMP
```

### 数据规模

- users: 学生 + 教师
- questions: 150道题（15章节）
- knowledge_points: 知识图谱节点
- user_answers: UPSERT去重，无重复记录
- errors: 错误诊断库
- diagnosis_rules: 诊断规则库
- extensions: 拓展资源库

---

## 🏗️ 图4：整体系统架构图 (04_system_architecture.png)

### 概述
展示系统的**完整端到端**工作流，从用户端到数据库的全链路。

### 架构分层

#### 🌐 第1层 - 用户端
- 学生端: Vue 3 App (5173)
- 教师端: Vue 3 App (5173)

#### 🖥️ 第2层 - 前端
- Vue 3 + Vite
- Router | Store(Pinia) | Components | API Services

#### 🔌 第3层 - HTTP通信
- HTTP请求 (端口8070)
- Axios客户端 + 拦截器
- JWT Token自动附加

#### ⚙️ 第4层 - 后端服务
- Flask API (8070)
- 4个子模块:
  - Routes: 路由分发 (auth/student/teacher)
  - Services: 业务逻辑 (6个服务)
  - Utils: 工具集 (JWT/DeepSeek/Ollama)
  - Models: 数据访问层

#### 🤖 第5层 - AI引擎（双引擎设计）
- **DeepSeek API**: 生成学情报告、拓展推荐 (OpenAI兼容)
- **Ollama qwen:7b**: RAG错题详细解析 (本地部署)
- **知识图谱**: 15章节树、知识点关联、错误诊断库

#### 💾 第6层 - 数据层
- SQLite ml_course.db
  - users, questions, user_answers (核心表)
  - knowledge_points, errors, diagnosis_rules (辅助表)
  - extensions (扩展资源)
  - 150道题 | 15章节 | 实时统计

#### 🌐 第7层 - 外部服务 & 存储
- 文件系统: DB/stu_{ID}/*.html (学情报告)
- 互联网API: DeepSeek Cloud
- 本地存储: LocalStorage (JWT Token)

### 核心数据流

**1. 学生答题流程**
```
学生答题 (前端)
  ↓ HTTP POST
后端 /api/student/submit
  ↓ UPSERT逻辑
user_answers 表 + 统计更新
  ↓
返回 {success, attempt_count, wrong_count}
```

**2. 错题解析流程 (RAG)**
```
点击"解析"按钮 (前端HistoryView)
  ↓ HTTP POST /api/student/rag-analysis
后端 rag_service.generate_rag_analysis()
  ├→ 查question表 (题目内容)
  ├→ 查knowledge_points表 (知识点详情)
  ├→ 查errors表 (related_kp匹配)
  ├→ 查diagnosis_rules表 (诊断规则)
  ├→ 构建Prompt
  ↓ 调用Ollama qwen:7b
Ollama生成详细解析
  ↓
前端显示在Modal中
```

**3. 学情报告生成流程**
```
点击"生成报告"按钮
  ↓ HTTP POST /api/student/report/generate
后端 report_service.generate_report()
  ├→ 查user_answers (所有答题)
  ├→ 统计 attempt_count/wrong_count
  ├→ 计算准确率、薄弱章节
  ├→ 构建报告内容
  ↓ 调用DeepSeek API
DeepSeek生成HTML报告
  ↓ 保存到 DB/stu_{user_id}/{timestamp}.html
前端HTML iframe显示
```

**4. 拓展推荐流程**
```
获取薄弱知识点 (错题分析)
  ↓ HTTP POST /api/student/extensions/generate
后端 extension_service.generate_extension()
  ├→ 查extensions表 (related_kp匹配)
  ├→ 收集资源列表
  ├→ 构建推荐内容
  ↓ 调用DeepSeek API
DeepSeek生成个性化推荐
  ↓
前端显示推荐列表
```

### 关键技术指标

| 指标 | 数值 |
|------|------|
| API接口 | 21个 (3层: auth/student/teacher) |
| 前端路由 | 15条 |
| 题库规模 | 150道题 |
| 章节数 | 15章节 |
| JWT有效期 | 7天 |
| 数据库表 | 7张 |
| AI引擎 | DeepSeek + Ollama |
| 认证方式 | JWT无状态 |

### 安全特性

✓ **JWT认证**: 无状态，7天有效期
✓ **密码哈希**: werkzeug安全哈希
✓ **路径穿越防护**: report_service检查 ../ 和 /
✓ **角色权限控制**: @login_required/@student_required/@teacher_required
✓ **CORS配置**: 前后端分离，跨域控制

---

## 📋 使用指南

### 如何在论文中引用这些图

#### 例1: 在系统设计章节引用
"如图X所示，系统采用了分层的架构设计。前端使用Vue3框架（如图1所示），
后端使用Flask微框架（如图2所示），数据层使用SQLite数据库（如图3所示），
整体系统架构如图4所示。"

#### 例2: 讨论技术栈
"前端架构（图1）采用Vue 3 + Vite + Pinia的现代组件化设计，
后端架构（图2）采用Flask + 分层服务的设计模式，
支持11个学生API和6个教师API。"

#### 例3: 描述数据模型
"数据库（图3）设计了7张表，其中questions表存储150道题目，
user_answers表采用UPSERT逻辑避免重复记录，
knowledge_points表使用JSON字段实现灵活的知识图谱关联。"

#### 例4: 解释系统流程
"如图4所示，学生提交答案时，前端通过HTTP请求发送到后端，
后端执行UPSERT逻辑更新答题记录，然后查询知识点和错误诊断库，
调用本地Ollama模型生成RAG分析，或调用DeepSeek API生成学情报告。"

---

## 🛠️ 生成这些图的脚本

### 脚本位置
```
/home/shiki/26graduate/description/
├── 01_frontend_architecture.py
├── 02_backend_architecture.py
├── 03_database_er_diagram.py
├── 04_system_architecture.py
└── (生成的PNG文件)
    ├── 01_frontend_architecture.png
    ├── 02_backend_architecture.png
    ├── 03_database_er_diagram.png
    └── 04_system_architecture.png
```

### 重新生成图片
```bash
cd /home/shiki/26graduate/description
python3 01_frontend_architecture.py
python3 02_backend_architecture.py
python3 03_database_er_diagram.py
python3 04_system_architecture.py
```

### 自定义修改
所有脚本使用matplotlib绘制，可根据需要调整：
- 颜色: color_* 变量
- 字体大小: fontsize参数
- 布局: x, y坐标
- 文本内容: 直接修改字符串

---

## 📄 导出到Word/PDF

### 方式1: 直接插入PNG
1. 在Word中: 插入 → 图片
2. 选择对应的PNG文件
3. 右键 → "环绕文字" 调整排版

### 方式2: 调整图片大小适应A4
PNG图片已优化为 11×14.8 英寸（A4尺寸）
- 插入后建议设置为 100% 或 90% 宽度

### 方式3: 导出为PDF
```bash
# Linux
convert 01_frontend_architecture.png 01_frontend_architecture.pdf

# macOS
sips -s format pdf 01_frontend_architecture.png -o 01_frontend_architecture.pdf
```

---

## 📚 论文写作建议

### 第2章 - 系统设计
- 使用图4 (整体架构) 作为第一个架构图
- 分别使用图1、图2、图3 讲解各层设计

### 第3章 - 详细设计
- 前端设计: 详细讲解图1的层级结构
- 后端设计: 详细讲解图2的分层架构
- 数据库设计: 详细讲解图3的ER图和关系

### 第4章 - 实现
- 可补充代码片段讲解关键实现

### 第5章 - 测试
- 补充测试结果截图

---

## 🎯 总结

这4张图共同展示了ML AI助教系统的完整架构：
- **图1 (前端)**: Vue 3组件化、路由、状态管理
- **图2 (后端)**: Flask分层、API路由、业务逻辑、工具集
- **图3 (数据库)**: 7张表、关键字段、关系、JSON设计
- **图4 (整体)**: 端到端的数据流、AI双引擎、外部服务

适合在毕业设计论文中直接使用，且已优化为A4纸张尺寸！

---

**生成时间**: 2025-04-04
**工具**: Python 3 + Matplotlib
**分辨率**: 150 DPI
**格式**: PNG (无损, 易于修改)
"""

# 写入README
with open('/home/shiki/26graduate/description/README_架构图说明.md', 'w', encoding='utf-8') as f:
    f.write(doc_content)

print("✓ 架构图说明文档已生成: README_架构图说明.md")
