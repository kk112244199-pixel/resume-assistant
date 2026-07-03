# 求职自评与面试准备助手

当前仓库处于**文档基线 + 第一阶段代码实现**。目前已完成需求、架构、提示词策略、AI 防错规则、需求覆盖矩阵、审查清单，以及配置层与数据模型层。

## 当前已交付
- `PRD.md`
- `Architecture.md`
- `PromptStrategy.md`
- `AI-Guardrails.md`
- `plan.md`
- `RTM.md`
- `ReviewChecklist.md`
- `.env.example`
- `config.py`
- `models.py`
- `requirements.txt`
- `tests/test_config.py`
- `tests/test_models.py`
- `prompts.py`
- `chains.py`
- `app.py`
- `file_parsers.py`
- `tests/test_chains.py`
- `scoring.py`
- `tests/test_scoring.py`
- `tests/test_file_parsers.py`
- `Dockerfile`
- `docker-compose.yml`
- `.dockerignore`
- `test_data/`
- `tests/test_test_data.py`

## 当前阶段目标
- 已完成：冻结需求、架构和提示词质量标准
- 已完成：第一阶段代码实现中的配置层与数据模型层
- 已完成：第二阶段代码实现中的 JD/简历解析链与并行解析入口
- 已完成：第三阶段代码实现中的规则评分逻辑
- 已完成：第四阶段代码实现中的面试题生成链与完整分析入口
- 已完成：第五阶段代码实现中的 Streamlit 单页面
- 已完成：第六阶段中的 Docker 文件与 3 组测试数据
- 已完成：静态联调验收（测试通过、Compose 配置通过）
- 已完成：JD 的 Markdown/Word 输入支持，简历的 PDF/Word 输入支持
- 待完成：使用真实 `.env` 做最终运行联调

## 后续代码规划
建议实现目录：

```text
resume-assistant/
├── app.py
├── chains.py
├── models.py
├── scoring.py
├── prompts.py
├── config.py
├── requirements.txt
├── Dockerfile
├── docker-compose.yml
├── test_data/
└── tests/
```

## 环境变量约定
参考 `.env.example`：
- `OPENAI_BASE_URL`
- `OPENAI_MODEL`
- `OPENAI_API_KEY`
- `STREAMLIT_SERVER_PORT`

## 启动方式
### 本地运行
```bash
streamlit run app.py --server.port 8501
```

### Docker Compose 运行
1. 基于 `.env.example` 创建 `.env`
2. 执行：

```bash
docker compose up -d
```

3. 在浏览器访问 `http://localhost:8892`

如果只想做静态配置检查，可以执行：

```bash
docker compose --env-file .env.example config
```

## 测试数据
`test_data/` 目录提供了 3 组可直接粘贴到页面中的测试数据：
- 高匹配：`high_match_jd.txt` + `high_match_resume.txt`
- 中匹配：`mid_match_jd.txt` + `mid_match_resume.txt`
- 低匹配：`low_match_jd.txt` + `low_match_resume.txt`

## 输入方式
- JD：支持直接粘贴文本，或上传 `Markdown(.md/.markdown)`、`Word(.docx)` 文件
- 简历：支持直接粘贴文本，或上传 `PDF(.pdf)`、`Word(.docx)` 文件
- 如果同时填写文本并上传文件，系统会优先使用上传文件内容

## 说明
- 当前核心功能、页面、部署文件与测试数据均已落地
- 已通过 `pytest` 和 `docker compose --env-file .env.example config` 静态校验
- 若要完成最终联调，只需准备真实 `.env` 后执行 `docker compose up -d`
- 所有后续实现应严格遵循 `Architecture.md`、`AI-Guardrails.md`、`RTM.md`
