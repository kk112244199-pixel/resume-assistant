from models import JDParseResult, ResumeParseResult, SkillItem, SkillLevel
from scoring import calculate_match_score


def test_calculate_match_score_for_high_match_case() -> None:
    jd_result = JDParseResult(
        job_title="Python 后端工程师",
        required_skills=["Python", "FastAPI", "MySQL"],
        preferred_skills=["Docker", "Redis"],
        years_experience_required="2 年以上",
        education_required="本科及以上",
    )
    resume_result = ResumeParseResult(
        candidate_name="张三",
        target_position="Python 后端工程师",
        skills=[
            SkillItem(name="Python", level=SkillLevel.PROFICIENT),
            SkillItem(name="FastAPI", level=SkillLevel.PROFICIENT),
            SkillItem(name="MySQL", level=SkillLevel.FAMILIAR),
            SkillItem(name="Docker", level=SkillLevel.FAMILIAR),
        ],
        years_experience="2.5 年",
    )

    result = calculate_match_score(jd_result, resume_result)

    assert result.total_score > 80
    assert result.years_match.matched is True
    assert any(item.skill_name == "Redis" and item.matched is False for item in result.preferred_skill_matches)


def test_calculate_match_score_for_mid_match_case() -> None:
    jd_result = JDParseResult(
        job_title="AI 产品经理",
        required_skills=["需求分析", "原型设计", "模型理解"],
        preferred_skills=["SQL", "A/B 测试"],
        years_experience_required="1 年以上",
    )
    resume_result = ResumeParseResult(
        candidate_name="李四",
        target_position="AI 产品助理",
        skills=[
            SkillItem(name="需求分析", level=SkillLevel.FAMILIAR),
            SkillItem(name="原型设计", level=SkillLevel.FAMILIAR),
            SkillItem(name="SQL", level=SkillLevel.BASIC),
        ],
        years_experience="1.5 年",
    )

    result = calculate_match_score(jd_result, resume_result)

    assert 60 <= result.total_score <= 80
    assert "关键短板" in result.overall_comment


def test_calculate_match_score_for_low_match_case() -> None:
    jd_result = JDParseResult(
        job_title="数据分析师",
        required_skills=["Python", "SQL", "统计学"],
        preferred_skills=["Tableau", "机器学习"],
        years_experience_required="3 年以上",
    )
    resume_result = ResumeParseResult(
        candidate_name="王五",
        target_position="运营专员",
        skills=[SkillItem(name="Excel", level=SkillLevel.FAMILIAR)],
        years_experience="0.5 年",
    )

    result = calculate_match_score(jd_result, resume_result)

    assert result.total_score < 60
    assert result.years_match.matched is False
    assert "基础能力" in result.overall_comment


def test_calculate_match_score_handles_missing_year_requirement() -> None:
    jd_result = JDParseResult(
        job_title="前端工程师",
        required_skills=["JavaScript"],
        preferred_skills=[],
        years_experience_required="未明确说明",
    )
    resume_result = ResumeParseResult(
        candidate_name="赵六",
        target_position="前端工程师",
        skills=[SkillItem(name="JavaScript", level=SkillLevel.PROFICIENT)],
        years_experience="未明确说明",
    )

    result = calculate_match_score(jd_result, resume_result)

    assert result.years_match.matched is True
    assert result.total_score >= 80


def test_calculate_match_score_uses_full_resume_text_evidence() -> None:
    jd_result = JDParseResult(
        job_title="AI 应用开发工程师",
        required_skills=["知识库应用", "基础接口联调", "工作流搭建"],
        preferred_skills=[],
        years_experience_required="1 年以上",
    )
    resume_result = ResumeParseResult(
        candidate_name="张三",
        target_position="AI 应用开发工程师",
        skills=[SkillItem(name="LangChain", level=SkillLevel.FAMILIAR)],
        experience_summary="负责企业 AI 项目建设。",
        years_experience="2 年",
    )
    raw_resume_text = """
    参与企业 AI 项目建设，完成 RAG 知识库搭建、OpenAI API 接口联调，
    并基于 LangGraph 完成 Agent 工作流开发与配置。
    """

    result = calculate_match_score(jd_result, resume_result, raw_resume_text=raw_resume_text)

    assert all(item.matched for item in result.required_skill_matches)
    assert result.total_score >= 80
    assert "简历全文证据中体现" in result.required_skill_matches[0].evidence


def test_calculate_match_score_uses_token_rules_for_flexible_phrases() -> None:
    jd_result = JDParseResult(
        job_title="AI 应用开发工程师",
        required_skills=["Prompt设计", "智能体", "接口联调"],
        preferred_skills=["企业数字化经验", "AI项目落地经验", "业务系统集成经验"],
        years_experience_required="1 年以上",
    )
    resume_result = ResumeParseResult(
        candidate_name="张三",
        target_position="AI 应用开发工程师",
        skills=[SkillItem(name="Prompt工程", level=SkillLevel.FAMILIAR)],
        experience_summary="参与企业数字化项目，推动 AI 能力上线。",
        years_experience="2 年",
    )
    raw_resume_text = """
    完成 Prompt 编写与优化，开发 Agent 工作流。
    负责前后端接口调用与联调，接入企业 OA、CRM、ERP 系统。
    参与企业数字化项目建设，并推动多个 AI 能力上线。
    """

    result = calculate_match_score(jd_result, resume_result, raw_resume_text=raw_resume_text)

    assert all(item.matched for item in result.required_skill_matches)
    assert all(item.matched for item in result.preferred_skill_matches)


def test_calculate_match_score_matches_basic_development_capability() -> None:
    jd_result = JDParseResult(
        job_title="AI 应用开发工程师",
        required_skills=["基础开发能力"],
        preferred_skills=[],
        years_experience_required="1 年以上",
    )
    resume_result = ResumeParseResult(
        candidate_name="张三",
        target_position="AI 应用开发工程师",
        skills=[
            SkillItem(name="Python", level=SkillLevel.FAMILIAR),
            SkillItem(name="FastAPI", level=SkillLevel.FAMILIAR),
        ],
        experience_summary="具备 Python 后端开发及接口开发能力。",
        years_experience="2 年",
    )
    raw_resume_text = """
    具备 Python 后端开发及接口开发能力。
    使用 FastAPI 开发 REST API，并完成多个业务功能开发与接口联调。
    """

    result = calculate_match_score(jd_result, resume_result, raw_resume_text=raw_resume_text)

    assert result.required_skill_matches[0].matched is True
