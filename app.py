"""
Resume Parser NLP — Streamlit Analytics Dashboard (Phase 7.5).
"""

import json

import pandas as pd
import streamlit as st

from analytics.dashboard_helpers import (
    build_job_match_chart,
    build_section_coverage_chart,
    build_skill_category_chart,
    build_skill_evidence_chart,
    build_suggestion_priority_chart,
    run_jd_analytics,
    run_resume_analytics,
)
from analytics.job_matcher import JobMatchError
from analytics.resume_scorer import get_resume_score_feedback
from modules.document_reader import DocumentReadError, extract_text
from modules.resume_parser import ResumeParsingError, parse_resume


# ==================================================
# PAGE CONFIGURATION
# ==================================================

st.set_page_config(
    page_title="Resume Parser NLP",
    page_icon="📄",
    layout="wide",
    initial_sidebar_state="expanded",
)


# ==================================================
# CACHED ANALYTICS WRAPPERS
# ==================================================

@st.cache_data(show_spinner=False, max_entries=16)
def cached_extract_text(file_name: str, file_bytes: bytes) -> str:
    """Extract document text once per uploaded file."""
    return extract_text(file_name, file_bytes)


@st.cache_data(show_spinner=False, max_entries=16)
def cached_resume_analytics(resume_text: str) -> dict:
    """Run parsing, validation, skill analysis, and general suggestions once per resume."""
    return run_resume_analytics(resume_text)


@st.cache_data(show_spinner=False, max_entries=16)
def cached_jd_analytics(resume_text: str, job_description: str) -> dict:
    """Run JD matching and JD-aware suggestions without re-parsing the resume."""
    base = cached_resume_analytics(resume_text)
    return run_jd_analytics(base["parsed"], job_description)


def analyze_resume(resume_text: str) -> dict:
    """Run the hybrid NLP resume parsing pipeline (preserved for compatibility)."""
    return parse_resume(resume_text)


def display_extracted_data(data):
    """Display extracted information in a readable fallback format."""
    if isinstance(data, dict):
        for key, value in data.items():
            label = key.replace("_", " ").title()
            st.markdown(f"**{label}**")
            if isinstance(value, (dict, list, tuple)):
                if value:
                    st.json(value)
                else:
                    st.caption("No information detected.")
            elif value is None or value == "":
                st.caption("Not detected.")
            else:
                st.write(value)
    elif isinstance(data, (list, tuple)):
        if data:
            for item in data:
                st.markdown(f"- {item}")
        else:
            st.caption("No information detected.")
    else:
        st.write(data)


# ==================================================
# HEADER & SIDEBAR
# ==================================================

st.title("📄 Resume Parser NLP")
st.caption(
    "Offline hybrid NLP resume extraction, validation, skill evidence mapping, "
    "job matching, and actionable improvement suggestions."
)

with st.sidebar:
    st.title("Resume Parser NLP")
    st.divider()
    st.markdown("**Pipeline**")
    st.info("Hybrid NLP (spaCy + NLTK + Rules) — 100% Local & Offline")
    st.divider()
    st.caption("Built with Python, Streamlit, spaCy, NLTK, scikit-learn & Plotly")


# ==================================================
# RESUME UPLOAD
# ==================================================

st.header("Upload Your Resume")
uploaded_file = st.file_uploader(
    "Choose a PDF or DOCX resume (max 10 MB)",
    type=["pdf", "docx"],
    help="Maximum file size: 10 MB.",
)

if uploaded_file is not None:
    file_name = uploaded_file.name
    file_bytes = uploaded_file.getvalue()

    try:
        with st.spinner("Extracting resume text..."):
            resume_text = cached_extract_text(file_name, file_bytes)

        st.session_state["resume_text"] = resume_text
        st.session_state["resume_file_name"] = file_name

        with st.spinner("Running hybrid NLP analysis..."):
            bundle = cached_resume_analytics(resume_text)

        analysis = bundle["parsed"]
        validation = bundle["validation"]
        skill_analysis = bundle["skill_analysis"]
        base_suggestions = bundle["suggestions"]

        # Optional Job Description input persisted in session state
        jd_text = st.session_state.get("jd_input", "")
        jd_bundle = None
        jd_error = None
        if isinstance(jd_text, str) and jd_text.strip():
            try:
                jd_bundle = cached_jd_analytics(resume_text, jd_text)
            except JobMatchError as err:
                jd_error = str(err)

        active_suggestions = (
            jd_bundle["suggestions"]
            if jd_bundle and jd_bundle.get("suggestions")
            else base_suggestions
        )

        # ==========================================
        # DASHBOARD TABS
        # ==========================================

        tab_overview, tab_skills, tab_jd, tab_suggestions, tab_nlp = st.tabs([
            "Overview & Extracted Data",
            "Skill Analysis",
            "Job Description Match",
            "Improvement Suggestions",
            "Contextual NLP & Export",
        ])

        # ------------------------------------------
        # TAB 1: OVERVIEW & EXTRACTED DATA
        # ------------------------------------------
        with tab_overview:
            score_result = analysis["score"]
            overall_score = score_result["overall_score"]
            val_status = validation.get("validation_status", "unknown").upper()
            exp_count = len(analysis.get("experience", [])) + len(analysis.get("internships", []))
            proj_count = len(analysis.get("projects", {}).get("entries", []))
            cert_count = len(analysis.get("certifications", {}).get("entries", []))
            ach_count = len(analysis.get("achievements", {}).get("achievement_titles", []))

            k1, k2, k3, k4, k5, k6 = st.columns(6)
            k1.metric("Completeness", f"{overall_score}/100")
            k2.metric("Validation", val_status)
            k3.metric("Unique Skills", skill_analysis.get("total_unique_skills", 0))
            k4.metric("Experience", exp_count)
            k5.metric("Projects", proj_count)
            k6.metric("Certs / Awards", cert_count + ach_count)

            st.progress(overall_score / 100)
            st.caption(
                f"{get_resume_score_feedback(overall_score)} | "
                f"File: {file_name} ({len(file_bytes) / 1024:.1f} KB, "
                f"{len(resume_text.split())} words)"
            )

            # Extraction Validation Summary
            issues = validation.get("issues", [])
            warnings_only = [i for i in issues if i.get("severity") in {"warning", "error"}]
            with st.expander(
                f"Extraction Validation ({len(warnings_only)} warning(s))",
                expanded=bool(warnings_only),
            ):
                st.write(validation.get("summary", ""))
                if issues:
                    for issue in issues:
                        sev = issue.get("severity", "info").upper()
                        sec = issue.get("section", "general").replace("_", " ").title()
                        msg = issue.get("message", "")
                        exp = issue.get("explanation", "")
                        if sev in {"WARNING", "ERROR"}:
                            st.warning(f"**[{sec}]** {msg} — {exp}")
                        else:
                            st.info(f"**[{sec}]** {msg} — {exp}")
                else:
                    st.success("All extracted sections passed validation checks.")

            # Section Coverage Chart
            cov_fig = build_section_coverage_chart(score_result)
            if cov_fig is not None:
                st.plotly_chart(cov_fig, width="stretch", alt="Resume completeness by category")
            else:
                st.info("No category score data available to chart.")

            st.divider()
            st.subheader("Extracted Resume Sections")

            with st.expander("👤 Personal Information", expanded=True):
                display_extracted_data(analysis["personal_information"])

            edu = analysis["education"]
            edu_entries = edu.get("entries", [])
            with st.expander("🎓 Education", expanded=bool(edu_entries or edu.get("degrees"))):
                if edu_entries:
                    for entry in edu_entries:
                        degree = entry.get("degree") or "Degree not specified"
                        field = f" — {entry['field_of_study']}" if entry.get("field_of_study") else ""
                        st.markdown(f"**{degree}{field}**")
                        meta_parts = []
                        if entry.get("institution"):
                            meta_parts.append(entry["institution"])
                        if entry.get("start_year") or entry.get("end_year"):
                            years = f"{entry.get('start_year') or ''} - {entry.get('end_year') or ''}".strip(" -")
                            meta_parts.append(years)
                        if entry.get("score"):
                            meta_parts.append(f"{entry.get('score_type') or 'Score'}: {entry['score']}")
                        if meta_parts:
                            st.caption(" | ".join(meta_parts))
                else:
                    display_extracted_data(edu)

            all_exp = analysis.get("experience", []) + analysis.get("internships", [])
            with st.expander("💼 Work Experience & Internships", expanded=bool(all_exp)):
                if all_exp:
                    for entry in all_exp:
                        title = entry.get("job_title") or "Role not specified"
                        org = f" @ {entry['organization']}" if entry.get("organization") else ""
                        emp_type = f" ({entry['employment_type']})" if entry.get("employment_type") else ""
                        st.markdown(f"**{title}{org}**{emp_type}")
                        date_str = " - ".join(p for p in [entry.get("start_date"), entry.get("end_date")] if p)
                        if date_str:
                            st.caption(date_str)
                        for item in entry.get("responsibilities", []) + entry.get("achievements", []):
                            st.markdown(f"- {item}")
                        if entry.get("technologies"):
                            st.caption("Technologies: " + ", ".join(entry["technologies"]))
                else:
                    display_extracted_data(analysis["work_experience"])

            proj = analysis["projects"]
            proj_entries = proj.get("entries", [])
            with st.expander("🚀 Projects", expanded=bool(proj_entries)):
                if proj_entries:
                    for entry in proj_entries:
                        st.markdown(f"**{entry.get('title', 'Untitled Project')}**")
                        if entry.get("description"):
                            st.write(entry["description"])
                        if entry.get("technologies"):
                            st.caption("Technologies: " + ", ".join(entry["technologies"]))
                        links = [lnk for lnk in [entry.get("github_link"), entry.get("live_link")] if lnk]
                        if links:
                            st.caption("Links: " + " | ".join(links))
                else:
                    display_extracted_data(proj)

            certs = analysis["certifications"]
            cert_entries = certs.get("entries", [])
            with st.expander("🏆 Certifications", expanded=bool(cert_entries)):
                if cert_entries:
                    for entry in cert_entries:
                        parts = [f"**{entry.get('name', 'Certification')}**"]
                        if entry.get("issuer"):
                            parts.append(entry["issuer"])
                        if entry.get("issue_date"):
                            parts.append(entry["issue_date"])
                        st.markdown(" | ".join(parts))
                        if entry.get("url"):
                            st.caption(entry["url"])
                else:
                    display_extracted_data(certs)

            ach = analysis["achievements"]
            ach_titles = ach.get("achievement_titles", [])
            ach_descs = ach.get("achievement_descriptions", [])
            with st.expander("🌟 Achievements", expanded=bool(ach_titles or ach_descs)):
                if ach_titles:
                    for title in ach_titles:
                        st.markdown(f"- {title}")
                    for desc in ach_descs:
                        st.caption(desc)
                else:
                    display_extracted_data(ach)

            if analysis.get("professional_summary"):
                with st.expander("📝 Professional Summary"):
                    st.write(analysis["professional_summary"])

            if (
                analysis.get("publications")
                or analysis.get("languages")
                or analysis.get("interests")
            ):
                with st.expander("📚 Additional Sections (Publications, Languages, Interests)"):
                    if analysis.get("publications"):
                        st.markdown("**Publications**")
                        for pub in analysis["publications"]:
                            st.markdown(f"- {pub}")
                    if analysis.get("languages"):
                        st.markdown("**Languages**")
                        st.write(" · ".join(analysis["languages"]))
                    if analysis.get("interests"):
                        st.markdown("**Interests**")
                        st.write(" · ".join(analysis["interests"]))

        # ------------------------------------------
        # TAB 2: ADVANCED SKILL ANALYSIS
        # ------------------------------------------
        with tab_skills:
            st.subheader("Skill Evidence & Category Analysis")
            st.caption(
                "Note: Skill mentions or section listings indicate where terms appear in the resume; "
                "they do not prove proficiency."
            )

            s1, s2, s3, s4 = st.columns(4)
            s1.metric("Total Unique Skills", skill_analysis.get("total_unique_skills", 0))
            s2.metric("Listed & Demonstrated", len(skill_analysis.get("both_listed_and_demonstrated", [])))
            s3.metric("Listed Only", len(skill_analysis.get("listed_only", [])))
            s4.metric("Demonstrated Only", len(skill_analysis.get("demonstrated_only", [])))

            c_left, c_right = st.columns(2)
            with c_left:
                cat_fig = build_skill_category_chart(skill_analysis)
                if cat_fig is not None:
                    st.plotly_chart(cat_fig, width="stretch", alt="Skill category distribution")
                else:
                    st.info("No categorized technical skills detected.")
            with c_right:
                ev_fig = build_skill_evidence_chart(skill_analysis)
                if ev_fig is not None:
                    st.plotly_chart(ev_fig, width="stretch", alt="Skill evidence breakdown")
                else:
                    st.info("No skill evidence breakdown available.")

            skill_records = skill_analysis.get("skills", [])
            if skill_records:
                df_skills = pd.DataFrame([
                    {
                        "Skill": item["skill"],
                        "Category": item["category"],
                        "Status": item["status"].replace("_", " ").title(),
                        "Evidence Quality": item["evidence_quality"].replace("_", " ").title(),
                        "Sections": ", ".join(item["sections"]),
                        "Mentions": item["mention_count"],
                    }
                    for item in skill_records
                ])
                st.dataframe(df_skills, width="stretch", hide_index=True)

                with st.expander("Inspect Supporting Skill Evidence"):
                    for item in skill_records:
                        if item.get("evidence"):
                            st.markdown(f"**{item['skill']}** ({item['category']} — {item['status'].replace('_', ' ')})")
                            for ev in item["evidence"]:
                                st.caption(f"[{ev.get('section')}] ({ev.get('evidence_type')}) {ev.get('text')}")
            else:
                st.info("No technical skills were detected in this resume.")

        # ------------------------------------------
        # TAB 3: JOB DESCRIPTION MATCHING
        # ------------------------------------------
        with tab_jd:
            st.subheader("Explainable Job Description Matching")
            st.text_area(
                "Paste a target job description to analyze requirement alignment",
                key="jd_input",
                height=150,
                placeholder="e.g., Looking for a Python engineer with 2+ years of experience in FastAPI, React, Docker, and PostgreSQL...",
            )

            if jd_error:
                st.warning(jd_error)
            elif jd_bundle:
                jm = jd_bundle["job_match"]
                for w in jm.get("warnings", []):
                    st.warning(w)

                m1, m2, m3, m4 = st.columns(4)
                score_val = jm.get("match_score")
                m1.metric("Requirement Match", f"{score_val}%" if score_val is not None else "N/A")
                m2.metric("Demonstrated", len(jm.get("matched_demonstrated", [])))
                m3.metric("Listed Only / Partial", len(jm.get("matched_listed_only", [])) + len(jm.get("partial_matches", [])))
                m4.metric("Missing", len(jm.get("missing_requirements", [])))

                st.info(jm.get("score_explanation", ""))
                sim = jm.get("supplementary_text_similarity")
                if sim is not None:
                    st.caption(f"Supplementary TF-IDF text similarity (informational only): {sim}%")

                jm_fig = build_job_match_chart(jm)
                if jm_fig is not None:
                    st.plotly_chart(jm_fig, width="stretch", alt="Job requirement alignment breakdown")

                col_a, col_b = st.columns(2)
                with col_a:
                    exp_cmp = jm.get("experience_comparison", {})
                    st.markdown("**Experience Requirement Comparison**")
                    st.write(exp_cmp.get("explanation", "Not available."))
                with col_b:
                    edu_cmp = jm.get("education_comparison", {})
                    st.markdown("**Education Requirement Comparison**")
                    st.write(edu_cmp.get("explanation", "Not available."))

                req_ev = jm.get("requirement_evidence", [])
                if req_ev:
                    df_req = pd.DataFrame([
                        {
                            "Requirement": r["requirement"],
                            "Type": r["requirement_type"].replace("_", " ").title(),
                            "Match": r["match_type"].replace("_", " ").title(),
                            "Resume Sections": ", ".join(r["resume_sections"]) or "None",
                            "Explanation": r["explanation"],
                        }
                        for r in req_ev
                    ])
                    st.dataframe(df_req, width="stretch", hide_index=True)
            else:
                st.info("Paste a job description above to compare requirements, evidence, experience, and education.")

        # ------------------------------------------
        # TAB 4: IMPROVEMENT SUGGESTIONS
        # ------------------------------------------
        with tab_suggestions:
            st.subheader("Actionable Resume Improvement Suggestions")
            st.caption(active_suggestions.get("summary", ""))
            for w in active_suggestions.get("warnings", []):
                st.warning(w)

            pdist = active_suggestions.get("priority_distribution", {})
            p1, p2, p3, p4 = st.columns(4)
            p1.metric("Total Suggestions", active_suggestions.get("total_suggestions", 0))
            p2.metric("High Priority", pdist.get("high", 0))
            p3.metric("Medium Priority", pdist.get("medium", 0))
            p4.metric("Low Priority", pdist.get("low", 0))

            sug_fig = build_suggestion_priority_chart(active_suggestions)
            if sug_fig is not None:
                st.plotly_chart(sug_fig, width="stretch", alt="Suggestions by priority")

            all_sugs = active_suggestions.get("suggestions", [])
            if all_sugs:
                selected_priorities = st.pills(
                    "Filter by priority",
                    options=["high", "medium", "low"],
                    default=["high", "medium", "low"],
                    selection_mode="multi",
                )
                filtered = [s for s in all_sugs if s["priority"] in (selected_priorities or [])]
                if not filtered:
                    st.info("No suggestions match the selected priority filter.")
                for sug in filtered:
                    badge = {"high": "🔴 HIGH", "medium": "🟡 MEDIUM", "low": "🟢 LOW"}.get(sug["priority"], sug["priority"].upper())
                    with st.container(border=True):
                        st.markdown(f"**{badge} · [{sug['category']}] {sug['title']}**")
                        st.write(f"**Issue:** {sug['issue']}")
                        st.write(f"**Recommendation:** {sug['recommendation']}")
                        st.caption(f"Rationale: {sug['rationale']} | Section: {sug['related_section']}")
                        with st.expander("Supporting Evidence"):
                            st.json(sug["evidence"])
            else:
                st.success("No major improvement suggestions generated for this resume.")

        # ------------------------------------------
        # TAB 5: CONTEXTUAL NLP & EXPORT
        # ------------------------------------------
        with tab_nlp:
            st.subheader("Contextual NLP Analysis & Export")
            sections = analysis.get("sections", [])
            sentences = analysis.get("contextual_analysis", {}).get("sentences", [])
            entities = analysis.get("named_entities", [])
            relationships = analysis.get("relationships", [])

            c1, c2, c3, c4 = st.columns(4)
            c1.metric("Detected Sections", len(sections))
            c2.metric("Analyzed Sentences", len(sentences))
            c3.metric("Named Entities", len(entities))
            c4.metric("Action-Skill Links", len(relationships))

            export_payload = {
                "parsed_resume": analysis,
                "validation": validation,
                "skill_analysis": skill_analysis,
                "suggestions": active_suggestions,
            }
            if jd_bundle:
                export_payload["job_match"] = jd_bundle["job_match"]

            st.download_button(
                label="Download Full Analysis (JSON)",
                data=json.dumps(export_payload, indent=2, default=str),
                file_name=f"{file_name.rsplit('.', 1)[0]}_analysis.json",
                mime="application/json",
            )

            with st.expander("View Original Extracted Text"):
                st.text_area("Resume Content", value=resume_text, height=260, disabled=True)

            if relationships:
                with st.expander("Evidence-Based Action-Skill Relationships"):
                    st.json(relationships)

            if sentences:
                with st.expander("Sentence Classifications"):
                    st.json([
                        {
                            "section": s.get("section"),
                            "classification": s.get("classification"),
                            "text": s.get("text"),
                            "skills": s.get("skills", []),
                            "organizations": s.get("organizations", []),
                        }
                        for s in sentences
                    ])

            if entities:
                with st.expander("Interpreted Named Entities"):
                    st.json(entities)

    except DocumentReadError as error:
        st.error(f"Document processing error: {error}")
    except ResumeParsingError as error:
        st.error(f"Resume parsing error: {error}")
    except Exception as error:
        st.error(f"An unexpected error occurred: {error}")
else:
    st.info("Please upload a PDF or DOCX resume to get started.")


# ==================================================
# FOOTER
# ==================================================

st.divider()
st.caption("Resume Parser NLP | Python • Streamlit • spaCy • NLTK • scikit-learn • Plotly")
