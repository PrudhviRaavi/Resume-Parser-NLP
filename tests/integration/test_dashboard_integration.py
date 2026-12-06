"""
Integration tests for Phase 7.5 Dashboard Analytics & Plotly Helpers.
"""

from pathlib import Path

from analytics.dashboard_helpers import (
    build_job_match_chart,
    build_section_coverage_chart,
    build_skill_category_chart,
    build_skill_evidence_chart,
    build_suggestion_priority_chart,
    run_jd_analytics,
    run_resume_analytics,
)
from streamlit.testing.v1 import AppTest


def test_fresher_and_experienced_bundles():
    fresher_text = """
    ROHAN VERMA
    rohan.verma@gmail.com | +91 9811223344

    EDUCATION
    B.Tech in Computer Science
    State Institute of Technology | 2021 - 2025

    TECHNICAL SKILLS
    Python, React, Docker

    PROJECTS
    Smart Campus App
    - Built campus map using React and Python.
    Technologies: React, Python
    """
    bundle = run_resume_analytics(fresher_text)
    assert bundle["validation"]["validation_status"] in {"valid", "warnings"}
    assert bundle["skill_analysis"]["total_unique_skills"] >= 3
    assert bundle["suggestions"]["total_suggestions"] >= 1
    assert build_skill_category_chart(bundle["skill_analysis"]) is not None
    assert build_skill_evidence_chart(bundle["skill_analysis"]) is not None
    assert build_section_coverage_chart(bundle["parsed"]["score"]) is not None
    assert build_suggestion_priority_chart(bundle["suggestions"]) is not None

    # With JD
    jd_bundle = run_jd_analytics(bundle["parsed"], "Requires Python, React, and Kubernetes.")
    assert "Kubernetes" in jd_bundle["job_match"]["missing_requirements"]
    assert build_job_match_chart(jd_bundle["job_match"]) is not None
    titles = [s["title"] for s in jd_bundle["suggestions"]["suggestions"]]
    assert len(titles) == len(set(titles))
    print("Fresher + JD analytics bundle: PASSED")


def test_incomplete_resume_and_sample_resume():
    incomplete = """
    SAMIRA PATEL
    samira@example.com

    SUMMARY
    Motivated professional seeking new opportunities.
    """
    bundle = run_resume_analytics(incomplete)
    assert bundle["validation"]["validation_status"] == "incomplete"
    assert bundle["skill_analysis"]["total_unique_skills"] == 0
    assert build_skill_category_chart(bundle["skill_analysis"]) is None
    assert build_skill_evidence_chart(bundle["skill_analysis"]) is None

    sample_text = Path("test_data/sample_resume.txt").read_text(encoding="utf-8")
    sample_bundle = run_resume_analytics(sample_text)
    assert sample_bundle["parsed"]["score"]["overall_score"] == 100
    print("Incomplete & sample resume bundles: PASSED")


def test_malformed_chart_inputs():
    for bad in (None, {}, "invalid", [], 123, {"category_distribution": "bad"}):
        assert build_skill_category_chart(bad) is None
        assert build_skill_evidence_chart(bad) is None
        assert build_section_coverage_chart(bad) is None
        assert build_job_match_chart(bad) is None
        assert build_suggestion_priority_chart(bad) is None
    print("Malformed chart inputs: PASSED")


def test_streamlit_app_smoke():
    app_path = Path(__file__).resolve().parents[2] / "app.py"
    at = AppTest.from_file(str(app_path), default_timeout=20)
    at.run()
    assert not at.exception, f"AppTest exception: {at.exception}"
    assert any("Resume Parser NLP" in t.value for t in at.title)
    # Verify sidebar Clear Cached Data button works cleanly
    clear_btns = [b for b in at.button if b.key == "clear_cache_btn"]
    assert len(clear_btns) == 1
    clear_btns[0].click().run()
    assert not at.exception

    # Verify two independent AppTest sessions do not share session_state caches
    at_a = AppTest.from_file(str(app_path), default_timeout=20)
    at_b = AppTest.from_file(str(app_path), default_timeout=20)
    at_a.run()
    at_b.run()
    at_a.session_state["_session_analytics_cache"] = {"k1": {"user": "A"}}
    at_b.session_state["_session_analytics_cache"] = {"k2": {"user": "B"}}
    [b for b in at_a.button if b.key == "clear_cache_btn"][0].click().run()
    assert "_session_analytics_cache" not in at_a.session_state
    assert at_b.session_state["_session_analytics_cache"] == {"k2": {"user": "B"}}
    print("Streamlit AppTest smoke, cache clear & session isolation test: PASSED")


if __name__ == "__main__":
    print("\n========== DASHBOARD INTEGRATION TESTS ==========\n")
    test_fresher_and_experienced_bundles()
    test_incomplete_resume_and_sample_resume()
    test_malformed_chart_inputs()
    test_streamlit_app_smoke()
    print("\n========== ALL DASHBOARD INTEGRATION TESTS PASSED ==========")
