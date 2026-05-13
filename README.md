# 机器学习课程 AI 助教系统

一个面向机器学习课程的智能教学辅助平台，集成 **RAG 检索增强生成**、**LoRA 微调模型** 和 **DeepSeek 大语言模型**，为教师和学生提供智能化的练习、诊断与学习推荐服务。

---

## 项目概览

```
ml_course_AI_assistant/
│
├── backend/                  # 后端 - Flask REST API
│   ├── routes/               # 路由层 (auth / student / teacher)
│   ├── services/             # 业务逻辑层 (答题、报告、RAG检索、LoRA推理)
│   ├── utils/                # 工具模块 (JWT、DeepSeek客户端、Ollama)
│   ├── config.py             # 全局配置 (环境变量)
│   ├── app.py                # 应用入口 (端口 8070)
│   └── init_db.py            # 数据库初始化/修复脚本
│
├── frontend/                 # 前端 - Vue 3 + Vite
│   └── src/
│       ├── api/              # Axios 请求封装
│       ├── router/           # 路由配置
│       ├── store/            # Pinia 状态管理
│       └── views/            # 页面视图 (学生/教师)
│
├── DB/                       # 数据库工具
│   ├── create_db.py          # 建表 + 示例数据插入
│   ├── generate_kg.py        # DeepSeek 生成知识图谱数据
│   ├── generate_details.py   # 为知识点生成详细解释
│   └── inspect_db.py         # 数据库结构查看工具
│
├── LoRA/                     # LoRA 微调流水线
│   ├── step1_prepare_data*.py   # 训练数据准备
│   ├── step2_train*.py          # Qwen2-1.5B LoRA 训练
│   └── step3_*.py               # 推理测试 / 对比评估
│
├── RAG/                      # RAG 问答模块
│   ├── rag_chat.py           # 关键词检索 + Ollama 生成
│   └── LinearRegressionDEMO/ # PDF → FAISS → LLM 完整 RAG 演示
│
├── LinearRegressionDEMO/     # 线性回归学情诊断 Demo
│   ├── backend/              # FastAPI 后端
│   ├── KnowledgeGraph/       # 诊断知识图谱 (JSON)
│   └── frontend/             # 原生 HTML/CSS/JS
│
├── test/                     # 测试套件
│   ├── API接口测试/          # API 功能/权限/幂等性测试
│   ├── 数据库测试/           # 数据一致性/性能测试
│   ├── 用户模块测试/         # 权限隔离/SQL注入/JWT安全测试
│   └── 性能测试/             # 并发负载测试
│
└── .env.example              # 环境变量模板
```

---

## 核心功能

### 学生端
| 功能 | 说明 |
|------|------|
| 章节/综合练习 | 按章节选题或跨章节随机组卷 |
| 实时判题 | 提交后即时反馈正误 |
| AI 错题解析 | RAG 检索知识点 + Ollama/DeepSeek 生成详细解析 |
| 学情报告 | 自动生成 HTML 诊断报告 (错误率、薄弱点、学习建议) |
| 知识图谱 | 交互式知识点关系图，支持点击热度统计 |
| AI 助教对话 | 基于知识库的 RAG 多轮问答 |
| 拓展学习 | 基于薄弱知识点的个性化拓展推荐 |

### 教师端
| 功能 | 说明 |
|------|------|
| 题库管理 | 按章节/难度/关键词筛选，查看答题统计 |
| 学生监测 | 查看每位学生的做题记录和历史学情报告 |
| 章节分析 | 每题错误率统计，ECharts 可视化 |
| 知识图谱热力图 | 按章节展示知识点点击热度 |

### 安全设计
- JWT Token 认证 + 角色权限隔离 (学生/教师)
- 密码 werkzeug 安全哈希存储
- SQL 注入防护 (参数化查询)
- Token 篡改检测 (PyJWT 签名校验)

---

## 快速开始

### 1. 环境准备

```bash
# 克隆仓库
git clone <repo-url>
cd ml_course_AI_assistant

# 配置环境变量
cp .env.example .env
# 编辑 .env，填入真实的 DEEPSEEK_API_KEY 等配置
```

### 2. 安装依赖

```bash
# 后端
cd backend
pip install -r requirements.txt

# 前端
cd ../frontend
npm install
```

### 3. 准备数据库

```bash
# 初始化数据库结构 + 示例数据
cd ../DB
python create_db.py

# (可选) 使用 DeepSeek 批量生成知识图谱
python generate_kg.py       # 生成题目、知识点、诊断规则等
python generate_details.py  # 为知识点生成详细解释
```

### 4. 启动服务

```bash
# 启动后端 (端口 8070)
cd ../backend
python app.py

# 启动前端开发服务器 (端口 5173)
cd ../frontend
npm run dev
```

访问 `http://localhost:5173` 即可使用。

---

## 可选功能

### RAG 问答 (独立使用)

```bash
cd RAG
python rag_chat.py                          # 交互模式
python rag_chat.py -q "什么是梯度下降？"     # 单次提问
python rag_chat.py -k 5 -q "L1和L2正则化"    # 调整检索数量
```

> 依赖：本地 Ollama 服务 + 已填充的知识点数据库

### LoRA 微调

```bash
cd LoRA
python step1_prepare_data_v2.py    # 1. 准备训练数据
python step2_train_v6.py           # 2. Qwen2-1.5B LoRA 微调
python step3_test_v6.py            # 3. 推理测试
```

> 依赖：GPU (GTX 1080 以上)、Qwen2-1.5B 基础模型、Hugging Face transformers

### 线性回归诊断 Demo

```bash
cd LinearRegressionDEMO/backend
pip install -r requirements.txt
python main.py    # FastAPI 服务，端口 8000
```

### 运行测试

```bash
# API 功能测试 (需后端运行中)
python test/API接口测试/api_test_runner.py

# 数据库测试
python test/数据库测试/db_test_runner.py

# 用户安全测试 (权限隔离 / SQL注入 / JWT校验)
python test/用户模块测试/test_user_authz_security.py

# 并发负载测试
python test/性能测试/concurrency_load_test.py
```

---

## 技术栈

| 层级 | 技术 |
|------|------|
| 后端框架 | Flask 3.0 |
| 前端框架 | Vue 3.4 + Vite 5 |
| 状态管理 | Pinia 2 |
| 路由 | Vue Router 4 |
| HTTP 客户端 | Axios |
| 可视化 | ECharts 5 |
| 数学公式 | KaTeX |
| Markdown | marked |
| 数据库 | SQLite3 |
| 认证 | PyJWT + werkzeug |
| AI 推理 | DeepSeek API / Ollama (qwen:7b) |
| LoRA 微调 | Qwen2-1.5B + PEFT + bitsandbytes |
| RAG 检索 | 关键词匹配 + FAISS 向量检索 |
| 测试 | urllib + sqlite3 (标准库) |

---

## 配置说明

所有敏感配置通过 `.env` 文件或系统环境变量管理，参见 `.env.example`：

| 变量 | 说明 | 默认值 |
|------|------|--------|
| `DEEPSEEK_API_KEY` | DeepSeek API 密钥 | 无 (必填) |
| `DEEPSEEK_BASE_URL` | DeepSeek API 地址 | `https://api.deepseek.com` |
| `DEEPSEEK_MODEL` | 模型名称 | `deepseek-chat` |
| `JWT_SECRET` | JWT 签名密钥 | `change-me-in-production` |
| `DB_PATH` | 数据库文件路径 | `./ml_course.db` |
| `REPORT_BASE_DIR` | 报告存储目录 | `./reports` |
| `OLLAMA_BASE_URL` | Ollama 服务地址 | `http://localhost:11434` |
| `LORA_MODEL_PATH` | 基础模型路径 | `./models/qwen2-1.5b` |
| `LORA_ADAPTER_PATH` | LoRA 权重路径 | `./LoRA/lora_output_v5` |

---

## License

本项目仅用于学术和教育目的。
