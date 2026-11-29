
import streamlit as st

from modules.document_reader import DocumentReadError, extract_text
from modules.resume_parser import ResumeParsingError, parse_resume

from analytics.keyword_matcher import KeywordMatchingError, match_job_description
from analytics.resume_scorer import (
    get_resume_score_feedback,
)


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
# CUSTOM CSS
# ==================================================

st.markdown(
    """
    <style>
        .main-title {
            font-size: 2.5rem;
            font-weight: 700;
            margin-bottom: 0.2rem;
        }

        .subtitle {
            color: #9CA3AF;
            font-size: 1rem;
            margin-bottom: 2rem;
        }

        div[data-testid="stMetric"] {
            border: 1px solid rgba(128,128,128,0.2);
            padding: 15px;
            border-radius: 10px;
        }
    </style>
    """,
    unsafe_allow_html=True,
)


# ==================================================
# HEADER
# ==================================================

st.markdown(
    '<div class="main-title">📄 Resume Parser NLP</div>',
    unsafe_allow_html=True,
)

st.markdown(
    """
    <div class="subtitle">
        Extract, analyze, and understand resume information
        using Natural Language Processing.
    </div>
    """,
    unsafe_allow_html=True,
)


# ==================================================
# SIDEBAR
# ==================================================

with st.sidebar:
    st.title("Resume Parser NLP")
    st.divider()

    st.subheader("Navigation")
    st.info("Resume Analysis")

    st.divider()

    st.caption(
        "Built with Python, Streamlit, spaCy and NLTK"
    )


# ==================================================
# RESUME UPLOAD
# ==================================================

st.header("Upload Your Resume")

st.write(
    "Upload your resume in PDF or DOCX format "
    "to extract and analyze its information."
)

uploaded_file = st.file_uploader(
    "Choose your resume",
    type=["pdf", "docx"],
    help="Maximum file size: 10 MB.",
)


# ==================================================
# EXTRACTION HELPER
# ==================================================

def analyze_resume(resume_text):
    """
    Run the hybrid NLP resume parsing pipeline
    and calculate the resume completeness score.
    """
    return parse_resume(resume_text)


# ==================================================
# DISPLAY HELPER
# ==================================================

def display_extracted_data(data):
    """Display extracted information in a readable format."""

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
# PROCESS UPLOADED RESUME
# ==================================================

if uploaded_file is not None:

    file_name = uploaded_file.name
    file_bytes = uploaded_file.getvalue()

    st.divider()

    st.subheader("Uploaded Document")

    col1, col2 = st.columns(2)

    with col1:
        st.metric("File Name", file_name)

    with col2:
        file_size_kb = len(file_bytes) / 1024
        st.metric("File Size", f"{file_size_kb:.2f} KB")

    try:

        with st.spinner("Extracting resume text..."):

            resume_text = extract_text(
                file_name,
                file_bytes,
            )

        st.success(
            "Resume uploaded and text extracted successfully!"
        )

        # Save extracted text.
        st.session_state["resume_text"] = resume_text
        st.session_state["resume_file_name"] = file_name

        # ------------------------------------------
        # EXTRACTION SUMMARY
        # ------------------------------------------

        st.subheader("Extraction Summary")

        word_count = len(resume_text.split())
        character_count = len(resume_text)

        col1, col2, col3 = st.columns(3)

        col1.metric("Words", word_count)
        col2.metric("Characters", character_count)
        col3.metric(
            "File Format",
            file_name.split(".")[-1].upper(),
        )

        # ------------------------------------------
        # EXTRACTED TEXT
        # ------------------------------------------

        with st.expander("View Original Extracted Text"):

            st.text_area(
                "Resume Content",
                value=resume_text,
                height=300,
                disabled=True,
            )

        # ------------------------------------------
        # NLP ANALYSIS
        # ------------------------------------------

        st.divider()

        st.header("Resume Analysis")

        with st.spinner(
            "Analyzing resume using NLP modules..."
        ):

            analysis = analyze_resume(resume_text)

        st.success("Resume analysis completed successfully!")

        # ==========================================
        # RESUME COMPLETENESS SCORE
        # ==========================================

        st.subheader("Resume Completeness Score")

        score_result = analysis["score"]

        overall_score = score_result["overall_score"]

        col1, col2 = st.columns([1, 2])

        with col1:
            st.metric(
                "Overall Score",
                f"{overall_score}/100",
            )

        with col2:
            st.progress(overall_score / 100)

            st.write(
                get_resume_score_feedback(overall_score)
            )

        st.markdown("#### Category Breakdown")

        category_labels = {
            "personal_information": "Personal Information",
            "technical_skills": "Technical Skills",
            "education": "Education",
            "work_experience": "Work Experience",
            "projects": "Projects",
            "certifications": "Certifications",
            "achievements": "Achievements",
        }

        for category, details in score_result[
            "category_scores"
        ].items():

            label = category_labels.get(
                category,
                category.replace("_", " ").title(),
            )

            status = (
                "Present"
                if details["present"]
                else "Missing"
            )

            st.write(
                f"**{label}** — "
                f"{details['earned_score']}/{details['weight']} "
                f"points — {status}"
            )

            st.progress(
                details["earned_score"] / details["weight"]
            )

        # ==========================================
        # PERSONAL INFORMATION
        # ==========================================

        st.divider()

        st.header("Extracted Information")

        with st.expander(
            "👤 Personal Information",
            expanded=True,
        ):

            display_extracted_data(
                analysis["personal_information"]
            )

        # ==========================================
        # TECHNICAL SKILLS
        # ==========================================

        with st.expander(
            "💻 Technical Skills",
            expanded=True,
        ):

            skills = analysis["technical_skills"]

            if skills:

                total_skills = sum(
                    len(skill_list)
                    for skill_list in skills.values()
                )

                st.metric(
                    "Total Technical Skills",
                    total_skills,
                )

                for category, skill_list in skills.items():

                    st.markdown(
                        f"**{category} ({len(skill_list)})**"
                    )

                    st.write(
                        " · ".join(skill_list)
                    )

            else:
                st.info("No technical skills detected.")

        # ==========================================
        # EDUCATION
        # ==========================================

        with st.expander("🎓 Education"):

            display_extracted_data(
                analysis["education"]
            )

        # ==========================================
        # WORK EXPERIENCE
        # ==========================================

        with st.expander("💼 Work Experience"):

            display_extracted_data(
                analysis["work_experience"]
            )

        # ==========================================
        # PROJECTS
        # ==========================================

        with st.expander("🚀 Projects"):

            display_extracted_data(
                analysis["projects"]
            )

        # ==========================================
        # CERTIFICATIONS
        # ==========================================

        with st.expander("🏆 Certifications"):

            display_extracted_data(
                analysis["certifications"]
            )

        # ==========================================
        # ACHIEVEMENTS
        # ==========================================

        with st.expander("🌟 Achievements"):

            display_extracted_data(
                analysis["achievements"]
            )

        # ==========================================
        # SUMMARY, PUBLICATIONS, LANGUAGES & INTERESTS
        # ==========================================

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

        # ==========================================
        # CONTEXTUAL NLP ANALYSIS
        # ==========================================

        with st.expander("🧠 Contextual NLP Analysis & Evidence"):
            sections = analysis.get("sections", [])
            sentences = analysis.get("contextual_analysis", {}).get("sentences", [])
            entities = analysis.get("named_entities", [])
            relationships = analysis.get("relationships", [])

            c1, c2, c3, c4 = st.columns(4)
            c1.metric("Detected Sections", len(sections))
            c2.metric("Analyzed Sentences", len(sentences))
            c3.metric("Named Entities", len(entities))
            c4.metric("Action-Skill Links", len(relationships))

            if relationships:
                st.markdown("**Evidence-Based Action-Skill Relationships**")
                st.json(relationships)

            if sentences:
                st.markdown("**Sentence Classifications (Preview)**")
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
                st.markdown("**Interpreted Named Entities**")
                st.json(entities)

        # ==========================================
        # JOB DESCRIPTION KEYWORD MATCHER
        # ==========================================

        st.divider()
        st.header("Job Description Keyword Match")
        job_description = st.text_area(
            "Paste a target job description to compare technical skills",
            height=140,
            placeholder="e.g., Looking for a Python developer with FastAPI, React, Docker, and PostgreSQL...",
        )
        if job_description.strip():
            try:
                match_result = match_job_description(resume_text, job_description)
                m1, m2, m3 = st.columns(3)
                m1.metric("Match Score", f"{match_result['match_percentage']}%")
                m2.metric("Matched Skills", match_result["matched_count"])
                m3.metric("Missing Skills", match_result["missing_count"])
                st.info(match_result["feedback"])
                if match_result["matched_skills"]:
                    st.markdown("**Matched:** " + " · ".join(match_result["matched_skills"]))
                if match_result["missing_skills"]:
                    st.markdown("**Missing:** " + " · ".join(match_result["missing_skills"]))
            except KeywordMatchingError as km_error:
                st.warning(str(km_error))

    except DocumentReadError as error:

        st.error(
            f"Document processing error: {error}"
        )

    except ResumeParsingError as error:

        st.error(
            f"Resume parsing error: {error}"
        )

    except Exception as error:

        st.error(
            f"An unexpected error occurred: {error}"
        )

else:

    st.info(
        "Please upload a PDF or DOCX resume to get started."
    )


# ==================================================
# FOOTER
# ==================================================

st.divider()

st.caption(
    "Resume Parser NLP | Python • Streamlit • spaCy • NLTK"
)
