# 毕业设计架构图文件索引

## 📁 文件清单

### 核心架构图（4张）
| 文件名 | 中文名 | 大小 | 说明 |
|--------|--------|------|------|
| `01_frontend_architecture.png` | 前端架构图 | 162 KB | Vue 3 + Vite 前端分层结构 |
| `02_backend_architecture.png` | 后端架构图 | 207 KB | Flask + 分层服务架构 |
| `03_database_er_diagram.png` | 数据库ER图 | 200 KB | 7张表的关系图、字段、约束 |
| `04_system_architecture.png` | 整体系统架构图 | 223 KB | 端到端的系统流程、AI双引擎 |

### 生成脚本（4个）
| 文件名 | 功能 |
|--------|------|
| `01_frontend_architecture.py` | 生成前端架构图 |
| `02_backend_architecture.py` | 生成后端架构图 |
| `03_database_er_diagram.py` | 生成数据库ER图 |
| `04_system_architecture.py` | 生成整体系统架构图 |

### 文档和参考
| 文件名 | 说明 |
|--------|------|
| `README_架构图说明.md` | 详细的架构图说明文档（包含使用指南） |
| `FILES_INDEX.md` | 本文件 |

### 其他参考图表
| 文件名 | 说明 |
|--------|------|
| `api_table.png` | API接口汇总表 |
| `route_table.png` | 路由表 |
| `api_table.py` | API表生成脚本 |
| `route_table.py` | 路由表生成脚本 |

---

## 🎯 快速开始

### 1. 查看已生成的图片
```bash
# 查看所有PNG图片
ls -lh *.png

# 用图片查看器打开
eog 01_frontend_architecture.png &
```

### 2. 重新生成所有图片
```bash
# 一键生成
python3 01_frontend_architecture.py
python3 02_backend_architecture.py
python3 03_database_er_diagram.py
python3 04_system_architecture.py
```

### 3. 在Word中插入图片
1. 打开Word文档
2. 菜单: 插入 → 图片 → 选择PNG文件
3. 图片已优化为A4大小（11×14.8英寸）
4. 可按需调整大小

### 4. 修改图片内容
编辑对应的`.py`脚本，修改：
- 颜色: `color_*` 变量
- 文本: 直接改字符串
- 尺寸: x, y 坐标和 width, height
- 字体大小: `fontsize` 参数

---

## 📊 各图详细说明

### 图1：前端架构图 (01_frontend_architecture.png)
**适用于**: 系统设计 - 前端设计章节
**包含内容**:
- main.js 应用入口
- Router (15条路由)
- Pinia Store (状态管理)
- Components (可复用组件)
- 7个学生页面 + 4个教师页面
- API Services (Axios)
- HTTP通信 (JWT Token)
- Flask后端API
- SQLite数据库

**核心特点**:
- 清晰的分层结构
- 展示了组件间的关系
- 标注了技术栈
- 包含页面列表

---

### 图2：后端架构图 (02_backend_architecture.png)
**适用于**: 系统设计 - 后端设计章节
**包含内容**:
- app.py (Flask应用, 8070端口)
- Routes Layer (auth, student, teacher)
- Services Layer (6个服务)
  - auth_service (认证)
  - question_service (题目)
  - answer_service (答题UPSERT)
  - report_service (DeepSeek报告)
  - extension_service (DeepSeek拓展)
  - rag_service (Ollama RAG解析)
- Utils Layer (JWT, DeepSeek, Ollama)
- Models Layer (DB连接)
- 外部服务 (DeepSeek API, SQLite, Ollama)

**核心特点**:
- 分层设计清晰
- 展示了所有6个Service
- 标注了AI引擎集成
- 包含JWT认证和UPSERT逻辑

---

### 图3：数据库ER图 (03_database_er_diagram.png)
**适用于**: 详细设计 - 数据库设计章节
**包含内容**:
- 7张表 (users, questions, user_answers, knowledge_points, errors, diagnosis_rules, extensions)
- 每张表的字段列表
- 主键和外键标注
- 关系线和关系标签
- JSON字段说明
- 数据规模统计
- SQL示例

**核心特点**:
- 完整的表结构
- 标注了所有关键
- 展示了JSON字段设计
- 包含关系定义
- 提供SQL示例

---

### 图4：整体系统架构图 (04_system_architecture.png)
**适用于**: 系统设计 - 整体架构章节 (第一个图)
**包含内容**:
- 7层完整架构
  1. 用户端 (学生、教师)
  2. 前端 (Vue 3)
  3. HTTP通信 (Axios)
  4. 后端 (Flask + 分层)
  5. AI引擎 (DeepSeek + Ollama)
  6. 数据层 (SQLite)
  7. 外部服务 (文件系统、API、本地存储)
- 数据流向
- 核心指标
- 安全特性

**核心特点**:
- 展示完整的数据流
- 清晰的分层关系
- 标注了AI双引擎
- 包含数据流向说明
- 技术指标汇总

---

## 💡 论文写作建议

### 方式1：按系统设计→详细设计组织

**第2章 系统设计**:
- 2.1 整体架构设计
  - 使用 图4 (整体系统架构)
  - 讲解7层结构
  
- 2.2 前端设计
  - 使用 图1 (前端架构)
  - 讲解组件化、路由、状态管理
  
- 2.3 后端设计
  - 使用 图2 (后端架构)
  - 讲解分层设计、API接口、业务逻辑
  
- 2.4 数据库设计
  - 使用 图3 (ER图)
  - 讲解表结构、关系、特殊设计

**第3章 详细设计**:
- 补充代码和实现细节

### 方式2：按图片编号组织

**2.1 系统架构概览**
- 使用 图4，讲解整体架构

**2.2 前端模块** 
- 使用 图1，详细讲解前端设计

**2.3 后端模块**
- 使用 图2，详细讲解后端设计

**2.4 数据模块**
- 使用 图3，详细讲解数据设计

---

## 🔧 技术细节

### 图片规格
- 尺寸: 11×14.8 英寸 (A4纸张)
- 分辨率: 150 DPI
- 格式: PNG (无损)
- 颜色: RGB

### 生成工具
- Python 3
- Matplotlib (绘图库)
- SimHei字体 (中文支持)

### 修改方式

**快速修改**:
1. 编辑 `.py` 脚本中的 `draw_box()`, `draw_arrow()` 调用
2. 修改颜色、文本、位置
3. 运行脚本重新生成

**示例**:
```python
# 修改颜色
color_frontend = '#E3F2FD'  # 改成你喜欢的颜色

# 修改文本
ax.text(5, 13.5, '你的标题', ...)

# 修改字体大小
fontsize=12  # 改成需要的大小

# 重新生成
python3 01_frontend_architecture.py
```

---

## 📝 使用许可

这些架构图和脚本为毕业设计项目生成，可自由使用和修改。

---

## 📌 常见问题

### Q1: 如何在PowerPoint中使用这些图？
- 插入 → 图片，选择PNG文件
- 建议以 90-100% 的原始大小插入

### Q2: 如何修改图片中的颜色？
- 编辑对应的 `.py` 脚本
- 找到 `color_*` 变量或 `facecolor` 参数
- 修改为新的颜色代码（如 `#FF0000`）
- 运行脚本重新生成

### Q3: 如何增加新的内容到图中？
- 找到对应的脚本
- 使用 `draw_box()` 或 `draw_arrow()` 添加新元素
- 调整坐标确保不重叠
- 运行脚本重新生成

### Q4: 图片太小/太大怎么办？
- 脚本中修改 `fig = plt.figure(figsize=(11, 14.8))`
- 调整字体大小 `fontsize` 参数
- 或在Word中调整图片大小

### Q5: 能否导出为其他格式（如PDF、SVG）？
- 脚本中修改 `plt.savefig()` 的文件扩展名
- 支持 `.pdf`, `.svg`, `.jpg` 等格式

```python
# 改为导出PDF
plt.savefig('filename.pdf', dpi=150, ...)

# 改为导出SVG
plt.savefig('filename.svg', dpi=150, ...)
```

---

**最后更新**: 2025-04-04
**作者**: AI Assistant
**项目**: 机器学习AI助教系统

