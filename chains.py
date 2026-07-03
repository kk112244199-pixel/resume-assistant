"""LangChain 链路定义与总编排入口。"""

from __future__ import annotations

from dataclasses import dataclass
import re

from langchain_core.output_parsers import PydanticOutputParser
from langchain_core.runnables import RunnableLambda, RunnableParallel
from langchain_openai import ChatOpenAI

from config import AppConfig
from models import AnalysisResult, InterviewQuestionSet, JDParseResult, ResumeParseResult
from prompts import (
    INTERVIEW_QUESTION_PROMPT,
    INTERVIEW_QUESTION_REPAIR_PROMPT,
    JD_PARSE_PROMPT,
    RESUME_PARSE_PROMPT,
)
from scoring import calculate_match_score


@dataclass
class ParsedDocuments:
    """总编排阶段的并行解析结果。"""

    jd_result: JDParseResult
    resume_result: ResumeParseResult


@dataclass
class AnalysisArtifacts:
    """完整分析流程的聚合结果。"""

    result: AnalysisResult


def _validate_non_empty_text(value: str, field_name: str) -> str:
    """在进入模型前先做基础校验，避免把空文本送给 LLM。"""

    if not value or not value.strip():
        raise ValueError(f"{field_name} 不能为空")
    return value.strip()


def _normalize_source_text(value: str) -> str:
    """统一 JD 文本匹配口径，减少标点和空白对净化逻辑的影响。"""

    return re.sub(r"[\s:：,，、;；()（）【】\[\]\-_/]+", "", value.lower())


JD_REQUIRED_CATALOG: list[tuple[str, list[str]]] = [
    ("Prompt设计", ["prompt设计", "prompt 设计"]),
    ("知识库应用", ["知识库应用", "知识库", "rag"]),
    ("工作流搭建", ["工作流搭建", "工作流", "workflow", "langgraph"]),
    ("智能体", ["智能体", "agent"]),
    ("接口联调", ["接口联调", "接口调用", "api调用", "rest api"]),
    ("自动化流程配置", ["自动化流程配置", "自动化流程"]),
    ("AI工具接入", ["ai工具接入", "工具接入"]),
    ("基础开发能力", ["基础开发能力", "数据处理", "简单功能开发"]),
    ("主流大模型应用", ["主流大模型", "大模型", "gpt", "deepseek", "qwen", "claude"]),
]

JD_PREFERRED_CATALOG: list[tuple[str, list[str]]] = [
    ("企业数字化经验", ["企业数字化"]),
    ("业务系统集成经验", ["业务系统集成", "oa", "crm", "erp"]),
    ("自动化流程经验", ["自动化流程"]),
    ("AI项目落地经验", ["ai项目落地", "ai项目建设", "ai项目经验"]),
]

GENERIC_ACTION_TERMS = [
    "场景挖掘",
    "方案设计",
    "效果评估",
    "迭代优化",
    "快速验证",
    "业务反馈",
    "推动上线",
    "推进上线",
]

JD_MODEL_SKILL_CANONICAL_MAP: list[tuple[str, list[str]]] = [
    ("Prompt设计", ["prompt设计", "prompt工程", "prompt"]),
    ("知识库应用", ["知识库应用", "知识库", "rag"]),
    ("工作流搭建", ["工作流搭建", "工作流", "workflow"]),
    ("智能体", ["智能体", "智能体应用", "agent"]),
    ("接口联调", ["接口联调", "基础接口联调", "接口调用", "api调用"]),
    ("自动化流程配置", ["自动化流程配置", "自动化流程"]),
    ("AI工具接入", ["ai工具接入", "工具接入"]),
    ("基础开发能力", ["基础开发能力"]),
    ("主流大模型应用", ["主流大模型", "大模型应用", "主流模型"]),
    ("企业数字化经验", ["企业数字化经验", "企业数字化"]),
    ("业务系统集成经验", ["业务系统集成经验", "业务系统集成"]),
    ("自动化流程经验", ["自动化流程经验"]),
    ("AI项目落地经验", ["ai项目落地经验", "ai项目建设", "ai项目经验"]),
]


def _extract_catalog_skills(raw_jd_text: str, catalog: list[tuple[str, list[str]]]) -> list[str]:
    """从原始 JD 文本中按轻量规则提取关键能力标签。"""

    normalized_jd_text = _normalize_source_text(raw_jd_text)
    extracted: list[str] = []

    for skill_name, aliases in catalog:
        if any(_normalize_source_text(alias) in normalized_jd_text for alias in aliases):
            extracted.append(skill_name)

    return extracted


def _is_skill_supported_by_raw_text(
    skill_name: str,
    raw_jd_text: str,
    catalog: list[tuple[str, list[str]]],
) -> bool:
    """确认规范技能标签能否被原始 JD 文本直接支撑。"""

    normalized_jd_text = _normalize_source_text(raw_jd_text)
    normalized_skill_name = _normalize_source_text(skill_name)

    for canonical_name, aliases in catalog:
        if _normalize_source_text(canonical_name) != normalized_skill_name:
            continue
        alias_candidates = [canonical_name, *aliases]
        return any(_normalize_source_text(alias) in normalized_jd_text for alias in alias_candidates)

    return normalized_skill_name in normalized_jd_text


def _extract_required_skills_from_jd(raw_jd_text: str) -> list[str]:
    """按当前作业场景做保守的必备技能提取，尽量避免把职责句误当技能。"""

    normalized_jd_text = _normalize_source_text(raw_jd_text)
    extracted: list[str] = []

    def _add_if_missing(skill_name: str) -> None:
        if skill_name not in extracted:
            extracted.append(skill_name)

    if "prompt" in normalized_jd_text:
        _add_if_missing("Prompt设计")
    if "知识库" in normalized_jd_text or "rag" in normalized_jd_text:
        _add_if_missing("知识库应用")
    if "工作流" in normalized_jd_text or "workflow" in normalized_jd_text or "langgraph" in normalized_jd_text:
        _add_if_missing("工作流搭建")
    if "智能体" in normalized_jd_text or "agent" in normalized_jd_text:
        _add_if_missing("智能体")
    if "接口联调" in normalized_jd_text or ("接口" in normalized_jd_text and "联调" in normalized_jd_text):
        _add_if_missing("接口联调")
    if "自动化流程配置" in normalized_jd_text or "自动化流程" in normalized_jd_text:
        _add_if_missing("自动化流程配置")
    if "ai工具接入" in normalized_jd_text or "工具接入" in normalized_jd_text:
        _add_if_missing("AI工具接入")
    if "基础开发能力" in normalized_jd_text or (
        "接口调用" in normalized_jd_text and "数据处理" in normalized_jd_text and "简单功能开发" in normalized_jd_text
    ):
        _add_if_missing("基础开发能力")
    if "主流大模型" in normalized_jd_text or "大模型" in normalized_jd_text:
        _add_if_missing("主流大模型应用")

    return extracted


def _extract_preferred_skills_from_jd(raw_jd_text: str) -> list[str]:
    """按优先条件和经验条件提取加分项，避免把职责里的“落地”误判成项目经验。"""

    normalized_jd_text = _normalize_source_text(raw_jd_text)
    extracted: list[str] = []

    def _add_if_missing(skill_name: str) -> None:
        if skill_name not in extracted:
            extracted.append(skill_name)

    if "企业数字化" in normalized_jd_text:
        _add_if_missing("企业数字化经验")
    if "业务系统集成" in normalized_jd_text or any(key in normalized_jd_text for key in ["oa", "crm", "erp"]):
        _add_if_missing("业务系统集成经验")
    if "自动化流程" in normalized_jd_text:
        _add_if_missing("自动化流程经验")
    if any(key in normalized_jd_text for key in ["ai项目落地", "ai项目建设", "ai项目经验"]):
        _add_if_missing("AI项目落地经验")

    return extracted


def _merge_skill_lists(primary: list[str], secondary: list[str]) -> list[str]:
    """合并技能列表并去重，优先保留主列表顺序。"""

    merged: list[str] = []
    seen: set[str] = set()
    for skill in [*primary, *secondary]:
        normalized_skill = _normalize_source_text(skill)
        if normalized_skill and normalized_skill not in seen:
            seen.add(normalized_skill)
            merged.append(skill)
    return merged


def _filter_skills_by_source_text(skills: list[str], raw_jd_text: str) -> list[str]:
    """保守过滤掉明显不在原始 JD 文本中出现的幻觉技能项。"""

    normalized_jd_text = _normalize_source_text(raw_jd_text)
    filtered_skills: list[str] = []
    forbidden_terms = ["产品", "规划", "用户研究", "数据分析"]

    for skill in skills:
        normalized_skill = _normalize_source_text(skill)
        if not normalized_skill:
            continue

        if normalized_skill in normalized_jd_text:
            filtered_skills.append(skill)
            continue

        should_drop = False
        for term in forbidden_terms:
            normalized_term = _normalize_source_text(term)
            if normalized_term in normalized_skill and normalized_term not in normalized_jd_text:
                should_drop = True
                break

        if not should_drop:
            filtered_skills.append(skill)

    return filtered_skills


def _is_explicit_skill_label(skill: str) -> bool:
    """过滤掉更像职责描述的抽象短语，优先保留可用于评分的能力标签。"""

    normalized_skill = _normalize_source_text(skill)
    if not normalized_skill:
        return False

    if any(_normalize_source_text(term) in normalized_skill for term in GENERIC_ACTION_TERMS):
        return False

    if len(skill.strip()) > 16 and "经验" not in skill:
        return False

    return True


def _canonicalize_model_skill(skill: str) -> str | None:
    """把模型输出的近义技能名归一到系统内部的规范标签。"""

    normalized_skill = _normalize_source_text(skill)
    if not normalized_skill:
        return None

    for canonical_name, aliases in JD_MODEL_SKILL_CANONICAL_MAP:
        alias_candidates = [canonical_name, *aliases]
        if any(_normalize_source_text(alias) in normalized_skill for alias in alias_candidates):
            return canonical_name

    if re.fullmatch(r"[A-Za-z0-9.+#\-/\s]+", skill.strip()) and _is_explicit_skill_label(skill):
        return skill

    return None


def _select_jd_skills(
    raw_jd_text: str,
    model_skills: list[str],
    catalog: list[tuple[str, list[str]]],
    extractor,
) -> list[str]:
    """优先使用原文可验证的规范标签，再补充少量可保留的模型结果。"""

    extracted_skills = _merge_skill_lists(
        extractor(raw_jd_text),
        _extract_catalog_skills(raw_jd_text, catalog),
    )
    allowed_skill_names = {_normalize_source_text(skill_name) for skill_name, _ in catalog}
    canonical_model_skills: list[str] = []
    for skill in _filter_skills_by_source_text(model_skills, raw_jd_text):
        canonical_skill = _canonicalize_model_skill(skill)
        if (
            canonical_skill
            and (
                _normalize_source_text(canonical_skill) in allowed_skill_names
                or re.fullmatch(r"[A-Za-z0-9.+#\-/\s]+", canonical_skill.strip())
            )
            and _is_skill_supported_by_raw_text(canonical_skill, raw_jd_text, catalog)
        ):
            canonical_model_skills.append(canonical_skill)
    return _merge_skill_lists(extracted_skills, canonical_model_skills)


def _sanitize_jd_result(raw_jd_text: str, result: JDParseResult) -> JDParseResult:
    """对模型返回的 JD 结构做轻量净化，去掉明显未在原文出现的技能项。"""

    return JDParseResult(
        job_title=result.job_title,
        company_name=result.company_name,
        required_skills=_select_jd_skills(
            raw_jd_text,
            result.required_skills,
            JD_REQUIRED_CATALOG,
            _extract_required_skills_from_jd,
        ),
        preferred_skills=_select_jd_skills(
            raw_jd_text,
            result.preferred_skills,
            JD_PREFERRED_CATALOG,
            _extract_preferred_skills_from_jd,
        ),
        years_experience_required=result.years_experience_required,
        education_required=result.education_required,
    )


def create_llm(config: AppConfig) -> ChatOpenAI:
    """统一创建模型实例，避免不同链路重复拼接配置。"""

    return ChatOpenAI(
        base_url=config.openai_base_url,
        model=config.openai_model,
        api_key=config.openai_api_key,
        temperature=0,
    )


def build_jd_parse_chain(llm) -> RunnableLambda:
    """构建 JD 解析链。"""

    parser = PydanticOutputParser(pydantic_object=JDParseResult)
    validation_step = RunnableLambda(
        lambda payload: {
            "jd_text": _validate_non_empty_text(payload["jd_text"], "JD 文本"),
            "format_instructions": parser.get_format_instructions(),
        }
    )
    sanitize_step = RunnableLambda(
        lambda result_and_input: _sanitize_jd_result(
            raw_jd_text=result_and_input["jd_text"],
            result=result_and_input["parsed_result"],
        )
    )
    return (
        validation_step
        | RunnableLambda(lambda payload: {"prompt_input": payload, "jd_text": payload["jd_text"]})
        | RunnableLambda(
            lambda payload: {
                "jd_text": payload["jd_text"],
                "parsed_result": (JD_PARSE_PROMPT | llm | parser).invoke(payload["prompt_input"]),
            }
        )
        | sanitize_step
    )


def build_resume_parse_chain(llm) -> RunnableLambda:
    """构建简历解析链。"""

    parser = PydanticOutputParser(pydantic_object=ResumeParseResult)
    validation_step = RunnableLambda(
        lambda payload: {
            "resume_text": _validate_non_empty_text(payload["resume_text"], "简历文本"),
            "format_instructions": parser.get_format_instructions(),
        }
    )
    return validation_step | RESUME_PARSE_PROMPT | llm | parser


def build_parallel_parse_chain(llm) -> RunnableParallel:
    """并行解析 JD 与简历。"""

    return RunnableParallel(
        jd_result=build_jd_parse_chain(llm),
        resume_result=build_resume_parse_chain(llm),
    )


def build_interview_question_chain(llm) -> RunnableLambda:
    """构建面试题生成链。"""

    parser = PydanticOutputParser(pydantic_object=InterviewQuestionSet)

    def _extract_message_text(message) -> str:
        content = getattr(message, "content", message)
        if isinstance(content, list):
            return "".join(
                item.get("text", "") if isinstance(item, dict) else str(item)
                for item in content
            )
        return str(content)

    def _normalize_json_text(text: str) -> str:
        cleaned = text.strip()
        cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned, flags=re.IGNORECASE)
        cleaned = re.sub(r"\s*```$", "", cleaned)

        start = cleaned.find("{")
        end = cleaned.rfind("}")
        if start != -1 and end != -1 and end >= start:
            cleaned = cleaned[start : end + 1]

        return cleaned.strip()

    def _parse_or_repair(raw_message) -> InterviewQuestionSet:
        raw_text = _extract_message_text(raw_message)
        cleaned_text = _normalize_json_text(raw_text)

        try:
            return parser.parse(cleaned_text)
        except Exception:
            repaired_message = (INTERVIEW_QUESTION_REPAIR_PROMPT | llm).invoke(
                {
                    "raw_text": raw_text,
                    "format_instructions": parser.get_format_instructions(),
                }
            )
            repaired_text = _normalize_json_text(_extract_message_text(repaired_message))
            return parser.parse(repaired_text)

    def _prepare_payload(payload: dict) -> dict:
        score_result = payload["score_result"]
        jd_result = payload["jd_result"]
        required_skill_gaps = [
            item.skill_name for item in score_result.required_skill_matches if not item.matched
        ]
        preferred_skill_gaps = [
            item.skill_name for item in score_result.preferred_skill_matches if not item.matched
        ]
        return {
            "job_title": jd_result.job_title,
            "total_score": score_result.total_score,
            "required_skill_gaps": "、".join(required_skill_gaps) if required_skill_gaps else "无明显缺口",
            "preferred_skill_gaps": "、".join(preferred_skill_gaps) if preferred_skill_gaps else "无明显缺口",
            "overall_comment": score_result.overall_comment,
            "format_instructions": parser.get_format_instructions(),
        }

    validation_step = RunnableLambda(_prepare_payload)
    return validation_step | INTERVIEW_QUESTION_PROMPT | llm | RunnableLambda(_parse_or_repair)


def run_parallel_parse(jd_text: str, resume_text: str, llm) -> ParsedDocuments:
    """总编排入口：先并行解析 JD 和简历，后续评分链会继续消费该结果。"""

    parallel_chain = build_parallel_parse_chain(llm)
    result = parallel_chain.invoke({"jd_text": jd_text, "resume_text": resume_text})
    return ParsedDocuments(
        jd_result=result["jd_result"],
        resume_result=result["resume_result"],
    )


def run_full_analysis(jd_text: str, resume_text: str, llm) -> AnalysisArtifacts:
    """完整分析入口：解析 JD、解析简历、规则评分并生成面试题。"""

    parsed_documents = run_parallel_parse(jd_text=jd_text, resume_text=resume_text, llm=llm)
    score_result = calculate_match_score(
        jd_result=parsed_documents.jd_result,
        resume_result=parsed_documents.resume_result,
        raw_resume_text=resume_text,
    )
    interview_question_chain = build_interview_question_chain(llm)
    interview_questions = interview_question_chain.invoke(
        {
            "jd_result": parsed_documents.jd_result,
            "score_result": score_result,
        }
    )

    return AnalysisArtifacts(
        result=AnalysisResult(
            jd_result=parsed_documents.jd_result,
            resume_result=parsed_documents.resume_result,
            score_result=score_result,
            interview_questions=interview_questions,
        )
    )
