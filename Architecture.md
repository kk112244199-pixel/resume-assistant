# Architecture：求职自评与面试准备助手

## 1. 架构目标
本架构在严格遵循 `Python 3.10+ + LangChain + Streamlit + Docker Compose` 的约束下，追求 4 个目标：

- 满足作业全部功能与部署要求
- 让 LangChain 组件选择与链路拆分可解释、可答辩
- 避免“一个大 Prompt 干到底”的黑盒式实现
- 为后续代码实现提供决策完整的结构边界

## 2. 设计原则
- `需求优先`：所有设计必须回到指导书，不做无关扩展
- `结构化优先`：JD、简历、评分、题目都优先输出结构化结果
- `规则与模型混合`：能规则化的地方不用纯模型猜测
- `配置外置`：模型地址、模型名、密钥、端口全部来自环境变量
- `答辩友好`：链路、组件、职责边界必须容易说明
- `轻量实现`：不引入微服务、消息队列、向量库等过度设计

## 3. 总体架构
系统采用单体单页面架构，分为 4 层：

### 3.1 表现层
- 技术：`Streamlit`
- 职责：接收 JD 和简历文本，触发分析，展示评分结果和面试题

### 3.2 应用编排层
- 技术：Python 应用服务逻辑
- 职责：校验输入、调用 LangChain 链路、汇总结果、处理异常、返回页面展示数据

### 3.3 领域能力层
- 职责：定义数据模型、评分规则、题型选择规则、结果格式

### 3.4 AI 链路层
- 技术：`ChatOpenAI + ChatPromptTemplate + LCEL + RunnableParallel + PydanticOutputParser`
- 职责：实现 JD 解析、简历解析、自然语言总结、面试题生成

## 4. 技术选型与理由
### 4.1 LangChain
#### 为什么选
- 作业明确要求必须使用
- 适合展示链路编排、结构化输出和组件组合能力

#### 为什么适合当前作业约束
- 当前项目核心不是复杂 Agent，而是可解释的任务链路
- LangChain 能比直接 SDK 拼接更清晰地表达“输入 -> Prompt -> 模型 -> 解析器”

#### 为什么这样组合
- 用 PromptTemplate 规范任务输入
- 用 LCEL 组织链路
- 用 RunnableParallel 并发执行 JD 与简历解析
- 用 OutputParser 保证结构化输出稳定

### 4.2 ChatOpenAI
#### 为什么选
- 指导书要求使用通用兼容 OpenAI API 协议的方案

#### 为什么适合当前作业约束
- 支持 `base_url + model + api_key` 的统一接入
- 可兼容 DeepSeek、Kimi、MiniMax、通义千问等平台

#### 为什么这样组合
- 作为所有 LLM 调用的统一入口，避免不同模型 SDK 分裂

### 4.3 ChatPromptTemplate
#### 为什么选
- JD 解析、简历解析、题目生成都依赖稳定任务指令

#### 为什么适合当前作业约束
- 有利于显式定义角色、输出要求、字段约束与防错要求

#### 为什么这样组合
- 每条链用独立 Prompt，避免任务语义混杂

### 4.4 LCEL
#### 为什么选
- 是当前 LangChain 组合链路的主流写法之一

#### 为什么适合当前作业约束
- 能清楚表达链式执行与数据流转
- 比旧式 `LLMChain` 更符合现代 LangChain 风格

#### 为什么这样组合
- 便于后续把 Prompt、Model、Parser 写成线性管道

### 4.5 RunnableParallel
#### 为什么选
- JD 解析与简历解析互不依赖

#### 为什么适合当前作业约束
- 可降低整体等待时间
- 可在答辩中体现合理的并行设计

#### 为什么这样组合
- 先并行解析，再进入评分与题目生成

### 4.6 PydanticOutputParser
#### 为什么选
- 项目核心在结构化字段提取，不适合只返回自由文本

#### 为什么适合当前作业约束
- 可将字段完整性与类型约束显式化
- 有助于降低模型输出漂移风险

#### 为什么这样组合
- 解析链输出结构体，评分链消费结构体，减少文本二次理解损失

### 4.7 Streamlit
#### 为什么选
- 作业明确要求

#### 为什么适合当前作业约束
- 适合快速构建单页面演示应用
- 学习和部署成本低

#### 为什么这样组合
- 作为输入输出界面，不承担复杂业务逻辑

### 4.8 Docker 与 Docker Compose
#### 为什么选
- 作业明确要求一键启动

#### 为什么适合当前作业约束
- 统一运行环境，降低依赖差异问题

#### 为什么这样组合
- Dockerfile 负责镜像构建
- docker-compose.yml 负责端口映射和环境变量注入

## 5. 模块划分
建议代码实现时按以下模块划分：

- `app.py`
  Streamlit 页面入口
- `chains.py`
  LangChain 链路定义与编排
- `models.py`
  Pydantic 数据模型
- `scoring.py`
  规则评分逻辑
- `config.py`
  环境变量读取与配置校验
- `prompts.py`
  各链 Prompt 常量
- `test_data/`
  3 组测试数据
- `tests/`
  链路、评分和配置测试

## 6. 链路拆分设计
### 6.1 JD 解析链
#### 输入
- 原始 JD 文本

#### 输出
- `JDParseResult`

#### 使用组件
- `ChatPromptTemplate`
- `ChatOpenAI`
- `PydanticOutputParser`
- `LCEL`

#### 组合顺序
`JD 文本 -> JD 解析 Prompt -> ChatOpenAI -> OutputParser -> JD 结构化结果`

#### 为什么这样拆
- JD 解析是独立任务，字段固定，适合单链完成

#### 错误点与兜底
- 模型漏字段：要求所有字段必须返回，缺失时标记“未明确说明”
- 输出格式错误：由 Parser 拦截并触发重试或异常提示

### 6.2 简历解析链
#### 输入
- 原始简历文本

#### 输出
- `ResumeParseResult`

#### 使用组件
- `ChatPromptTemplate`
- `ChatOpenAI`
- `PydanticOutputParser`
- `LCEL`

#### 组合顺序
`简历文本 -> 简历解析 Prompt -> ChatOpenAI -> OutputParser -> 简历结构化结果`

#### 为什么这样拆
- 简历解析和 JD 解析职责不同，但结构模式相似，便于并行

#### 错误点与兜底
- 技能熟练度表述不统一：Prompt 约束输出为有限枚举
- 工作年限难以直接提取：允许给出“估算值 + 说明”

### 6.3 匹配评分链
#### 输入
- `JDParseResult`
- `ResumeParseResult`

#### 输出
- `MatchScoreResult`

#### 使用组件
- 规则函数
- `ChatPromptTemplate`
- `ChatOpenAI`
- `PydanticOutputParser` 或结果格式化器

#### 组合顺序
`结构化 JD + 结构化简历 -> 规则评分 -> 总结 Prompt -> ChatOpenAI -> 总体评价`

#### 为什么这样拆
- 分数由规则确定更稳定
- 文本总结由模型生成更自然

#### 错误点与兜底
- 分值解释与分数不一致：总结 Prompt 中必须注入实际分数和证据项

### 6.4 面试题生成链
#### 输入
- `MatchScoreResult`
- 缺失技能与薄弱点

#### 输出
- `InterviewQuestionSet`

#### 使用组件
- `ChatPromptTemplate`
- `ChatOpenAI`
- `PydanticOutputParser`

#### 组合顺序
`匹配结果 -> 题目生成 Prompt -> ChatOpenAI -> OutputParser -> 题目列表`

#### 为什么这样拆
- 面试题强依赖匹配结果，独立成链更易控制题型策略

#### 错误点与兜底
- 题型与分数区间不匹配：Prompt 必须显式绑定高、中、低三档规则
- 只给问题不给答案：模型输出结构要求包含参考答案要点

### 6.5 总编排链
#### 输入
- JD 文本
- 简历文本

#### 输出
- 页面展示所需完整结果

#### 使用组件
- `RunnableParallel`
- 各子链

#### 组合顺序
`输入校验 -> 并行解析 JD/简历 -> 规则评分 -> 生成总结 -> 生成面试题 -> 聚合结果`

#### 为什么这样拆
- 保持总流程清晰，同时避免把所有逻辑塞进页面层

#### 错误点与兜底
- 任一子链失败时返回用户可理解错误信息
- 不在 Streamlit 页面中混写复杂业务逻辑

## 7. 数据流
1. 用户输入 JD 与简历文本
2. 应用层校验非空与长度
3. 编排层并行调用 JD 解析链和简历解析链
4. 应用层根据结构化结果执行规则评分
5. LLM 生成总体评价
6. LLM 根据评分区间生成面试题
7. 前端展示评分卡片与可折叠题目列表

## 8. 关键数据模型
### 8.1 JDParseResult
- job_title
- company_name
- required_skills
- preferred_skills
- years_experience_required
- education_required

### 8.2 ResumeParseResult
- candidate_name
- target_position
- skills
- experience_summary
- education_background
- years_experience

### 8.3 MatchScoreResult
- total_score
- required_skill_matches
- preferred_skill_matches
- years_match
- overall_comment

### 8.4 InterviewQuestion
- question
- question_type
- focus
- answer_points

## 9. 配置设计
必须由环境变量提供：

- `OPENAI_BASE_URL`
- `OPENAI_MODEL`
- `OPENAI_API_KEY`
- `STREAMLIT_SERVER_PORT`

设计原因：
- 满足作业对兼容模型切换的要求
- 避免硬编码
- 支持 Docker Compose 注入

## 10. 异常处理策略
- 输入为空：页面层直接阻止提交
- 模型配置缺失：启动时校验并给出明确错误
- 结构化解析失败：返回“解析失败，请重试或调整文本格式”
- 模型超时：显示友好错误，不暴露底层堆栈
- 字段缺失：以“未明确说明”填充，保证结构完整

## 11. 为什么不选这些方案
- 不选纯 OpenAI SDK 直连：链路可读性和结构化约束较弱
- 不选前后端分离：超出作业边界，增加不必要复杂度
- 不选 Agent：当前任务是固定流程，不需要复杂决策代理
- 不选长期 Memory：当前任务是单次分析，不需要会话记忆系统

## 12. 可实施性结论
该架构满足：
- 指导书全部显性要求
- LangChain 组件应用评分项
- 可解释的链路拆分
- Docker 化部署约束
- 后续代码实现的低风险落地
