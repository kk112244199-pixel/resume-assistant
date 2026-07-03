"""项目核心数据模型定义。"""

from __future__ import annotations

from enum import Enum

from pydantic import BaseModel, ConfigDict, Field, field_validator


class SkillLevel(str, Enum):
    PROFICIENT = "熟练"
    FAMILIAR = "熟悉"
    BASIC = "了解"
    UNKNOWN = "未明确说明"


class QuestionType(str, Enum):
    ADVANCED = "拓展"
    SUPPLEMENTARY = "补充"
    FUNDAMENTAL = "基础"


class BaseStructuredModel(BaseModel):
    """统一模型配置，保证后续结构化输出更稳定。"""

    model_config = ConfigDict(str_strip_whitespace=True, use_enum_values=True)


class SkillItem(BaseStructuredModel):
    name: str = Field(..., description="技能名称")
    level: SkillLevel = Field(default=SkillLevel.UNKNOWN, description="技能熟练度")

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str) -> str:
        if not value:
            raise ValueError("技能名称不能为空")
        return value


class JDParseResult(BaseStructuredModel):
    job_title: str = Field(..., description="岗位名称")
    company_name: str = Field(default="未明确说明", description="公司名称")
    required_skills: list[str] = Field(default_factory=list, description="必须技能列表")
    preferred_skills: list[str] = Field(default_factory=list, description="优先技能列表")
    years_experience_required: str = Field(default="未明确说明", description="工作年限要求")
    education_required: str = Field(default="未明确说明", description="学历要求")

    @field_validator("job_title")
    @classmethod
    def validate_job_title(cls, value: str) -> str:
        if not value:
            raise ValueError("岗位名称不能为空")
        return value


class ResumeParseResult(BaseStructuredModel):
    candidate_name: str = Field(default="未明确说明", description="候选人姓名")
    target_position: str = Field(default="未明确说明", description="求职意向")
    skills: list[SkillItem] = Field(default_factory=list, description="技能列表")
    experience_summary: str = Field(default="未明确说明", description="工作或项目经历摘要")
    education_background: str = Field(default="未明确说明", description="教育背景")
    years_experience: str = Field(default="未明确说明", description="工作年限")


class SkillMatchDetail(BaseStructuredModel):
    skill_name: str = Field(..., description="技能名称")
    matched: bool = Field(..., description="是否匹配")
    evidence: str = Field(default="未明确说明", description="匹配或缺失依据")

    @field_validator("skill_name")
    @classmethod
    def validate_skill_name(cls, value: str) -> str:
        if not value:
            raise ValueError("技能匹配项名称不能为空")
        return value


class YearsExperienceMatch(BaseStructuredModel):
    matched: bool = Field(..., description="工作年限是否匹配")
    requirement: str = Field(default="未明确说明", description="JD 年限要求")
    candidate_years: str = Field(default="未明确说明", description="简历工作年限")
    comment: str = Field(default="未明确说明", description="匹配说明")


class MatchScoreResult(BaseStructuredModel):
    # 分数由规则层控制在 0-100，模型只消费该结果做解释，避免黑盒打分。
    total_score: int = Field(..., ge=0, le=100, description="总分")
    required_skill_matches: list[SkillMatchDetail] = Field(
        default_factory=list,
        description="必须技能匹配明细",
    )
    preferred_skill_matches: list[SkillMatchDetail] = Field(
        default_factory=list,
        description="优先技能匹配明细",
    )
    years_match: YearsExperienceMatch = Field(..., description="工作年限匹配情况")
    overall_comment: str = Field(..., description="总体评价")


class InterviewQuestion(BaseStructuredModel):
    question: str = Field(..., description="问题内容")
    question_type: QuestionType = Field(..., description="问题类型")
    focus: str = Field(..., description="考察点")
    answer_points: list[str] = Field(default_factory=list, description="参考答案要点")

    @field_validator("question", "focus")
    @classmethod
    def validate_required_text(cls, value: str) -> str:
        if not value:
            raise ValueError("题目关键文本不能为空")
        return value


class InterviewQuestionSet(BaseStructuredModel):
    questions: list[InterviewQuestion] = Field(default_factory=list, description="面试题列表")


class AnalysisResult(BaseStructuredModel):
    jd_result: JDParseResult
    resume_result: ResumeParseResult
    score_result: MatchScoreResult
    interview_questions: InterviewQuestionSet

