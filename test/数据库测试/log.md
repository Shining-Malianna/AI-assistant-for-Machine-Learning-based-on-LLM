===== 数据库测试报告 =====
1. [PASS] 数据库结构完整
   -> ok
2. [PASS] 数据插入：题目插入正确
   -> question_id=q_test_1775890560, found=True
3. [PASS] 数据插入：答案插入正确
   -> user_id=6577280, question_id=q_test_1775890560, found=True
4. [PASS] 数据插入测试清理
   -> rollback done
5. [PASS] 逻辑关系：章节可映射到知识点章节
   -> missing_chapters=0
6. [FAIL] 逻辑关系：题目知识点存在于知识点表
   -> missing_kp_samples=[{'question_id': 'q_1_1', 'chapter': '线性回归', 'knowledge_point': '线性回归模型定义'}, {'question_id': 'q_1_3', 'chapter': '线性回归', 'knowledge_point': '梯度下降法'}, {'question_id': 'q_1_4', 'chapter': '线性回归', 'knowledge_point': '正规方程'}]
7. [FAIL] 逻辑关系：题目章节与知识点章节一致
   -> mismatch_samples=[{'question_id': 'q_1_2', 'q_ch': '线性回归', 'knowledge_point': '损失函数', 'kp_ch': '误差反向传递算法'}, {'question_id': 'q_1_8', 'q_ch': '线性回归', 'knowledge_point': '评估指标', 'kp_ch': '机器学习模型评估'}, {'question_id': 'q_2_3', 'q_ch': 'Logistic回归', 'knowledge_point': '损失函数', 'kp_ch': '误差反向传递算法'}]
8. [PASS] 性能：大数据量查询平均耗时
   -> repeat=5, scale=5000, avg_ms=251.64, p95_ms=255.53, threshold_ms=1200.0
9. [PASS] 错题累计：统计与 user_answers 一致
   -> inconsistent_count=0, samples=[]
10. [PASS] 错题累计：统计边界合法
   -> invalid_count=0, samples=[]

Summary: 8/10 通过
