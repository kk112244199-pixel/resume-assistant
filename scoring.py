"""匹配度规则评分逻辑。"""

from __future__ import annotations

import re

from models import (
    JDParseResult,
    MatchScoreResult,
    ResumeParseResult,
    SkillMatchDetail,
    YearsExperienceMatch,
)


# 常见能力表达的归一化映射。
# 目标不是一次性覆盖所有场景，而是在最小改动下让“项目经历里明确写了，但 skills 列表里没单列”的能力也能被识别。
SKILL_ALIASES: dict[str, list[str]] = {
    "ai应用方案设计": ["ai方案设计", "应用方案设计", "方案设计", "ai应用开发", "ai项目建设", "业务落地"],
    "开发与落地": ["应用落地", "项目落地", "开发实施", "落地经验"],
    "ai应用方案设计、开发与落地": ["ai应用方案设计", "ai方案设计", "应用落地", "项目落地", "开发实施"],
    "大模型能力应用": ["大模型应用", "主流大模型", "gpt", "deepseek", "qwen", "claude"],
    "ai工具接入": ["工具接入", "模型接入", "openai api", "企业内部 api 调用"],
    "工作流搭建": ["工作流", "workflow", "langgraph", "agent 工作流", "工作流开发", "流程设计"],
    "功能开发": ["功能开发", "开发实施", "接口开发", "python", "fastapi", "简单功能开发"],
    "效果优化": ["效果优化", "优化输出效果", "prompt 优化", "应用效果优化", "持续优化"],
    "知识库应用": ["知识库", "rag", "faiss", "chroma", "milvus", "知识库搭建", "检索流程"],
    "自动化流程配置": ["自动化流程", "流程自动化", "n8n", "dify", "coze", "流程配置"],
    "基础接口联调": ["接口联调", "rest api", "openai api", "接口调用", "api 调用"],
    "协同产品、业务、研发团队推进ai需求验证和上线": ["需求分析", "沟通协作", "推动上线", "跨团队协作", "需求快速验证"],
    "跟踪ai应用效果并迭代优化": ["效果优化", "业务反馈", "持续优化", "迭代优化"],
    "基础开发能力（接口调用、数据处理、简单功能开发）": ["接口调用", "数据处理", "功能开发", "python", "fastapi"],
    "独立使用ai工具和自动化工具完成小型需求开发与应用落地": [
        "ai 工具接入",
        "自动化流程",
        "dify",
        "n8n",
        "coze",
        "业务落地",
    ],
    "逻辑思维、沟通协作能力和问题解决能力": ["逻辑思维", "沟通协作", "问题解决能力", "需求分析"],
    "企业数字化经验": ["企业数字化", "数字化项目", "企业 ai 项目", "业务系统集成"],
    "业务系统集成经验": ["业务系统集成", "oa", "crm", "erp", "系统对接"],
    "自动化流程经验": ["自动化流程", "流程自动化", "n8n", "coze", "dify"],
    "ai项目落地经验": ["ai 项目建设", "业务落地", "应用落地", "项目落地"],
}

SKILL_TOKEN_RULES: dict[str, dict[str, list[str]]] = {
    "prompt设计": {
        "all": ["prompt"],
        "any": ["设计", "编写", "模板", "优化"],
    },
    "智能体": {
        "any": ["智能体", "agent", "toolcalling"],
    },
    "智能体应用": {
        "any": ["智能体", "agent", "toolcalling"],
    },
    "接口联调": {
        "all": ["接口"],
        "any": ["联调", "调用", "api", "restapi"],
    },
    "基础接口联调": {
        "all": ["接口"],
        "any": ["联调", "调用", "api", "restapi"],
    },
    "基础开发能力": {
        "any": [
            "python",
            "fastapi",
            "java",
            "springboot",
            "接口开发",
            "功能开发",
            "开发实施",
        ],
        "min_any": 2,
    },
    "ai项目落地经验": {
        "any": ["ai项目建设", "项目落地", "应用落地", "业务落地", "推动ai能力上线"],
    },
    "ai应用落地经验": {
        "any": ["ai项目建设", "项目落地", "应用落地", "业务落地", "推动ai能力上线"],
    },
    "企业数字化经验": {
        "all": ["企业", "数字化"],
    },
    "业务系统集成经验": {
        "any": ["业务系统集成", "数据互通", "oa", "crm", "erp", "对接企业业务系统"],
    },
}


def _normalize_text(value: str) -> str:
    """统一文本匹配口径，避免大小写、空格和常见标点影响匹配。"""

    normalized = value.strip().lower()
    normalized = re.sub(r"[\s:：,，、;；()（）【】\[\]\-_/]+", "", normalized)
    return normalized


def _extract_year_number(value: str) -> float | None:
    """从年限描述中提取数字，支持简单中文和阿拉伯数字场景。"""

    match = re.search(r"(\d+(?:\.\d+)?)", value)
    if not match:
        return None
    return float(match.group(1))


def _build_resume_evidence_pool(resume_result: ResumeParseResult, raw_resume_text: str = "") -> str:
    """把整份简历中可用于判断匹配的内容汇总为统一证据池。"""

    parts = [
        raw_resume_text,
        resume_result.target_position,
        resume_result.experience_summary,
        resume_result.education_background,
        resume_result.years_experience,
    ]

    # 把技能名和熟练度一并纳入证据池，方便命中“技能+等级”的表达。
    parts.extend(f"{skill.name} {skill.level}" for skill in resume_result.skills)

    return _normalize_text(" ".join(part for part in parts if part))


def _get_candidate_aliases(skill_name: str) -> list[str]:
    """返回某个技能或能力短语的候选别名列表。"""

    aliases = [skill_name]
    normalized_name = _normalize_text(skill_name)

    for key, values in SKILL_ALIASES.items():
        normalized_key = _normalize_text(key)
        if normalized_name == normalized_key:
            aliases.extend(values)
        elif normalized_key and normalized_key in normalized_name:
            aliases.extend(values)

    return aliases


def _match_skill_by_token_rules(skill_name: str, evidence_pool: str) -> bool:
    """对常见但表述不稳定的能力做关键词组合匹配。"""

    normalized_skill_name = _normalize_text(skill_name)
    rule = SKILL_TOKEN_RULES.get(normalized_skill_name)
    if not rule:
        return False

    required_tokens = [_normalize_text(token) for token in rule.get("all", []) if token]
    optional_tokens = [_normalize_text(token) for token in rule.get("any", []) if token]
    min_any = rule.get("min_any")

    if required_tokens and not all(token in evidence_pool for token in required_tokens):
        return False

    if optional_tokens:
        if isinstance(min_any, int) and min_any > 1:
            hit_count = sum(1 for token in optional_tokens if token in evidence_pool)
            return hit_count >= min_any
        return any(token in evidence_pool for token in optional_tokens)

    return bool(required_tokens)


def _match_skill_from_resume(
    skill_name: str,
    resume_result: ResumeParseResult,
    raw_resume_text: str = "",
) -> tuple[bool, str]:
    """从技能列表或整份简历证据池中查找匹配证据。"""

    normalized_skill_name = _normalize_text(skill_name)
    resume_skill_names = {_normalize_text(skill.name): skill for skill in resume_result.skills}
    resume_skill = resume_skill_names.get(normalized_skill_name)
    if resume_skill:
        return True, f"简历技能列表中包含该技能，熟练度为 {resume_skill.level}"

    evidence_pool = _build_resume_evidence_pool(resume_result, raw_resume_text)
    for alias in _get_candidate_aliases(skill_name):
        normalized_alias = _normalize_text(alias)
        if normalized_alias and normalized_alias in evidence_pool:
            return True, f"简历全文证据中体现该能力，命中表达：{alias}"

    if _match_skill_by_token_rules(skill_name, evidence_pool):
        return True, "简历全文证据中体现该能力，命中关键词组合规则"

    return False, "简历技能列表或项目经历中未明确体现该技能"


def build_required_skill_matches(
    jd_result: JDParseResult,
    resume_result: ResumeParseResult,
    raw_resume_text: str = "",
) -> list[SkillMatchDetail]:
    """构建必须技能匹配明细。"""

    details: list[SkillMatchDetail] = []

    for skill_name in jd_result.required_skills:
        matched, evidence = _match_skill_from_resume(
            skill_name=skill_name,
            resume_result=resume_result,
            raw_resume_text=raw_resume_text,
        )
        details.append(
            SkillMatchDetail(
                skill_name=skill_name,
                matched=matched,
                evidence=evidence,
            )
        )

    return details


def build_preferred_skill_matches(
    jd_result: JDParseResult,
    resume_result: ResumeParseResult,
    raw_resume_text: str = "",
) -> list[SkillMatchDetail]:
    """构建优先技能匹配明细。"""

    details: list[SkillMatchDetail] = []

    for skill_name in jd_result.preferred_skills:
        matched, evidence = _match_skill_from_resume(
            skill_name=skill_name,
            resume_result=resume_result,
            raw_resume_text=raw_resume_text,
        )
        if matched and evidence.startswith("简历全文证据"):
            evidence = evidence.replace("简历全文证据中体现该能力", "简历全文证据中体现该加分项")
        elif matched:
            evidence = evidence.replace("该技能", "该加分技能")
        else:
            evidence = "简历中未明确体现该加分技能"

        details.append(
            SkillMatchDetail(
                skill_name=skill_name,
                matched=matched,
                evidence=evidence,
            )
        )

    return details


def build_years_match(jd_result: JDParseResult, resume_result: ResumeParseResult) -> YearsExperienceMatch:
    """构建工作年限匹配情况。"""

    requirement = jd_result.years_experience_required
    candidate_years = resume_result.years_experience
    requirement_value = _extract_year_number(requirement)
    candidate_value = _extract_year_number(candidate_years)

    if requirement == "未明确说明":
        return YearsExperienceMatch(
            matched=True,
            requirement=requirement,
            candidate_years=candidate_years,
            comment="JD 未明确要求工作年限，因此该项按满足处理。",
        )

    if requirement_value is None or candidate_value is None:
        return YearsExperienceMatch(
            matched=False,
            requirement=requirement,
            candidate_years=candidate_years,
            comment="工作年限信息不足，暂时无法稳定判断是否满足要求。",
        )

    matched = candidate_value >= requirement_value
    comment = (
        f"候选人工作年限约为 {candidate_value:g} 年，满足 JD 要求。"
        if matched
        else f"候选人工作年限约为 {candidate_value:g} 年，低于 JD 要求。"
    )
    return YearsExperienceMatch(
        matched=matched,
        requirement=requirement,
        candidate_years=candidate_years,
        comment=comment,
    )


def _score_required_skills(details: list[SkillMatchDetail]) -> int:
    if not details:
        return 40
    matched_count = sum(1 for item in details if item.matched)
    return round((matched_count / len(details)) * 40)


def _score_preferred_skills(details: list[SkillMatchDetail]) -> int:
    if not details:
        return 20
    matched_count = sum(1 for item in details if item.matched)
    return round((matched_count / len(details)) * 20)


def _score_years_match(years_match: YearsExperienceMatch) -> int:
    return 20 if years_match.matched else 0


def _score_resume_direction(jd_result: JDParseResult, resume_result: ResumeParseResult) -> int:
    """判断求职意向与 JD 岗位方向是否大致一致。"""

    job_title = _normalize_text(jd_result.job_title)
    target_position = _normalize_text(resume_result.target_position)

    if target_position == "未明确说明":
        return 10
    return 20 if job_title in target_position or target_position in job_title else 8


def generate_rule_based_comment(
    total_score: int,
    required_skill_matches: list[SkillMatchDetail],
    preferred_skill_matches: list[SkillMatchDetail],
    years_match: YearsExperienceMatch,
) -> str:
    """先给出规则版总体评价，后续可以再交给 LLM 做更自然的润色。"""

    missing_required = [item.skill_name for item in required_skill_matches if not item.matched]
    matched_preferred = [item.skill_name for item in preferred_skill_matches if item.matched]

    if total_score > 80:
        comment = "整体匹配度较高，核心要求基本满足，适合进入深入面试准备。"
    elif total_score >= 60:
        comment = "整体匹配度中等，具备一定基础，但仍有关键短板需要补足。"
    else:
        comment = "整体匹配度较低，建议先补齐基础能力后再进行针对性投递。"

    if missing_required:
        comment += f" 当前主要缺口集中在必须技能：{', '.join(missing_required)}。"
    elif matched_preferred:
        comment += f" 同时具备部分加分项：{', '.join(matched_preferred)}。"

    if not years_match.matched:
        comment += " 工作年限也是当前需要重点说明或补足的维度。"

    return comment


def calculate_match_score(
    jd_result: JDParseResult,
    resume_result: ResumeParseResult,
    raw_resume_text: str = "",
) -> MatchScoreResult:
    """根据规则计算总分并生成结构化评分结果。"""

    required_skill_matches = build_required_skill_matches(jd_result, resume_result, raw_resume_text)
    preferred_skill_matches = build_preferred_skill_matches(jd_result, resume_result, raw_resume_text)
    years_match = build_years_match(jd_result, resume_result)

    total_score = (
        _score_required_skills(required_skill_matches)
        + _score_preferred_skills(preferred_skill_matches)
        + _score_years_match(years_match)
        + _score_resume_direction(jd_result, resume_result)
    )

    overall_comment = generate_rule_based_comment(
        total_score=total_score,
        required_skill_matches=required_skill_matches,
        preferred_skill_matches=preferred_skill_matches,
        years_match=years_match,
    )

    return MatchScoreResult(
        total_score=total_score,
        required_skill_matches=required_skill_matches,
        preferred_skill_matches=preferred_skill_matches,
        years_match=years_match,
        overall_comment=overall_comment,
    )
