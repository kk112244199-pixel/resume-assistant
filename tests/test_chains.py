from __future__ import annotations

import json

import pytest
from langchain_core.messages import AIMessage
from langchain_core.runnables import RunnableLambda

from chains import (
    build_interview_question_chain,
    build_jd_parse_chain,
    build_resume_parse_chain,
    run_full_analysis,
    run_parallel_parse,
)
from scoring import calculate_match_score


def _fake_llm_router():
    """根据提示词内容返回不同结构化 JSON，避免测试依赖真实模型。"""

    def _respond(prompt_value):
        text = prompt_value.to_string()
        if "请解析以下 JD 文本" in text:
            return AIMessage(
                content=json.dumps(
                    {
                        "job_title": "Python 后端工程师",
                        "company_name": "示例科技",
                        "required_skills": ["Python", "FastAPI", "MySQL"],
                        "preferred_skills": ["Docker", "Redis"],
                        "years_experience_required": "2 年以上",
                        "education_required": "本科及以上",
                    },
                    ensure_ascii=False,
                )
            )

        if "请基于以下信息生成面试题" in text:
            return AIMessage(
                content=json.dumps(
                    {
                        "questions": [
                            {
                                "question": "请说明你如何设计一个支持高并发的接口服务。",
                                "question_type": "拓展",
                                "focus": "系统设计与扩展性思维",
                                "answer_points": ["限流", "缓存", "数据库优化"],
                            },
                            {
                                "question": "如果服务响应变慢，你会如何定位瓶颈？",
                                "question_type": "拓展",
                                "focus": "排障与性能分析能力",
                                "answer_points": ["日志", "监控", "链路追踪"],
                            },
                            {
                                "question": "请谈谈你对数据库索引设计的理解。",
                                "question_type": "拓展",
                                "focus": "数据库基础与性能优化",
                                "answer_points": ["索引命中", "回表", "联合索引"],
                            },
                            {
                                "question": "在容器化部署中你会关注哪些问题？",
                                "question_type": "拓展",
                                "focus": "工程化与部署经验",
                                "answer_points": ["镜像大小", "环境隔离", "健康检查"],
                            },
                            {
                                "question": "请设计一个缓存与数据库一致性方案。",
                                "question_type": "拓展",
                                "focus": "缓存一致性设计",
                                "answer_points": ["先删缓存", "延迟双删", "异常兜底"],
                            },
                        ]
                    },
                    ensure_ascii=False,
                )
            )

        return AIMessage(
            content=json.dumps(
                {
                    "candidate_name": "张三",
                    "target_position": "Python 后端工程师",
                    "skills": [
                        {"name": "Python", "level": "熟练"},
                        {"name": "Docker", "level": "熟悉"},
                    ],
                    "experience_summary": "负责后端接口开发和容器化部署。",
                    "education_background": "本科，计算机科学与技术",
                    "years_experience": "2.5 年",
                },
                ensure_ascii=False,
            )
        )

    return RunnableLambda(_respond)


def test_jd_parse_chain_returns_structured_result() -> None:
    chain = build_jd_parse_chain(_fake_llm_router())

    result = chain.invoke({"jd_text": "招聘 Python 后端工程师，要求熟悉 FastAPI 和 MySQL。"})

    assert result.job_title == "Python 后端工程师"
    assert "Python" in result.required_skills
    assert result.company_name == "示例科技"


def test_jd_parse_chain_filters_hallucinated_skills() -> None:
    def fake_jd_llm(prompt_value):
        return AIMessage(
            content=json.dumps(
                {
                    "job_title": "AI 应用开发工程师",
                    "company_name": "示例科技",
                    "required_skills": ["AI 产品规划", "Prompt设计", "工作流搭建"],
                    "preferred_skills": ["AI 产品经验", "业务系统集成经验"],
                    "years_experience_required": "2 年以上",
                    "education_required": "本科及以上",
                },
                ensure_ascii=False,
            )
        )

    chain = build_jd_parse_chain(RunnableLambda(fake_jd_llm))
    jd_text = """
    岗位职责：
    负责 Prompt 设计、知识库应用、工作流搭建及基础接口联调；
    任职要求：
    有业务系统集成经验者优先。
    """

    result = chain.invoke({"jd_text": jd_text})

    assert "AI 产品规划" not in result.required_skills
    assert "Prompt设计" in result.required_skills
    assert "工作流搭建" in result.required_skills
    assert "业务系统集成经验" in result.preferred_skills


def test_jd_parse_chain_prefers_canonical_skills_over_action_phrases() -> None:
    def fake_jd_llm(prompt_value):
        return AIMessage(
            content=json.dumps(
                {
                    "job_title": "AI 应用开发工程师",
                    "company_name": "示例科技",
                    "required_skills": [
                        "AI应用场景挖掘",
                        "AI解决方案设计",
                        "Prompt设计",
                        "AI应用迭代优化",
                    ],
                    "preferred_skills": [
                        "AI项目落地经验",
                        "企业数字化经验",
                        "业务系统集成经验",
                    ],
                    "years_experience_required": "1-3 年",
                    "education_required": "本科及以上",
                },
                ensure_ascii=False,
            )
        )

    chain = build_jd_parse_chain(RunnableLambda(fake_jd_llm))
    jd_text = """
    岗位职责：
    负责 AI 应用方案设计、开发与落地，推动大模型能力在业务场景中的应用；
    负责 Prompt 设计、知识库应用、自动化流程配置及基础接口联调；
    任职要求：
    熟悉主流大模型及 AI 应用方式，对 Prompt、知识库、工作流、智能体等有一定理解；
    有企业数字化、业务系统集成、自动化流程或 AI 项目落地经验者优先。
    """

    result = chain.invoke({"jd_text": jd_text})

    assert "Prompt设计" in result.required_skills
    assert "知识库应用" in result.required_skills
    assert "工作流搭建" in result.required_skills
    assert "智能体" in result.required_skills
    assert "AI应用场景挖掘" not in result.required_skills
    assert "AI解决方案设计" not in result.required_skills
    assert "AI应用迭代优化" not in result.required_skills


def test_jd_parse_chain_does_not_treat_responsibility_landing_as_project_experience() -> None:
    def fake_jd_llm(prompt_value):
        return AIMessage(
            content=json.dumps(
                {
                    "job_title": "AI 应用开发工程师",
                    "company_name": "示例科技",
                    "required_skills": ["AI应用效果跟踪", "Prompt设计"],
                    "preferred_skills": ["AI项目落地经验", "智能体应用"],
                    "years_experience_required": "1-3 年",
                    "education_required": "本科及以上",
                },
                ensure_ascii=False,
            )
        )

    chain = build_jd_parse_chain(RunnableLambda(fake_jd_llm))
    jd_text = """
    岗位职责：
    负责 AI 应用方案设计、开发与落地，推动大模型能力在业务场景中的应用；
    持续跟踪 AI 应用效果，结合业务反馈进行迭代优化；
    任职要求：
    对 Prompt、知识库、工作流、智能体等有一定理解。
    """

    result = chain.invoke({"jd_text": jd_text})

    assert "AI应用效果跟踪" not in result.required_skills
    assert "AI项目落地经验" not in result.preferred_skills
    assert "智能体" in result.required_skills


def test_jd_parse_chain_keeps_only_canonical_labels() -> None:
    def fake_jd_llm(prompt_value):
        return AIMessage(
            content=json.dumps(
                {
                    "job_title": "AI 应用开发工程师",
                    "company_name": "示例科技",
                    "required_skills": ["功能开发", "数据处理", "简单功能开发", "接口联调", "Prompt设计"],
                    "preferred_skills": ["自动化流程配置", "业务系统集成经验"],
                    "years_experience_required": "1-3 年",
                    "education_required": "本科及以上",
                },
                ensure_ascii=False,
            )
        )

    chain = build_jd_parse_chain(RunnableLambda(fake_jd_llm))
    jd_text = """
    任职要求：
    负责 Prompt 设计、自动化流程配置及基础接口联调；
    具备基础开发能力，能够完成接口调用、数据处理及简单功能开发；
    有业务系统集成经验者优先。
    """

    result = chain.invoke({"jd_text": jd_text})

    assert "基础开发能力" in result.required_skills
    assert "接口联调" in result.required_skills
    assert "Prompt设计" in result.required_skills
    assert "功能开发" not in result.required_skills
    assert "数据处理" not in result.required_skills
    assert "简单功能开发" not in result.required_skills
    assert "业务系统集成经验" in result.preferred_skills
    assert "自动化流程配置" not in result.preferred_skills


def test_jd_parse_chain_drops_mixed_language_generic_ai_labels() -> None:
    def fake_jd_llm(prompt_value):
        return AIMessage(
            content=json.dumps(
                {
                    "job_title": "AI 应用开发工程师",
                    "company_name": "示例科技",
                    "required_skills": ["AI应用方式", "Prompt设计", "LangChain"],
                    "preferred_skills": [],
                    "years_experience_required": "1-3 年",
                    "education_required": "本科及以上",
                },
                ensure_ascii=False,
            )
        )

    chain = build_jd_parse_chain(RunnableLambda(fake_jd_llm))
    jd_text = """
    任职要求：
    熟悉主流大模型及 AI 应用方式，对 Prompt、知识库、工作流、智能体等有一定理解。
    具备 LangChain 开发经验者优先。
    """

    result = chain.invoke({"jd_text": jd_text})

    assert "AI应用方式" not in result.required_skills
    assert "Prompt设计" in result.required_skills
    assert "LangChain" in result.required_skills


def test_resume_parse_chain_returns_structured_result() -> None:
    chain = build_resume_parse_chain(_fake_llm_router())

    result = chain.invoke({"resume_text": "张三，2.5 年 Python 后端开发经验。"})

    assert result.candidate_name == "张三"
    assert result.skills[0].name == "Python"
    assert result.skills[0].level == "熟练"


def test_parallel_parse_returns_both_results() -> None:
    result = run_parallel_parse(
        jd_text="招聘 Python 后端工程师",
        resume_text="张三，求职 Python 后端工程师",
        llm=_fake_llm_router(),
    )

    assert result.jd_result.job_title == "Python 后端工程师"
    assert result.resume_result.candidate_name == "张三"


def test_interview_question_chain_returns_structured_questions() -> None:
    llm = _fake_llm_router()
    parsed = run_parallel_parse(
        jd_text="招聘 Python 后端工程师",
        resume_text="张三，求职 Python 后端工程师",
        llm=llm,
    )
    score_result = calculate_match_score(parsed.jd_result, parsed.resume_result)
    chain = build_interview_question_chain(llm)

    result = chain.invoke({"jd_result": parsed.jd_result, "score_result": score_result})

    assert len(result.questions) == 5
    assert result.questions[0].question_type == "拓展"
    assert "answer_points" in result.questions[0].model_dump()


def test_interview_question_chain_repairs_fenced_json_output() -> None:
    def fake_llm_router(prompt_value):
        text = prompt_value.to_string()
        if "请修复下面这段内容" in text:
            return AIMessage(
                content=json.dumps(
                    {
                        "questions": [
                            {
                                "question": "请说明你如何设计一套知识库检索流程。",
                                "question_type": "补充",
                                "focus": "RAG 与检索链路设计",
                                "answer_points": ["说明文档切分策略", "说明召回与重排思路"],
                            },
                            {
                                "question": "如果召回结果不稳定，你会先检查哪些环节？",
                                "question_type": "补充",
                                "focus": "问题排查能力",
                                "answer_points": ["检查切分质量", "检查召回参数", "检查提示词约束"],
                            },
                            {
                                "question": "请解释 Prompt 设计在结构化输出中的作用。",
                                "question_type": "补充",
                                "focus": "Prompt 工程基础",
                                "answer_points": ["约束字段格式", "降低模型漂移"],
                            },
                            {
                                "question": "你会如何验证接口联调是否稳定？",
                                "question_type": "补充",
                                "focus": "接口调试与验证",
                                "answer_points": ["核对请求参数", "核对返回字段", "补充异常日志"],
                            },
                            {
                                "question": "请说明自动化流程配置时最需要关注什么。",
                                "question_type": "补充",
                                "focus": "自动化流程设计",
                                "answer_points": ["明确触发条件", "保证失败兜底"],
                            },
                        ]
                    },
                    ensure_ascii=False,
                )
            )

        if "请基于以下信息生成面试题" in text:
            return AIMessage(
                content="""```json
{
  "questions": [
    {
      "question": "请解释 Prompt 设计时如何约束 JSON 输出？",
      "question_type": "补充",
      "focus": "结构化输出",
      "answer_points": ["可使用 {"字段": "值"} 这样的示例说明"]
    }
  ]
}
```"""
            )

        return _fake_llm_router().invoke(prompt_value)

    llm = RunnableLambda(fake_llm_router)
    parsed = run_parallel_parse(
        jd_text="招聘 Python 后端工程师",
        resume_text="张三，求职 Python 后端工程师",
        llm=llm,
    )
    score_result = calculate_match_score(parsed.jd_result, parsed.resume_result)
    chain = build_interview_question_chain(llm)

    result = chain.invoke({"jd_result": parsed.jd_result, "score_result": score_result})

    assert len(result.questions) == 5
    assert result.questions[0].question_type == "补充"


def test_full_analysis_returns_complete_result() -> None:
    result = run_full_analysis(
        jd_text="招聘 Python 后端工程师",
        resume_text="张三，求职 Python 后端工程师",
        llm=_fake_llm_router(),
    )

    assert result.result.jd_result.job_title == "Python 后端工程师"
    assert result.result.resume_result.candidate_name == "张三"
    assert result.result.score_result.total_score > 0
    assert len(result.result.interview_questions.questions) == 5


def test_parse_chain_rejects_empty_input() -> None:
    chain = build_jd_parse_chain(_fake_llm_router())

    with pytest.raises(ValueError) as exc_info:
        chain.invoke({"jd_text": "   "})

    message = str(exc_info.value)
    assert "JD 文本" in message
    assert "不能为空" in message
