  改动概览                                                                      
                                                                                
  新增文件
                                                                                
  RAG/rag_chat.py — 独立可运行的 RAG 演示脚本                                   
  python3 RAG/rag_chat.py                         # 交互模式                    
  python3 RAG/rag_chat.py -q "梯度下降如何工作"   # 单次提问                    
  python3 RAG/rag_chat.py -k 5 -q "L1和L2正则化" # 指定 Top-5 检索              
                                                                                
  backend/services/rag_chat_service.py — 后端 RAG 服务核心                      
  - retrieve_knowledge(query, top_k=3) — 对 knowledge_points 表做关键词评分检索 
  - rag_chat(query, history_ctx) — 拼装 RAG prompt + 调用 Ollama，返回 (answer, 
    sources)                                                                      
                                                                                

  修改文件                                                                   
                                                                                
  backend/routes/student.py — /api/student/chat                                 
  - 原：直接发给 Ollama，无上下文                                               
  - 现：先检索知识库 → 拼入 RAG 上下文 → Ollama 生成，响应增加 sources 字段     
                                                                             

  frontend/src/views/student/StudentHomeView.vue                                
  - 助教回复用 marked 渲染 Markdown（支持代码块、列表、公式等）                 
  - 每条助教消息下方显示"📚 参考知识点"蓝色标签                                 
  - 等待中提示改为"正在检索知识库并思考中…"带闪烁动画                           
                                                                                

  RAG 检索策略                                                                  
                                                                                
  ┌──────────────────────┬───────┐                                              
  │       命中位置       │ 得分  │                                              
  ├──────────────────────┼───────┤                                              
  │ name 整串匹配        │ +10   │                                           
  ├──────────────────────┼───────┤                                           
  │ description 整串     │ +5    │                                              
  ├──────────────────────┼───────┤
  │ detail 整串          │ +2    │                                              
  ├──────────────────────┼───────┤                                           
  │ 分词命中 name        │ +3/词 │                                           
  ├──────────────────────┼───────┤                                              
  │ 分词命中 description │ +2/词 │
  ├──────────────────────┼───────┤                                              
  │ 分词命中 detail      │ +1/词 │                                           
  └──────────────────────┴───────┘                                              
                                                                             
  默认取 Top-3 知识点作为上下文，82个知识点全量检索。    