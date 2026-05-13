写一个脚本,后端接入deepseek,apikey为<YOUR_DEEPSEEK_API_KEY>,生成机器学习课程中 线性回归 logistic回归  线性判别分析 神经网络与脑科学 误差反向传递算法  深度学习 mindspore 支持向量机 机器学习模型评估 贝叶斯分类器  网络机器学习  集成学习  聚类 主成分分析和非负矩阵分析  机器学习相关理论这些章节的questions knowledge_points  errors extensions  diagnosis_rules知识图谱,并且接入./DB/ml_course.db,格式参照上述数据库,生成的知识图谱文件放在./DB目录,每章的questions为10道,extensions每章不少于三个拓展阅读,knowledge_points每章不少于三个



修改ml＿course.db,为questions表增加列:学生做本题次数 int型,只有teacher型用户可以访问

学生做错次数 int 型 只有teacher型用户可以访问,用户类型参考users表中的“user_type”



根据./DB/ml_course.db中的数据,制作机器学习AI助教,生成前端项目文件夹和后端项目文件夹,后端接入deepseek,apikey为<YOUR_DEEPSEEK_API_KEY>,后端接入./DB/ml_course.db,使用绝对路径,服务器端口号选择8070

首页设置注册登录系统,注册登陆用户格式参照ml_course.db中的user表,，注册时输入一个10位ID，20位以内的用户名，8-16位的密码，指定用户类型为教师或学生，注册时加上一个图形数字验证码，注册成功后提示注册成功并且返回首页

登陆成功后,页面右上角可以选择退出登录

学生端:可选择做练习或者浏览历史做题记录和学情报告

练习界面可以选择每个章节练习或者综合练习,章节练习包括数据库questions同一章节下的题,综合练习为每章节下随机抽一到五题,总共组成50题,学生的做题情况实时输入进数据库的user＿answers表，并且同步到questions表的“attempt_count”（这题被做的次数）列和”wrong_count“（这题做错的次数）列，页面下方有提交结果按钮

练习结束后，进入解析界面,根据数据库中的errors表显示每题的错误原因,解析界面下方有生成学情报告按钮和重新练习按钮,重新练习按钮返回练习界面

学情报告界面,根据数据库的diagnosis_rules knowledge_points表,接入deepseek生成学情报告,以html格式保存为./DB/stu_"学生ID"/"报告ID".html,可供"浏览历史做题记录"调用浏览,学情报告界面下方有返回首页和拓展阅读按钮

拓展阅读界面,根据数据库的extensions knowledge_points表,接入deepseek生成拓展学习推荐页面,并且联网检索相关学习资源的链接,可供跳转,页面下方有返回首页按钮



教师端:接入数据库中的questions_teacher视图进行查询，其视图定义语句如下
CREATE VIEW IF NOT EXISTS questions_teacher AS
SELECT 
    question_id,
    chapter,
    knowledge_point,
    question_text,
    options,
    correct_answer,
    difficulty,
    tags,
    attempt_count,
    wrong_count
FROM questions;

学生监测模块：可以查看每位学生的做题情况，历史学情报告

章节监测模块：可以根据章节查看每个题目的错误率，错误率用统计图进行可视化





你是一个全栈开发 AI 助手，请根据以下要求生成一个完整的机器学习课程管理系统项目，包含前端项目文件夹和后端项目文件夹，并实现学生端和教师端功能。请严格遵循以下要求：

1. 数据库：
   - 数据库文件路径：./DB/ml_course.db（使用绝对路径）
   - 注册登录用户信息格式参照 user 表
   - 学生做题数据存入 user_answers 表，并更新 questions 表的 attempt_count 和 wrong_count
   - 学生学情报告使用 diagnosis_rules 和 knowledge_points 表生成
   - 拓展阅读使用 extensions 和 knowledge_points 表生成
   - 教师端使用 questions_teacher 视图查询题目
   - 错误解析使用 errors 表

2. 后端：
   - 接入 DeepSeek，API key 为 <YOUR_DEEPSEEK_API_KEY>
   - 使用数据库 ./DB/ml_course.db
   - 服务器端口号 8070
   - 提供用户注册、登录、登出接口
   - 学生端接口：
     - 获取章节题目和综合题目
     - 提交答案，更新 user_answers 和 questions 表
     - 生成学情报告，保存为 ./DB/stu_"学生ID"/"报告ID".html
     - 获取历史做题记录和学情报告
     - 获取拓展阅读推荐及相关学习资源链接
   - 教师端接口：
     - 查询题目（questions_teacher 视图）
     - 查看学生做题情况和历史学情报告
     - 按章节查看每题错误率，返回可视化统计数据

3. 前端：
   - 首页：
     - 注册/登录系统，注册要求：
       - 10位 ID，20 位以内用户名，8~16位密码
       - 指定用户类型：教师或学生
       - 图形数字验证码
       - 注册成功提示并返回首页
     - 登录成功后，页面右上角显示退出登录按钮
   - 学生端：
     - 可选择练习或浏览历史做题记录和学情报告
     - 练习界面：
       - 可选择章节练习或综合练习
       - 章节练习：数据库 questions 同一章节下题目
       - 综合练习：每章节随机抽 1~5 题，总共 50 题
       - 实时记录做题情况到数据库
       - 页面下方有“提交结果”按钮
     - 解析界面：
       - 显示每题错误原因（来自 errors 表）
       - 下方有“生成学情报告”和“重新练习”按钮
     - 学情报告界面：
       - 调用 DeepSeek 生成报告
       - HTML 保存路径：./DB/stu_"学生ID"/"报告ID".html
       - 下方有“返回首页”和“拓展阅读”按钮
     - 拓展阅读界面：
       - 调用 DeepSeek 生成学习推荐页面
       - 联网检索相关学习资源链接
       - 下方有“返回首页”按钮
   - 教师端：
     - 查询题目（questions_teacher 视图）
     - 学生监测模块：查看每位学生做题情况、历史学情报告
     - 章节监测模块：查看每题错误率并用统计图可视化

4. 项目结构：
   - 前端和后端分别独立文件夹
   - 后端提供 REST API 与前端交互
   - 所有路径使用绝对路径

请生成完整的前后端项目代码目录结构和必要的文件示例，确保系统功能完整，可运行，并注释清楚每个模块的作用。前端可以使用现代框架（如 React 或 Vue），后端可以使用 Python Flask 或 Node.js Express。