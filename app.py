"""Streamlit 页面入口。"""

from __future__ import annotations

import streamlit as st
import streamlit.components.v1 as components

from chains import create_llm, run_full_analysis
from config import AppConfig, ConfigError
from file_parsers import FileParseError, parse_uploaded_file


PAGE_TITLE = "求职自评与面试准备助手"


def _inject_chinese_ui_overrides() -> None:
    """用前端脚本替换 Streamlit 内置英文文案。"""

    components.html(
        """
        <script>
        const replacements = new Map([
          ["Drag and drop file here", "将文件拖拽到此处"],
          ["Browse files", "浏览文件"],
          ["Limit 200MB per file", "单个文件大小限制 200MB"],
          ["Deploy", "部署"],
          ["Rerun", "重新运行"],
          ["Settings", "设置"],
          ["Print", "打印"],
          ["Record a screencast", "录制屏幕演示"],
          ["About", "关于"],
          ["Developer options", "开发者选项"],
          ["Clear cache", "清除缓存"],
        ]);

        function replaceTextContent(root) {
          const walker = document.createTreeWalker(root || document.body, NodeFilter.SHOW_TEXT);
          const textNodes = [];
          while (walker.nextNode()) {
            textNodes.push(walker.currentNode);
          }

          for (const node of textNodes) {
            const original = node.textContent.trim();
            if (!original) continue;

            if (replacements.has(original)) {
              node.textContent = node.textContent.replace(original, replacements.get(original));
              continue;
            }

            if (original.includes("Limit 200MB per file")) {
              node.textContent = node.textContent
                .replace("Limit 200MB per file", "单个文件大小限制 200MB")
                .replace(" • ", "，支持格式：");
            }
          }
        }

        function applyReplacements() {
          replaceTextContent(window.parent.document.body);
        }

        const observer = new MutationObserver(() => applyReplacements());
        observer.observe(window.parent.document.body, { childList: true, subtree: true, characterData: true });
        applyReplacements();
        </script>
        """,
        height=0,
        width=0,
    )


def _resolve_input_text(
    *,
    manual_text: str,
    uploaded_file,
    input_label: str,
) -> str:
    """统一处理文本输入与文件上传输入。

    若用户上传了文件，则优先使用文件内容；否则回退到手动输入文本。
    """

    if uploaded_file is not None:
        try:
            return parse_uploaded_file(uploaded_file.name, uploaded_file.getvalue())
        except FileParseError as exc:
            raise FileParseError(f"{input_label}文件解析失败：{exc}") from exc

    return manual_text.strip()


def _render_score_card(score_result) -> None:
    """渲染左侧评分卡片区域。"""

    st.subheader("匹配度评分")
    st.metric("总分", f"{score_result.total_score}/100")
    st.progress(score_result.total_score / 100)
    st.caption(score_result.overall_comment)

    st.markdown("#### 必须技能匹配")
    if score_result.required_skill_matches:
        for item in score_result.required_skill_matches:
            status = "已满足" if item.matched else "缺失"
            st.write(f"- {item.skill_name}：{status}。{item.evidence}")
    else:
        st.write("- JD 未明确列出必须技能。")

    st.markdown("#### 优先技能匹配")
    if score_result.preferred_skill_matches:
        for item in score_result.preferred_skill_matches:
            status = "已覆盖" if item.matched else "未覆盖"
            st.write(f"- {item.skill_name}：{status}。{item.evidence}")
    else:
        st.write("- JD 未明确列出优先技能。")

    st.markdown("#### 工作年限匹配")
    years_match = score_result.years_match
    st.write(
        f"- 要求：{years_match.requirement}"
        f"\n- 候选人：{years_match.candidate_years}"
        f"\n- 结果：{'满足' if years_match.matched else '暂不满足'}"
        f"\n- 说明：{years_match.comment}"
    )


def _render_question_list(question_set) -> None:
    """渲染右侧面试题折叠列表。"""

    st.subheader("针对性面试题")
    questions = question_set.questions
    if not questions:
        st.info("当前没有生成面试题，请检查输入内容后重试。")
        return

    for index, question in enumerate(questions, start=1):
        with st.expander(f"{index}. [{question.question_type}] {question.question}", expanded=False):
            st.write(f"考察点：{question.focus}")
            st.markdown("参考答案要点：")
            for point in question.answer_points:
                st.write(f"- {point}")


def _render_structured_summary(analysis_result) -> None:
    """展示结构化解析摘要，帮助用户理解模型抽取结果。"""

    with st.expander("查看结构化解析结果", expanded=False):
        jd_result = analysis_result.jd_result
        resume_result = analysis_result.resume_result

        jd_col, resume_col = st.columns(2)
        with jd_col:
            st.markdown("#### JD 解析")
            st.write(f"- 岗位名称：{jd_result.job_title}")
            st.write(f"- 公司名称：{jd_result.company_name}")
            st.write(f"- 必须技能：{', '.join(jd_result.required_skills) or '未明确说明'}")
            st.write(f"- 优先技能：{', '.join(jd_result.preferred_skills) or '未明确说明'}")
            st.write(f"- 工作年限：{jd_result.years_experience_required}")
            st.write(f"- 学历要求：{jd_result.education_required}")

        with resume_col:
            st.markdown("#### 简历解析")
            st.write(f"- 姓名：{resume_result.candidate_name}")
            st.write(f"- 求职意向：{resume_result.target_position}")
            st.write(
                "- 技能列表："
                + (
                    "、".join(f"{skill.name}（{skill.level}）" for skill in resume_result.skills)
                    if resume_result.skills
                    else "未明确说明"
                )
            )
            st.write(f"- 经历摘要：{resume_result.experience_summary}")
            st.write(f"- 教育背景：{resume_result.education_background}")
            st.write(f"- 工作年限：{resume_result.years_experience}")


def main() -> None:
    """页面主入口。"""

    st.set_page_config(page_title=PAGE_TITLE, page_icon="💼", layout="wide")
    _inject_chinese_ui_overrides()
    st.title(PAGE_TITLE)
    st.caption("输入目标岗位 JD 和个人简历，获取匹配度分析与针对性面试题。")

    try:
        config = AppConfig.from_env()
    except ConfigError as exc:
        st.error(f"配置加载失败：{exc}")
        st.info("请先根据 .env.example 配置环境变量后再启动应用。")
        return

    st.markdown("### 输入区")
    left_input_col, right_input_col = st.columns(2)

    with left_input_col:
        st.caption("支持直接粘贴文本，或上传 Markdown / Word(.docx) 文件。上传文件时会优先使用文件内容。")
        jd_upload = st.file_uploader(
            "上传目标岗位 JD 文件",
            type=["md", "markdown", "docx"],
            accept_multiple_files=False,
            key="jd_file",
        )
        jd_text = st.text_area(
            "目标岗位 JD",
            height=320,
            placeholder="请粘贴岗位描述，例如岗位职责、任职要求、加分项等内容。",
        )

    with right_input_col:
        st.caption("支持直接粘贴文本，或上传简历 PDF / Word(.docx) 文件。上传文件时会优先使用文件内容。")
        resume_upload = st.file_uploader(
            "上传个人简历文件",
            type=["pdf", "docx"],
            accept_multiple_files=False,
            key="resume_file",
        )
        resume_text = st.text_area(
            "个人简历",
            height=320,
            placeholder="请粘贴个人简历，例如技能、项目经历、教育背景、工作年限等内容。",
        )

    start_analysis = st.button("开始分析", type="primary", use_container_width=True)

    if not start_analysis:
        return

    try:
        resolved_jd_text = _resolve_input_text(
            manual_text=jd_text,
            uploaded_file=jd_upload,
            input_label="JD",
        )
        resolved_resume_text = _resolve_input_text(
            manual_text=resume_text,
            uploaded_file=resume_upload,
            input_label="简历",
        )
    except FileParseError as exc:
        st.error(str(exc))
        return

    if not resolved_jd_text or not resolved_resume_text:
        st.warning("请同时填写或上传 JD 和简历内容后再开始分析。")
        return

    llm = create_llm(config)

    with st.spinner("正在解析 JD、分析简历并生成面试题，请稍候..."):
        try:
            analysis_artifacts = run_full_analysis(
                jd_text=resolved_jd_text,
                resume_text=resolved_resume_text,
                llm=llm,
            )
        except Exception as exc:  # noqa: BLE001
            st.error(f"分析失败：{exc}")
            st.info("建议检查文本内容是否完整，或确认模型配置是否可用。")
            return

    analysis_result = analysis_artifacts.result

    st.success("分析完成")
    st.markdown("### 输出区")
    score_col, question_col = st.columns([1, 1])

    with score_col:
        _render_score_card(analysis_result.score_result)

    with question_col:
        _render_question_list(analysis_result.interview_questions)

    _render_structured_summary(analysis_result)


if __name__ == "__main__":
    main()
