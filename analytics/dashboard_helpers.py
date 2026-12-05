"""
Dashboard analytics orchestration and Plotly chart builders (Phase 7.5).

Keeps business/chart logic modular, testable, and separate from Streamlit UI
rendering. All functions handle empty or malformed inputs gracefully.
"""

from typing import Any, Dict, Optional

import plotly.express as px
import plotly.graph_objects as go

from analytics.explainable_job_matcher import (
    ExplainableJobMatchError,
    explain_job_match,
)
from analytics.extraction_validator import (
    ExtractionValidationError,
    validate_extraction,
)
from analytics.job_matcher import JobMatchError, analyze_job_match
from analytics.resume_intelligence_report import (
    IntelligenceReportError,
    generate_intelligence_report,
)
from analytics.resume_suggestions import (
    ResumeSuggestionError,
    generate_resume_suggestions,
)
from analytics.skill_analyzer import SkillAnalysisError, analyze_skills
from modules.resume_parser import parse_resume


def run_resume_analytics(resume_text: str) -> Dict[str, Any]:
    """
    Parse resume text once and run Phase 7.1, 7.2, and 7.4 (general) analytics.
    """
    parsed = parse_resume(resume_text)

    try:
        validation = validate_extraction(parsed)
    except ExtractionValidationError as err:
        validation = {
            "validation_status": "incomplete",
            "field_coverage": {},
            "issues": [],
            "summary": f"Validation unavailable: {err}",
        }

    try:
        skill_analysis = analyze_skills(parsed)
    except SkillAnalysisError as err:
        skill_analysis = {
            "skills": [],
            "category_distribution": {},
            "total_unique_skills": 0,
            "listed_only": [],
            "demonstrated": [],
            "demonstrated_only": [],
            "both_listed_and_demonstrated": [],
            "multi_section_skills": [],
            "most_frequently_evidenced": [],
            "section_distribution": {},
            "summary": f"Skill analysis unavailable: {err}",
        }

    try:
        suggestions = generate_resume_suggestions(parsed)
    except ResumeSuggestionError as err:
        suggestions = {
            "suggestions": [],
            "total_suggestions": 0,
            "priority_distribution": {"high": 0, "medium": 0, "low": 0},
            "category_distribution": {},
            "summary": f"Suggestions unavailable: {err}",
            "warnings": [],
        }

    try:
        intelligence_report = generate_intelligence_report(parsed)
    except IntelligenceReportError:
        intelligence_report = None

    return {
        "parsed": parsed,
        "validation": validation,
        "skill_analysis": skill_analysis,
        "suggestions": suggestions,
        "intelligence_report": intelligence_report,
    }


def run_jd_analytics(
    parsed_resume: Dict[str, Any],
    job_description: str,
) -> Dict[str, Any]:
    """Run Phase 7.3 job matching, JD-aware Phase 7.4 suggestions, and Phase 9 intelligence."""
    job_match = analyze_job_match(parsed_resume, job_description)
    try:
        suggestions = generate_resume_suggestions(parsed_resume, job_match=job_match)
    except ResumeSuggestionError:
        suggestions = None

    try:
        explainable_job_match = explain_job_match(parsed_resume, job_description)
    except ExplainableJobMatchError:
        explainable_job_match = None

    try:
        intelligence_report = generate_intelligence_report(parsed_resume, job_description=job_description)
    except IntelligenceReportError:
        intelligence_report = None

    return {
        "job_match": job_match,
        "suggestions": suggestions,
        "explainable_job_match": explainable_job_match,
        "intelligence_report": intelligence_report,
    }


def build_skill_category_chart(skill_analysis: Any) -> Optional[go.Figure]:
    """Build a horizontal bar chart of skill counts by category."""
    if not isinstance(skill_analysis, dict):
        return None
    cat_dist = skill_analysis.get("category_distribution")
    if not isinstance(cat_dist, dict) or not cat_dist:
        return None

    items = sorted(cat_dist.items(), key=lambda x: x[1])
    categories = [k for k, _ in items]
    counts = [v for _, v in items]

    fig = px.bar(
        x=counts,
        y=categories,
        orientation="h",
        labels={"x": "Unique Skills", "y": "Category"},
        title="Skill Category Distribution",
    )
    fig.update_layout(margin=dict(l=10, r=10, t=40, b=10), height=320)
    return fig


def build_skill_evidence_chart(skill_analysis: Any) -> Optional[go.Figure]:
    """Build a donut chart comparing listed-only, demonstrated-only, and both."""
    if not isinstance(skill_analysis, dict):
        return None

    both_cnt = len(skill_analysis.get("both_listed_and_demonstrated") or [])
    listed_cnt = len(skill_analysis.get("listed_only") or [])
    demo_only_cnt = len(skill_analysis.get("demonstrated_only") or [])

    if both_cnt + listed_cnt + demo_only_cnt == 0:
        return None

    fig = px.pie(
        names=["Listed & Demonstrated", "Listed Only", "Demonstrated Only"],
        values=[both_cnt, listed_cnt, demo_only_cnt],
        hole=0.45,
        title="Skill Evidence Breakdown",
    )
    fig.update_layout(margin=dict(l=10, r=10, t=40, b=10), height=320)
    return fig


def build_section_coverage_chart(score_result: Any) -> Optional[go.Figure]:
    """Build a bar chart of earned score vs maximum weight per resume category."""
    if not isinstance(score_result, dict):
        return None
    cat_scores = score_result.get("category_scores")
    if not isinstance(cat_scores, dict) or not cat_scores:
        return None

    labels = []
    earned = []
    weights = []
    for cat, details in cat_scores.items():
        if not isinstance(details, dict):
            continue
        labels.append(cat.replace("_", " ").title())
        earned.append(details.get("earned_score", 0))
        weights.append(details.get("weight", 0))

    if not labels:
        return None

    fig = go.Figure(data=[
        go.Bar(name="Earned Points", x=labels, y=earned),
        go.Bar(name="Max Weight", x=labels, y=weights, opacity=0.35),
    ])
    fig.update_layout(
        barmode="overlay",
        title="Resume Completeness by Category",
        yaxis_title="Points",
        margin=dict(l=10, r=10, t=40, b=10),
        height=320,
    )
    return fig


def build_job_match_chart(job_match: Any) -> Optional[go.Figure]:
    """Build a bar chart of JD requirement match classifications."""
    if not isinstance(job_match, dict):
        return None

    demo = len(job_match.get("matched_demonstrated") or [])
    listed = len(job_match.get("matched_listed_only") or [])
    partial = len(job_match.get("partial_matches") or [])
    missing = len(job_match.get("missing_requirements") or [])

    if demo + listed + partial + missing == 0:
        return None

    fig = px.bar(
        x=["Demonstrated", "Listed Only", "Partial Match", "Missing"],
        y=[demo, listed, partial, missing],
        labels={"x": "Match Classification", "y": "Requirements"},
        title="Job Requirement Alignment Breakdown",
    )
    fig.update_layout(margin=dict(l=10, r=10, t=40, b=10), height=300)
    return fig


def build_suggestion_priority_chart(suggestions_result: Any) -> Optional[go.Figure]:
    """Build a bar chart of improvement suggestions by priority."""
    if not isinstance(suggestions_result, dict):
        return None
    pdist = suggestions_result.get("priority_distribution")
    if not isinstance(pdist, dict):
        return None

    high = pdist.get("high", 0)
    med = pdist.get("medium", 0)
    low = pdist.get("low", 0)
    if high + med + low == 0:
        return None

    fig = px.bar(
        x=["High", "Medium", "Low"],
        y=[high, med, low],
        labels={"x": "Priority", "y": "Suggestions"},
        title="Suggestions by Priority",
    )
    fig.update_layout(margin=dict(l=10, r=10, t=40, b=10), height=280)
    return fig
