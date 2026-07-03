# RTM：Requirement Traceability Matrix

| Requirement ID | 来源章节 | 原始要求 | 设计映射 | 实现映射 | 测试映射 | 验收方式 | 状态 | 备注/风险 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| R-01 | 2.1 | 支持 JD 解析 | `Architecture.md` 第 6.1 节 | 部分实现：`chains.py` JD 解析链 | 已实现：`tests/test_chains.py` | 输入 JD 后返回结构化字段 | 部分已实现 | 真实模型联调待完成 |
| R-02 | 2.1 | 输出岗位名称、公司名称、必须技能、优先技能、年限、学历 | `PRD.md` 第 4.1 节；`Architecture.md` 第 8.1 节 | 已实现：`models.py` `JDParseResult` | 已实现：`tests/test_models.py` | 字段齐全且格式正确 | 部分已实现 | 链路尚未接入模型调用 |
| R-03 | 2.1 | 支持简历解析 | `Architecture.md` 第 6.2 节 | 部分实现：`chains.py` 简历解析链 | 已实现：`tests/test_chains.py` | 输入简历后返回结构化字段 | 部分已实现 | 真实模型联调待完成 |
| R-04 | 2.1 | 输出姓名、求职意向、技能、经历摘要、教育背景、工作年限 | `PRD.md` 第 4.2 节；`Architecture.md` 第 8.2 节 | 已实现：`models.py` `ResumeParseResult` | 已实现：`tests/test_models.py` | 字段齐全且格式正确 | 部分已实现 | 链路尚未接入模型调用 |
| R-05 | 2.1 | 支持匹配度评分 | `Architecture.md` 第 6.3 节 | 已实现：`scoring.py` | 已实现：`tests/test_scoring.py` | 返回 0-100 分和明细 | 部分已实现 | LLM 润色总结待接入 |
| R-06 | 2.1 | 输出总分、必须技能匹配、优先技能匹配、工作年限匹配、总体评价 | `PRD.md` 第 4.3 节；`Architecture.md` 第 8.3 节 | 已实现：`models.py` `MatchScoreResult`、`scoring.py` | 已实现：`tests/test_models.py`、`tests/test_scoring.py` | 字段齐全，评价与分数一致 | 部分已实现 | 当前为规则总结，LLM 润色待完成 |
| R-07 | 2.1 | 支持面试题生成 | `Architecture.md` 第 6.4 节 | 部分实现：`chains.py` 面试题生成链 | 已实现：`tests/test_chains.py` | 根据匹配度生成题组 | 部分已实现 | 真实模型联调待完成 |
| R-08 | 2.1 | 输出问题内容、问题类型、考察点、参考答案要点 | `PRD.md` 第 4.4 节；`Architecture.md` 第 8.4 节 | 已实现：`models.py` `InterviewQuestion`、`chains.py` 题目链 | 已实现：`tests/test_models.py`、`tests/test_chains.py` | 题目结构完整 | 部分已实现 | 页面展示与真实模型联调待完成 |
| R-09 | 2.1 | 高匹配生成拓展题 | `PRD.md` 第 4.4 节；`PromptStrategy.md` 第 5.4 节 | 部分实现：题目链 Prompt 已约束 | 已实现：`tests/test_chains.py` 高匹配场景 | `>80` 生成拓展题 | 部分已实现 | 中低匹配真实模型行为待联调 |
| R-10 | 2.1 | 中匹配生成补充题 | 同上 | 待实现：题目链 Prompt | 待实现：中匹配场景测试 | `60-80` 生成补充题 | 已覆盖-待实现 | 边界值需统一 |
| R-11 | 2.1 | 低匹配生成基础题 | 同上 | 待实现：题目链 Prompt | 待实现：低匹配场景测试 | `<60` 生成基础题 | 已覆盖-待实现 | 题目不能跑偏 |
| R-12 | 3.1 | 单页面设计 | `Architecture.md` 第 3.1 节 | 部分实现：`app.py` | 待实现：界面验收 | 页面单页完成输入输出 | 部分已实现 | 需启动页面做人工验收 |
| R-13 | 3.1 | 输入区左 JD 右简历，底部分析按钮 | `PRD.md` 第 5.2 节 | 已实现：`app.py` 布局 | 待实现：UI 验收 | 布局符合要求 | 部分已实现 | 需人工确认显示效果 |
| R-14 | 3.1 | 输出区左评分右题目 | `PRD.md` 第 5.3 节 | 已实现：`app.py` 结果区 | 待实现：UI 验收 | 左右分区展示 | 部分已实现 | 需人工确认显示效果 |
| R-15 | 3.2 | 显示加载动画或进度提示 | `PRD.md` 第 5.4 节 | 已实现：`app.py` `st.spinner` | 待实现：交互验收 | 分析时有反馈 | 部分已实现 | 需页面运行验证 |
| R-16 | 3.2 | 面试题可折叠展开 | `PRD.md` 第 5.3 节 | 已实现：`app.py` `st.expander` | 待实现：UI 验收 | 默认折叠可展开 | 部分已实现 | 需页面运行验证 |
| R-17 | 4.1 | Python 3.10+ | `Architecture.md` 第 2 节 | 部分实现：`requirements.txt` 已补齐 Python 生态依赖 | 待实现：环境检查 | 依赖与镜像使用 3.10+ | 部分已实现 | Dockerfile 阶段落实 |
| R-18 | 4.1 | 使用 LangChain | `Architecture.md` 第 4.1 节 | 部分实现：`chains.py`、`prompts.py` | 已实现：`tests/test_chains.py` | 链路实际使用 LangChain | 部分已实现 | 评分链和题目链待补齐 |
| R-19 | 4.1 | 使用 ChatOpenAI 通用接入 | `Architecture.md` 第 4.2 节 | 待实现：`config.py` + 模型初始化 | 待实现：配置测试 | 可切换兼容模型 | 已覆盖-待实现 | 环境变量注入 |
| R-20 | 4.1 | 使用 Streamlit | `Architecture.md` 第 4.7 节 | 已实现：`app.py` | 待实现：运行测试 | 页面由 Streamlit 驱动 | 部分已实现 | 需实际启动验证 |
| R-21 | 4.1 | 使用 Docker + Docker Compose | `Architecture.md` 第 4.8 节 | 已实现：`Dockerfile`、`docker-compose.yml` | 已实现：`docker compose --env-file .env.example config` 静态校验 | `docker compose up -d` 成功 | 部分已实现 | 已完成静态校验，真实容器启动待用户提供可用 API 配置 |
| R-22 | 4.2 | `base_url`、`model`、`api_key` 来自环境变量 | `Architecture.md` 第 9 节；`AI-Guardrails.md` 第 3.1 节 | 已实现：`config.py`、`.env.example`、`docker-compose.yml` | 已实现：`tests/test_config.py` | 无硬编码 | 部分已实现 | 运行期接入链路已完成，待 Docker 联调 |
| R-23 | 4.4 | 宿主机端口 8892 | `PRD.md` 第 6.3 节 | 已实现：`docker-compose.yml` | 已实现：`docker compose --env-file .env.example config` 静态校验 | 8892 可访问 | 部分已实现 | 端口映射已校验，真实访问待容器启动 |
| R-24 | 5 | 准备 3 组测试数据 | `plan.md` 第 5 阶段 | 已实现：`test_data/` | 已实现：`tests/test_test_data.py` | 可直接粘贴使用 | 已实现 | 高中低 3 档已齐全 |
| R-25 | 6 | 功能完整性评分维度 | `PRD.md` 第 9 节 | 待实现：功能全链路 | 待实现：验收清单 | 四功能可演示 | 已覆盖-待实现 | 最终验收重点 |
| R-26 | 6 | LangChain 组件应用评分维度 | `Architecture.md` 第 4 节；`PromptStrategy.md` 第 4 节 | 待实现：链路代码 | 待实现：代码审查 | 组件使用合理可解释 | 已覆盖-待实现 | 答辩重点 |
| R-27 | 6 | 输出质量评分维度 | `PRD.md` 第 9 节 | 部分实现：规则评分和面试题链已落地 | 已实现：`tests/test_scoring.py`、`tests/test_chains.py` 样例覆盖 | 分析与题目有针对性 | 部分已实现 | 页面展示与真实模型联调待完成 |
| R-28 | 6 | 界面体验评分维度 | `PRD.md` 第 5 节 | 部分实现：Streamlit 页面已落地 | 待实现：UI 验收 | 页面清晰顺畅 | 部分已实现 | 需人工走查和运行演示 |
| R-29 | 6 | Docker 部署评分维度 | `PRD.md` 第 6.3 节 | 部分实现：部署文件已齐全 | 已实现：静态配置检查与测试通过 | 一键启动成功 | 部分已实现 | 真实启动仍依赖用户本地 `.env` 中的可用模型配置 |

## 使用说明
- 当前 RTM 处于“文档基线已完成，代码待实现”状态
- 后续每完成一轮实现，都应更新“实现映射”“测试映射”“状态”
