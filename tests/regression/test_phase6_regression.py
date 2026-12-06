"""
Comprehensive generalization and regression tests for Phase 6 Hybrid NLP Architecture.
"""

from pathlib import Path

from data.skills_dictionary import SKILLS_DICTIONARY
from modules.nlp.context_analyzer import analyze_context
from modules.resume_parser import ResumeParsingError, parse_resume
from modules.skill_extractor import extract_technical_skills


def test_conventional_resume():
    text = Path("test_data/sample_resume.txt").read_text(encoding="utf-8")
    result = parse_resume(text)

    assert result["personal_information"]["name"] == "ALEX MORGAN"
    assert result["personal_information"]["email"] == "alex.morgan@email.com"
    assert result["professional_summary"]
    assert len(result["experience"]) == 1
    assert result["experience"][0]["organization"] == "Cloud Systems Ltd."
    assert len(result["internships"]) == 1
    assert result["internships"][0]["organization"] == "BrightTech Solutions"
    assert len(result["projects"]["entries"]) == 2
    assert len(result["certifications"]["entries"]) == 2
    assert result["publications"] == ["Research paper on NLP-based document processing."]
    assert result["languages"] == ["English", "German"]
    assert result["score"]["overall_score"] == 100
    print("Conventional resume: PASSED")


def test_alternative_headings_and_indian_contact():
    resume = """
    PRIYA SHARMA
    priya.sharma@example.in | +91-9876543210
    Location: Bengaluru, India
    Portfolio: https://priyasharma.dev
    GitHub: https://github.com/priyasharma

    ABOUT ME
    Data scientist focused on NLP and predictive modeling.

    CORE COMPETENCIES
    Python, PyTorch, Scikit-learn, PostgreSQL

    ACADEMIC BACKGROUND
    M.Tech in Data Science
    Indian Institute of Science | 2021 - 2023
    CGPA: 9.2/10

    EMPLOYMENT HISTORY
    Data Scientist | Nova Analytics Pvt. Ltd.
    01/2023 - Present
    • Built NLP pipelines using Python and PyTorch.
    • Reduced inference latency by 35%.

    Machine Learning Engineer | Alpha Data Corp
    06/2021 - 12/2022
    ▪ Deployed predictive models with Docker and FastAPI.

    SELECTED TECHNICAL WORK
    Churn Predictor
    ▪ Trained gradient boosting models for customer retention.
    Tech Stack: Python, Scikit-learn, FastAPI
    Live: https://churn-demo.vercel.app
    GitHub: https://github.com/priyasharma/churn-predictor

    CREDENTIALS
    TensorFlow Developer Certificate | Google | 2024
    """
    result = parse_resume(resume)
    pi = result["personal_information"]
    assert pi["name"] == "PRIYA SHARMA"
    assert pi["phone"] == "+91-9876543210"
    assert pi["portfolio"] == "https://priyasharma.dev"
    assert "Bengaluru" in (pi["location"] or "")
    assert result["professional_summary"]
    assert len(result["education"]["entries"]) == 1
    assert result["education"]["entries"][0]["field_of_study"] == "Data Science"
    assert len(result["experience"]) == 2
    assert result["experience"][0]["organization"] == "Nova Analytics Pvt. Ltd."
    assert result["experience"][0]["is_current"] is True
    assert result["experience"][1]["organization"] == "Alpha Data Corp"
    assert len(result["projects"]["entries"]) == 1
    assert result["projects"]["entries"][0]["live_link"] == "https://churn-demo.vercel.app"
    assert result["projects"]["entries"][0]["github_link"] == "https://github.com/priyasharma/churn-predictor"
    assert len(result["certifications"]["entries"]) == 1
    assert result["certifications"]["entries"][0]["issuer"] == "Google"
    print("Alternative headings & Indian contact: PASSED")


def test_international_contact_and_missing_sections():
    resume = """
    John D. Smith | john.d@example.co.uk | +44 20 7946 0958
    London, UK

    TECHNICAL SKILLS
    Go, Kubernetes, Redis
    """
    result = parse_resume(resume)
    assert result["personal_information"]["name"] == "John D. Smith"
    assert result["personal_information"]["phone"] == "+44 20 7946 0958"
    assert result["experience"] == []
    assert result["internships"] == []
    assert result["publications"] == []
    assert result["languages"] == []
    assert result["interests"] == []
    assert "Go" in result["technical_skills"].get("Programming Languages", [])
    print("International contact & missing sections: PASSED")


def test_url_false_positive_filtering():
    resume = """
    JANE DOE
    jane@example.com
    GitHub: https://github.com/janedoe/react-python-docker-aws
    Portfolio: https://janedoe-nextjs.netlify.app

    PROFESSIONAL SUMMARY
    Backend developer working with Go and PostgreSQL.
    """
    skills = extract_technical_skills(resume)
    all_skills = {s for lst in skills.values() for s in lst}
    assert "Go" in all_skills
    assert "PostgreSQL" in all_skills
    assert "React" not in all_skills
    assert "Python" not in all_skills
    assert "Docker" not in all_skills
    assert "AWS" not in all_skills
    assert "Next.js" not in all_skills

    ctx = analyze_context(resume)
    ctx_skills = {m["skill"] for m in ctx["skill_matches"]}
    assert "React" not in ctx_skills
    assert "Python" not in ctx_skills
    print("URL false-positive filtering: PASSED")


def test_character_positions_and_no_duplicates():
    text = Path("test_data/sample_resume.txt").read_text(encoding="utf-8")
    ctx = analyze_context(text)

    for s in ctx["sentences"]:
        assert text[s["start_char"]:s["end_char"]] == s["text"]
        assert len(s["skills"]) == len(set(s["skills"]))

    for m in ctx["skill_matches"]:
        assert text[m["start_char"]:m["end_char"]] == m["matched_text"]

    # Check dictionary has no duplicate skill names across categories.
    seen_skills = {}
    for category, skill_map in SKILLS_DICTIONARY.items():
        for skill_name in skill_map:
            lowered = skill_name.lower()
            assert lowered not in seen_skills, (
                f"Duplicate skill {skill_name!r} in {category!r} and {seen_skills[lowered]!r}"
            )
            seen_skills[lowered] = category
    print("Character positions & deduplication: PASSED")


def test_invalid_and_empty_inputs():
    for bad in ("", "   \n\t ", None, 123):
        try:
            parse_resume(bad)
            raise AssertionError(f"Expected ResumeParsingError for {bad!r}")
        except ResumeParsingError:
            pass
    print("Invalid & empty input handling: PASSED")


def test_real_world_pdf_edge_cases():
    from analytics.resume_scorer import calculate_resume_score

    pdf_like_resume = """
--- Page 1 ---
ALEX RIVERA
alex.rivera@example.com | +91 9876543210 | alexrivera.github.io
EDUCATION
B.Tech. in Computer Science (Cybersecurity)
National Institute of Technology | 2022 - 2026
CGPA: 8.9/10

EXPERIENCE
Software Developer Intern
BrightTech Solutions | Jun 2024 - Aug 2024
- Built REST APIs using Python and FastAPI.

PROJECTS
Network Intrusion Detector
- Built a real-time intrusion detection system using Python and Scikit-learn
to classify network traffic.
GitHub: https://github.com/alexrivera/ids-ml

CERTIFICATIONS
- AWS Cloud Practitioner | Amazon Web Services | 2025
- Google Cybersecurity Certificate | Coursera | 2024

LEADERSHIP AND ACHIEVEMENTS
- Led a 4-member team to win first place in the national hackathon.
- Mentored 30+ junior students in competitive programming.
"""
    result = parse_resume(pdf_like_resume)

    # 1. Cybersecurity specialization must not be misclassified as location.
    assert result["personal_information"]["location"] is None, (
        f"Unexpected location: {result['personal_information']['location']}"
    )
    # 2. Bare github.io portfolio must be detected.
    assert result["personal_information"]["portfolio"] == "alexrivera.github.io"
    # 3. Education field of study preserves specialization.
    assert len(result["education"]["entries"]) == 1
    assert result["education"]["entries"][0]["field_of_study"] == "Computer Science (Cybersecurity)"
    # 4. Two-line experience heading is grouped into 1 internship entry.
    assert len(result["internships"]) == 1
    assert result["internships"][0]["organization"] == "BrightTech Solutions"
    # 5. Wrapped lowercase project line is not treated as a project title.
    assert len(result["projects"]["entries"]) == 1
    assert result["projects"]["entries"][0]["title"] == "Network Intrusion Detector"
    # 6. Bulleted certifications and Leadership & Achievements are extracted.
    assert len(result["certifications"]["entries"]) == 2
    assert len(result["achievements"]["achievement_titles"]) == 2
    assert result["score"]["category_scores"]["achievements"]["earned_score"] == 5

    # 7. Scorer must not award points solely for unparsed *_sections text.
    empty_parsed = {
        "personal_information": {"name": "Test"},
        "education": {"entries": [], "degrees": [], "institutions": [], "academic_years": ["2022-2026"]},
        "work_experience": {"entries": [], "job_titles": [], "companies": [], "experience_sections": ["unparsed"]},
        "projects": {"entries": [], "project_names": [], "project_sections": ["unparsed"]},
        "certifications": {"entries": [], "certification_names": [], "certification_sections": ["unparsed"]},
    }
    score_check = calculate_resume_score(empty_parsed)
    assert score_check["category_scores"]["education"]["earned_score"] == 0
    assert score_check["category_scores"]["work_experience"]["earned_score"] == 0
    assert score_check["category_scores"]["projects"]["earned_score"] == 0
    assert score_check["category_scores"]["certifications"]["earned_score"] == 0

    print("Real-world PDF edge cases: PASSED")


if __name__ == "__main__":
    print("\n========== PHASE 6 REGRESSION TESTS ==========\n")
    test_conventional_resume()
    test_alternative_headings_and_indian_contact()
    test_international_contact_and_missing_sections()
    test_url_false_positive_filtering()
    test_character_positions_and_no_duplicates()
    test_invalid_and_empty_inputs()
    test_real_world_pdf_edge_cases()
    print("\n========== ALL REGRESSION TESTS PASSED ==========")
