"""
Resume Parser NLP — Streamlit Analytics Dashboard (Phase 7.5).
"""

import json
import re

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
from analytics.multi_job_matcher import (
    MultiJobMatchError,
    evaluate_candidate_against_jobs,
)
from analytics.report_exporter import (
    ReportExportError,
    export_report_json,
    export_report_markdown,
    export_report_pdf,
)
from analytics.resume_comparison import ResumeComparisonError, compare_resumes
from analytics.resume_scorer import get_resume_score_feedback
from modules.document_reader import DocumentReadError, extract_text
from modules.ocr_processor import get_ocr_status
from modules.privacy_security import (
    DATA_RETENTION_POLICY,
    PrivacySecurityError,
    compute_content_digest,
    validate_upload_security,
)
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
# SESSION-SCOPED CACHE WRAPPERS (PRIVACY-ISOLATED)
# ==================================================

_MAX_SESSION_CACHE_ENTRIES = 4


def _session_cache_get(bucket: str, key: str):
    cache = st.session_state.setdefault(bucket, {})
    return cache.get(key)


def _session_cache_set(bucket: str, key: str, value) -> None:
    cache = st.session_state.setdefault(bucket, {})
    if key in cache:
        cache.pop(key)
    elif len(cache) >= _MAX_SESSION_CACHE_ENTRIES:
        oldest_key = next(iter(cache))
        cache.pop(oldest_key, None)
    cache[key] = value


def cached_extract_text(file_name: str, file_bytes: bytes) -> str:
    """Extract document text once per uploaded file within the current session."""
    key = f"{file_name}:{compute_content_digest(file_bytes)}"
    hit = _session_cache_get("_session_text_cache", key)
    if hit is not None:
        return hit
    text = extract_text(file_name, file_bytes)
    _session_cache_set("_session_text_cache", key, text)
    return text


def cached_resume_analytics(resume_text: str) -> dict:
    """Run parsing, validation, skill analysis, and suggestions once per session resume."""
    key = compute_content_digest(resume_text.encode("utf-8", errors="replace"))
    hit = _session_cache_get("_session_analytics_cache", key)
    if hit is not None:
        return hit
    result = run_resume_analytics(resume_text)
    _session_cache_set("_session_analytics_cache", key, result)
    return result


def cached_jd_analytics(resume_text: str, job_description: str) -> dict:
    """Run JD matching and JD-aware suggestions without re-parsing the resume."""
    base = cached_resume_analytics(resume_text)
    key = compute_content_digest(f"{resume_text}\n---\n{job_description}".encode("utf-8", errors="replace"))
    hit = _session_cache_get("_session_jd_cache", key)
    if hit is not None:
        return hit
    result = run_jd_analytics(base["parsed"], job_description)
    _session_cache_set("_session_jd_cache", key, result)
    return result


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
    ocr_info = get_ocr_status()
    if ocr_info["available"]:
        st.success("Optional Local OCR: Available (Tesseract)")
    else:
        st.caption("Optional Local OCR: Not installed (standard PDF/DOCX unaffected)")
    st.divider()
    st.markdown("**Privacy & Local Data**")
    st.caption(DATA_RETENTION_POLICY["resume_disk_storage"])
    if st.button("Clear Cached Data", key="clear_cache_btn"):
        for k in (
            "_session_text_cache",
            "_session_analytics_cache",
            "_session_jd_cache",
            "resume_text",
            "resume_file_name",
            "jd_input",
            "multi_jd_input",
            "compare_resume_text",
        ):
            st.session_state.pop(k, None)
        st.success("Session data cleared.")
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
        upload_meta = validate_upload_security(file_name, file_bytes)
        safe_name = upload_meta["safe_filename"]

        with st.spinner("Extracting resume text..."):
            resume_text = cached_extract_text(safe_name, file_bytes)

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

        tab_overview, tab_skills, tab_jd, tab_compare, tab_suggestions, tab_nlp = st.tabs([
            "Overview & Extracted Data",
            "Skill Analysis",
            "Job Description Match",
            "Resume Comparison",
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

            intel_report = bundle.get("intelligence_report") or {}
            qual_assess = intel_report.get("resume_quality_assessment") or {}
            if qual_assess:
                with st.expander(
                    f"Resume Quality & Evidence Assessment ({qual_assess.get('overall_quality_score', 0.0)}/100)",
                    expanded=False,
                ):
                    q_dims = qual_assess.get("dimension_scores") or {}
                    if q_dims:
                        st.dataframe(
                            pd.DataFrame([
                                {"Dimension": k.replace("_", " ").title(), "Score (0-100)": v}
                                for k, v in q_dims.items()
                            ]),
                            width="stretch",
                            hide_index=True,
                        )
                    st.caption(qual_assess.get("disclaimer", ""))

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
            norm_titles = {re.sub(r"\s+", " ", t.lower()).strip() for t in ach_titles if isinstance(t, str)}
            unique_descs = [
                d for d in ach_descs
                if isinstance(d, str)
                and re.sub(r"\s+", " ", d.lower()).strip() not in norm_titles
                and not any(re.sub(r"\s+", " ", d.lower()).strip() in nt for nt in norm_titles)
            ]
            with st.expander("🌟 Achievements", expanded=bool(ach_titles or unique_descs)):
                if ach_titles:
                    for title in ach_titles:
                        st.markdown(f"- {title}")
                    for desc in unique_descs:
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

            with st.expander("Multi-Job Evaluation (compare against multiple JDs separated by ---)"):
                multi_jds_raw = st.text_area(
                    "Paste multiple job descriptions separated by a line containing ---",
                    key="multi_jd_input",
                    height=130,
                )
                if multi_jds_raw.strip():
                    jd_blocks = [b.strip() for b in re.split(r"\r?\n\s*---\s*\r?\n", multi_jds_raw.strip()) if b.strip()]
                    if jd_blocks:
                        try:
                            multi_res = evaluate_candidate_against_jobs(
                                analysis,
                                [
                                    {"job_id": f"role_{i+1}", "title": f"Target Role {i+1}", "job_description": blk}
                                    for i, blk in enumerate(jd_blocks)
                                ],
                            )
                            st.dataframe(
                                pd.DataFrame([
                                    {
                                        "Role": ev["title"],
                                        "Weighted Score": ev["weighted_match_score"],
                                        "Strong Skills": ", ".join(ev["strongest_evidence"]["skills"]) or "None",
                                        "Missing Mandatory": ", ".join(ev["missing_requirements"]["mandatory_skills"]) or "None",
                                    }
                                    for ev in multi_res["job_evaluations"]
                                ]),
                                width="stretch",
                                hide_index=True,
                            )
                            st.caption(multi_res["disclaimer"])
                        except MultiJobMatchError as err:
                            st.warning(str(err))

        # ------------------------------------------
        # TAB 4: RESUME COMPARISON
        # ------------------------------------------
        with tab_compare:
            st.subheader("Evidence-Based Resume Comparison")
            st.caption("Compare the uploaded resume against a second resume using neutral, evidence-based criteria.")
            comp_file = st.file_uploader(
                "Upload second resume for comparison (PDF or DOCX)",
                type=["pdf", "docx"],
                key="compare_resume_uploader",
            )
            comp_text_input = st.text_area(
                "Or paste second resume text for comparison",
                key="compare_resume_text",
                height=120,
            )
            second_text = ""
            if comp_file is not None:
                try:
                    c_bytes = comp_file.getvalue()
                    c_meta = validate_upload_security(comp_file.name, c_bytes)
                    second_text = cached_extract_text(c_meta["safe_filename"], c_bytes)
                except (PrivacySecurityError, DocumentReadError) as err:
                    st.error(str(err))
            elif comp_text_input.strip():
                second_text = comp_text_input.strip()

            if second_text:
                try:
                    second_parsed = cached_resume_analytics(second_text)["parsed"]
                    comp_result = compare_resumes([
                        {"label": "Primary Resume", "parsed_resume": analysis},
                        {"label": "Comparison Resume", "parsed_resume": second_parsed},
                    ])
                    st.dataframe(
                        pd.DataFrame([
                            {
                                "Candidate": c["label"],
                                "Weighted Score": c["weighted_criteria_score"],
                                "Unique Skills": len(c["unique_skills"]),
                                "Demonstrated Skills": len(c["demonstrated_skills"]),
                                "Missing Info Items": len(c["missing_information"]),
                            }
                            for c in comp_result["candidates"]
                        ]),
                        width="stretch",
                        hide_index=True,
                    )
                    st.info(comp_result["fairness_notice"])
                    shared_all = comp_result.get("skill_overlap", {}).get("shared_by_all", [])
                    st.markdown(f"**Shared Skills:** {', '.join(shared_all) if shared_all else 'None'}")
                    with st.expander("Detailed Skill & Missing-Information Differences"):
                        for c in comp_result["candidates"]:
                            st.markdown(f"**{c['label']}**")
                            st.write(f"- Unique skills: {', '.join(c['unique_skills']) if c['unique_skills'] else 'None'}")
                            st.write(f"- Missing info: {'; '.join(c['missing_information']) if c['missing_information'] else 'None'}")
                except (ResumeComparisonError, ResumeParsingError) as err:
                    st.warning(str(err))
            else:
                st.info("Upload or paste a second resume above to run an evidence-based comparison.")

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
            sections = analysis.get("sections", {})
            section_count = (
                sum(1 for k, v in sections.items() if k != "other" and str(v or "").strip())
                if isinstance(sections, dict)
                else len(sections)
            )
            sentences = analysis.get("contextual_analysis", {}).get("sentences", [])
            entities = analysis.get("named_entities", [])
            relationships = analysis.get("relationships", [])

            c1, c2, c3, c4 = st.columns(4)
            c1.metric("Detected Sections", section_count)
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
                file_name=f"{safe_name.rsplit('.', 1)[0]}_analysis.json",
                mime="application/json",
            )

            if intel_report:
                st.divider()
                st.markdown("**Shareable Intelligence Report Export**")
                include_pii = st.checkbox(
                    "Include personal contact info in exported reports",
                    value=False,
                    key="export_include_pii",
                )
                active_intel = (
                    jd_bundle["intelligence_report"]
                    if jd_bundle and jd_bundle.get("intelligence_report")
                    else intel_report
                )
                stem = safe_name.rsplit(".", 1)[0]
                e1, e2, e3 = st.columns(3)
                try:
                    with e1:
                        st.download_button(
                            label="Export Report (JSON)",
                            data=export_report_json(active_intel, include_personal_info=include_pii),
                            file_name=f"{stem}_intelligence.json",
                            mime="application/json",
                            key="dl_intel_json",
                        )
                    with e2:
                        st.download_button(
                            label="Export Report (Markdown)",
                            data=export_report_markdown(active_intel, include_personal_info=include_pii),
                            file_name=f"{stem}_intelligence.md",
                            mime="text/markdown",
                            key="dl_intel_md",
                        )
                    with e3:
                        st.download_button(
                            label="Export Report (PDF)",
                            data=export_report_pdf(active_intel, include_personal_info=include_pii),
                            file_name=f"{stem}_intelligence.pdf",
                            mime="application/pdf",
                            key="dl_intel_pdf",
                        )
                except ReportExportError as err:
                    st.error(f"Report export error: {err}")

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

    except PrivacySecurityError as error:
        st.error(f"File validation error: {error}")
    except DocumentReadError as error:
        st.error(f"Document processing error: {error}")
        if "scanned" in str(error).lower():
            st.info(get_ocr_status()["setup_instructions"])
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
