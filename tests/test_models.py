from models import (
    InterviewQuestion,
    InterviewQuestionSet,
    JDParseResult,
    MatchScoreResult,
    QuestionType,
    ResumeParseResult,
    SkillItem,
    SkillLevel,
    SkillMatchDetail,
    YearsExperienceMatch,
)


def test_jd_parse_result_has_stable_defaults() -> None:
    result = JDParseResult(job_title="Python 后端工程师")

    assert result.company_name == "未明确说明"
    assert result.required_skills == []
    assert result.preferred_skills == []
    assert result.years_experience_required == "未明确说明"
    assert result.education_required == "未明确说明"


def test_resume_parse_result_supports_skill_levels() -> None:
    result = ResumeParseResult(
        candidate_name="张三",
        skills=[
            SkillItem(name="Python", level=SkillLevel.PROFICIENT),
            SkillItem(name="Docker", level=SkillLevel.FAMILIAR),
        ],
    )

    assert result.skills[0].level == "熟练"
    assert result.skills[1].level == "熟悉"


def test_match_score_result_accepts_expected_structure() -> None:
    score = MatchScoreResult(
        total_score=82,
        required_skill_matches=[
            SkillMatchDetail(skill_name="Python", matched=True, evidence="项目经历中多次使用")
        ],
        preferred_skill_matches=[
            SkillMatchDetail(skill_name="Docker", matched=False, evidence="简历未体现")
        ],
        years_match=YearsExperienceMatch(
            matched=True,
            requirement="2 年以上",
            candidate_years="2.5 年",
            comment="满足基础年限要求",
        ),
        overall_comment="整体匹配度较高，适合进入深入面试准备阶段。",
    )

    assert score.total_score == 82
    assert score.required_skill_matches[0].matched is True
    assert score.preferred_skill_matches[0].matched is False
    assert score.years_match.matched is True


def test_interview_question_set_supports_question_type_enum() -> None:
    questions = InterviewQuestionSet(
        questions=[
            InterviewQuestion(
                question="请说明你如何设计一个高并发缓存系统。",
                question_type=QuestionType.ADVANCED,
                focus="系统设计能力",
                answer_points=["缓存分层", "一致性策略", "降级兜底"],
            )
        ]
    )

    assert questions.questions[0].question_type == "拓展"
