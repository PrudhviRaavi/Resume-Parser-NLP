# Resume Parser NLP

**An offline, deterministic, hybrid NLP Resume Intelligence Platform for structured extraction, evidence-backed skill analysis, explainable job matching, fair resume comparison, and shareable PDF/Markdown/JSON reporting.**

[![Live Demo](https://img.shields.io/badge/Live%20Demo-Streamlit%20Cloud-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white)](https://resume-parser-nlp.streamlit.app/)
[![Python 3.13](https://img.shields.io/badge/Python-3.13-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![Streamlit](https://img.shields.io/badge/Streamlit-Dashboard-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white)](https://streamlit.io/)
[![spaCy](https://img.shields.io/badge/spaCy-en__core__web__sm-09A3D5?style=for-the-badge&logo=spacy&logoColor=white)](https://spacy.io/)
[![NLTK](https://img.shields.io/badge/NLTK-Preprocessing-154F3C?style=for-the-badge)](https://www.nltk.org/)
[![PyMuPDF](https://img.shields.io/badge/PyMuPDF-PDF%20Layout-4B8BBE?style=for-the-badge)](https://pymupdf.readthedocs.io/)
[![scikit-learn](https://img.shields.io/badge/scikit--learn-TF--IDF-F7931E?style=for-the-badge&logo=scikit-learn&logoColor=white)](https://scikit-learn.org/)
[![Plotly](https://img.shields.io/badge/Plotly-Visualizations-3F4F75?style=for-the-badge&logo=plotly&logoColor=white)](https://plotly.com/)
[![ReportLab](https://img.shields.io/badge/ReportLab-PDF%20Export-0B5394?style=for-the-badge)](https://www.reportlab.com/)
[![Processing](https://img.shields.io/badge/Processing-100%25%20Local%20%26%20Offline-2EA44F?style=for-the-badge)](#privacy-and-security-design)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg?style=for-the-badge)](LICENSE)

---

## Live Demo & Quick Summary

| Resource | Details |
| :--- | :--- |
| **Live Demo** | **[https://resume-parser-nlp.streamlit.app/](https://resume-parser-nlp.streamlit.app/)** |
| **GitHub Repository** | **[https://github.com/PrudhviRaavi/Resume-Parser-NLP](https://github.com/PrudhviRaavi/Resume-Parser-NLP)** |
| **Supported Formats** | **PDF**, **DOCX** (Streamlit UI) & **TXT** (Python API & benchmark suite) |
| **CI & Deployment** | **GitHub Actions** (`ubuntu-latest` 39-check gate) & **Streamlit Community Cloud** |

**What it does in 30 seconds:** Upload a resume to extract structured profile, skills, education, experience, projects, and certifications using deterministic hybrid NLP (`spaCy` + `NLTK` + rules) — then inspect skill evidence, explainable single/multi-job matching, fair resume comparison, quality scoring, and redacted JSON/Markdown/PDF exports.

---

## 1. Overview

**Resume Parser NLP** is a local-first Python and Streamlit application that parses `.pdf` and `.docx` resumes (plus raw text via Python API) into structured JSON, maps technical skills to supporting project/experience evidence, explains candidate-to-job alignment, compares multiple resumes without using personal identifiers, and exports shareable reports with contact PII redacted by default.

## 2. Problem Statement

Conventional resume parsers either rely on brittle regular expressions that scramble multi-column PDFs and misclassify prose words (such as *"express"* or *"render"*), or send sensitive candidate PII to external cloud LLM APIs that introduce cost, latency, and non-deterministic hallucinations. This platform solves both problems with a **100% local hybrid NLP pipeline** backed by an automated **21-document benchmark and frozen regression gate**.

## 3. Key Features

- **Layout-Aware Document Ingestion**: Block-coordinate two-column PDF reading order (`PyMuPDF`) and body-order DOCX extraction across paragraphs, layout/nested tables, headers/footers, and `w:txbxContent` text boxes (`python-docx`).
- **Optional Local OCR**: Detects image-only/scanned PDFs and supports optional local Tesseract OCR (`modules/ocr_processor.py`) without requiring Tesseract for standard text-based PDFs or DOCX files.
- **Hybrid NLP Extraction**: Extracts personal information, technical skills, education, work experience (with same-company multi-role support), internships, projects, certifications, achievements, publications, languages, interests, and completeness scores.
- **Semantic Skill & Achievement Intelligence**: Categorizes skills into semantic domains, detects ecosystem overlap, distinguishes *listed-only* vs. *demonstrated* skills, and classifies quantified/leadership/research achievements.
- **Explainable Single- & Multi-Job Matching**: Splits mandatory vs. preferred requirements, awards partial credit for related technologies, supports user-adjustable dimension weights, and explains every score.
- **Fair Resume Comparison**: Compares 2+ resumes across 9 evidence-based criteria while excluding personal identifiers (`name`, `email`, `phone`) from scoring.
- **10-Dimension Resume Quality Assessment**: Evaluates completeness, section organization, skill evidence, project/experience descriptions, achievements, certification metadata, date consistency, duplicates, and unsupported claims.
- **Privacy-First Shareable Exports**: Generates JSON, Markdown, and ReportLab PDF reports with personal contact fields redacted by default.

## 4. Technology Stack

| Layer | Technologies |
| :--- | :--- |
| **UI & Visualization** | `Streamlit`, `Plotly`, `Pandas`, `NumPy` |
| **Document Processing** | `PyMuPDF`, `python-docx`, `Pillow`, optional local `Tesseract OCR` |
| **NLP & Matching** | `spaCy` (`en_core_web_sm`), `NLTK`, `scikit-learn` (TF-IDF), curated Python dictionaries, regex/context rules |
| **Reporting & QA** | `ReportLab`, unified `run_tests.py`, `GitHub Actions` CI, `Streamlit Community Cloud` |

## 5. System Architecture

```mermaid
flowchart TB
    Upload["Resume Upload (.pdf / .docx)"] --> Sec["modules/privacy_security.py (Extension, <=10 MB, Magic Bytes)"]
    Sec --> TextExt["modules/document_reader.py (PDF Blocks / DOCX Layout + Optional OCR)"]
    TextExt --> Pre["Text & Section Detection (modules/text_preprocessor.py, section_detector.py)"]
    Pre --> Ctx["Contextual NLP Analysis (modules/nlp/nlp_engine.py + context_analyzer.py)"]
    Ctx --> Ext["Specialized Extractors (Personal Info, Skills, Edu, Exp, Projects, Certs)"]
    Ext --> Data["Structured Resume Data (modules/resume_parser.py: parse_resume)"]
    Data --> Analytics["Resume Analytics (Skill Evidence, Quality, Validation, Intelligence Report)"]
    Analytics --> UI["Streamlit 6-Tab Dashboard (app.py)"]
    UI --> Match["Job Matching & Multi-Job Evaluation (explainable_job_matcher, multi_job_matcher)"]
    UI --> Compare["Fair Resume Comparison (resume_comparison.py)"]
    UI --> Export["Shareable Exports (report_exporter.py: JSON, Markdown, PDF)"]
```

## 6. How the Hybrid NLP Pipeline Works

`parse_resume(text)` in `modules/resume_parser.py` coordinates three complementary layers while preserving original text and exact `(start_char, end_char)` offsets:
1. **Section Detection (`modules/nlp/section_detector.py`)**: Normalizes Unicode headings and maps aliases (e.g., *Academic Background* → `education`) with exact character boundaries.
2. **Contextual Analysis (`modules/nlp/context_analyzer.py`)**: Runs cached `spaCy en_core_web_sm` once (`modules/nlp/nlp_engine.py`), classifies sentences (`professional_summary`, `skill_statement`, `experience_heading`, `date_range`, `responsibility`, `achievement`, `certification_detail`), and builds action–skill–organization relationships.
3. **Domain Extractors (`modules/*_extractor.py`)**: Extract structured entries using curated dictionaries in `data/` and context filters (e.g., `find_ignored_spans` ignores URLs, emails, and certification issuer lines). Missing fields remain `None` or `[]` rather than being guessed.

## 7. Document Ingestion & Layout Extraction

- **PDF (`extract_pdf_text`)**: Inspects PyMuPDF block bounding boxes `(x0, y0, x1, y1)` per page. Two-column layouts are ordered top-banner → left column → right column → bottom-banner instead of interleaving columns horizontally.
- **DOCX (`extract_docx_text`)**: Reads body paragraphs, tables, and `w:txbxContent` floating text boxes in XML body order alongside deduplicated section headers/footers. Multi-line layout tables are read column-by-column; compact data tables preserve `" | "` row formatting.

## 8. Skill Evidence & Contextual Intelligence

- `analytics/skill_analyzer.py` and `analytics/semantic_skill_analyzer.py` cross-reference extracted skills against `contextual_analysis` and section spans to separate **demonstrated** skills (evidenced in `Experience`, `Projects`, or `Internships`) from **listed-only** skills.
- `analytics/achievement_analyzer.py` structures certification metadata (issuer, dates, credential ID, URL) and categorizes achievements across quantified results, competitions, research/publications, and leadership.

## 9. Job Description Matching, Multi-Job Evaluation & Resume Comparison

- **Explainable Job Matching (`analytics/explainable_job_matcher.py`)**: Splits JD requirements into mandatory vs. preferred skills, awards partial credit for semantically related tools (`SKILL_RELATIONSHIPS`), and scores 5 weighted dimensions (`technical_skill_match`: `0.45`, `experience_relevance`: `0.25`, `education_relevance`: `0.10`, `certification_relevance`: `0.10`, `project_evidence`: `0.10`).
- **Multi-Job Matching (`analytics/multi_job_matcher.py`)**: Evaluates one resume against multiple target JDs with user-configurable weights and aggregates cross-job skill gaps.
- **Resume Comparison (`analytics/resume_comparison.py`)**: Compares 2+ resumes across 9 transparent criteria while excluding personal identifiers (`name`, `email`, `phone`) from scoring and distinguishing missing resume text from lack of ability.

## 10. Resume Quality Assessment

`analytics/resume_quality_analyzer.py` evaluates 10 independent dimensions (`completeness`, `section_organization`, `skill_evidence_quality`, `project_description_quality`, `experience_description_quality`, `achievement_evidence`, `certification_completeness`, `date_consistency`, `duplicate_content`, `unsupported_or_ambiguous_claims`) without rewarding length over substance.

## 11. Privacy & Security Design

- **Processing & Retention**: Uploaded documents are processed in memory and are **not** written to a persistent database or sent to external AI APIs. Optional OCR uses ephemeral `TemporaryDirectory` storage deleted after each page.
- **Session-Scoped Cache Isolation**: `app.py` stores extracted text and analytics inside per-user `st.session_state` caches (max 4 entries per bucket, keyed by SHA-256 content digest), and the **Clear Cached Data** button clears only the active user's session data.
- **Public Demo Caution**: Avoid uploading confidential or sensitive personal resumes to the public Streamlit Community Cloud demo; run the app locally for private documents.
- **Default Export Redaction**: Shareable JSON, Markdown, and PDF exports redact `name`, `email`, `phone`, `location`, and `links` by default unless the user explicitly opts in. See [docs/guides/PRIVACY_AND_DATA_HANDLING.md](docs/guides/PRIVACY_AND_DATA_HANDLING.md).

## 12. Streamlit Dashboard Tabs

The local Streamlit application (`app.py`) provides 6 interactive tabs:
1. **Overview & Extracted Data** — Completeness score, validation status, quality assessment breakdown, section coverage chart, and structured section expanders.
2. **Skill Analysis** — Category distribution chart, demonstrated vs. listed-only chart, skill table, and supporting sentence evidence.
3. **Job Description Match** — Single-JD explainable requirement table + chart, and Multi-Job Evaluation (`---` separated JDs).
4. **Resume Comparison** — Upload or paste a second resume for neutral 9-criterion comparison and shared/unique skill diffs.
5. **Improvement Suggestions** — Priority-filtered, evidence-backed recommendations.
6. **Contextual NLP & Export** — Section/entity/relationship metrics and JSON, Markdown, and PDF intelligence report downloads.

## Screenshots

<details open>
<summary>Application Walkthrough (Captured Using Synthetic Resumes)</summary>

| 1. Dashboard & Upload | 2. Overview & Extracted Data |
| :---: | :---: |
| ![Dashboard Upload](docs/images/01_dashboard_upload.png) | ![Resume Overview](docs/images/02_resume_overview.png) |

| 3. Skill Analysis & Charts | 4. Explainable Job Matching |
| :---: | :---: |
| ![Skills Analytics](docs/images/03_skills_analytics.png) | ![Job Matching](docs/images/04_job_matching.png) |

| 5. Evidence-Based Resume Comparison | 6. Contextual NLP & Report Exports |
| :---: | :---: |
| ![Resume Comparison](docs/images/05_resume_comparison.png) | ![Export Reports](docs/images/06_export_reports.png) |

</details>

## 13. Benchmark Results & Regression Gate

Evaluated offline across **21 benchmark documents** (`10` TXT, `5` PDF, `6` DOCX) against manually authored ground truth (`benchmarks/baseline.json` is **frozen** and protected by `benchmarks/regression_gate.py`). *These results reflect the project's 21-document benchmark dataset, not guaranteed accuracy on every real-world resume.*

| Format | Docs | PI Acc | Skills F1 | Edu F1 | Exp F1 | Intern F1 | Proj F1 | Cert F1 | Ach F1 | Sec F1 | Avoid Violations |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **TXT** | 10 | 97.14% | 96.70% | 100.00% | 100.00% | 100.00% | 100.00% | 100.00% | 100.00% | 99.01% | 0 |
| **PDF** | 5 | 97.14% | 95.05% | 100.00% | 100.00% | 100.00% | 100.00% | 100.00% | 100.00% | 100.00% | 0 |
| **DOCX** | 6 | 97.62% | 94.92% | 100.00% | 100.00% | 100.00% | 100.00% | 100.00% | 100.00% | 98.51% | 0 |

- **Cross-Format Parity** (`benchmarks/cross_format_evaluator.py`): `98.65%` average parity (`txt_vs_pdf`: `98.52%`, `txt_vs_docx`: `98.77%`).
- **Benchmark Limitations**: Minor location formatting (`San Francisco, CA` vs `San Francisco`) and skill-alias edge cases remain documented in `benchmarks/results/benchmark_report.md`.

## 14. Project Structure

<details>
<summary>Expand full repository layout</summary>

```text
Resume-Parser-NLP/
├── app.py                                  # Local Streamlit 6-tab dashboard
├── requirements.txt                        # Python dependencies
├── run_tests.py                            # Unified test runner (+ regression gate)
├── .github/workflows/ci.yml                # GitHub Actions CI workflow
├── analytics/
│   ├── achievement_analyzer.py             # Certification & achievement intelligence
│   ├── dashboard_helpers.py                # Analytics orchestration & Plotly charts
│   ├── explainable_job_matcher.py          # Evidence-backed JD matching
│   ├── extraction_validator.py             # Extraction completeness & sanity checks
│   ├── job_matcher.py                      # Base JD skill/experience/TF-IDF matching
│   ├── keyword_matcher.py                  # Core keyword matching helper
│   ├── multi_job_matcher.py                # Multi-JD weighted evaluation
│   ├── report_exporter.py                  # JSON, Markdown & ReportLab PDF export
│   ├── resume_comparison.py                # Neutral multi-resume comparison
│   ├── resume_intelligence_report.py       # 10-section report builder
│   ├── resume_quality_analyzer.py          # 10-dimension quality scoring
│   ├── resume_scorer.py                    # Structural completeness score
│   ├── resume_suggestions.py               # Grounded improvement suggestions
│   ├── semantic_skill_analyzer.py          # Semantic domains & skill overlap
│   └── skill_analyzer.py                   # Listed vs. demonstrated skill mapping
├── benchmarks/
│   ├── baseline.json                       # Frozen regression baseline
│   ├── cross_format_evaluator.py           # TXT vs. PDF/DOCX parity evaluator
│   ├── evaluate_benchmark.py               # 21-doc benchmark evaluator
│   ├── profile_parser.py                   # Multi-iteration latency profiler
│   ├── regression_gate.py                  # Frozen-baseline regression gate
│   ├── documents/ & resumes/ & ground_truth/
│   └── results/                            # Benchmark, cross-format, perf & gate reports
├── data/                                   # Curated offline dictionaries (6 modules)
├── docs/
│   ├── audits/                             # Repository audit & verified commit plan
│   ├── guides/                             # Privacy & data handling guide
│   └── reports/                            # Phase 8, 9 & 10 summary reports
├── modules/
│   ├── document_reader.py                  # PDF & DOCX layout-aware reader
│   ├── ocr_processor.py                    # Optional local Tesseract OCR
│   ├── privacy_security.py                 # Upload validation, sanitization & redaction
│   ├── resume_parser.py                    # Central parse_resume() pipeline
│   ├── text_preprocessor.py                # Text cleaning & NLTK preprocessing
│   ├── *_extractor.py                      # Personal info, skill, edu, exp, project, cert
│   └── nlp/                                # nlp_engine, section_detector, context_analyzer
├── test_data/sample_resume.txt             # Synthetic sample fixture
└── tests/
    ├── unit/                               # 27 unit test suites
    ├── integration/                        # 5 integration, AppTest & E2E suites
    └── regression/                         # 6 benchmark, edge-case & regression suites
```

</details>

## 15. Installation & Local Execution (Windows)

```powershell
# 1. Create and activate a virtual environment
python -m venv venv
.\venv\Scripts\Activate.ps1

# 2. Install Python dependencies
pip install -r requirements.txt

# 3. Download required offline spaCy and NLTK models
python -m spacy download en_core_web_sm
python -c "import nltk; nltk.download('punkt'); nltk.download('punkt_tab'); nltk.download('stopwords'); nltk.download('wordnet'); nltk.download('omw-1.4'); nltk.download('averaged_perceptron_tagger_eng'); nltk.download('averaged_perceptron_tagger')"

# 4. Run the local Streamlit dashboard
streamlit run app.py
```

### Direct Python API Usage

```python
from modules.resume_parser import parse_resume

result = parse_resume(resume_text)
print(result["personal_information"])
print(result["experience"])
print(result["score"]["overall_score"])
```

## 16. Testing & Benchmark Commands

```powershell
# Run all 38 test suites
.\venv\Scripts\python.exe run_tests.py

# Run all 38 test suites + frozen-baseline regression gate
.\venv\Scripts\python.exe run_tests.py --with-regression-gate

# Run 21-document benchmark evaluator
.\venv\Scripts\python.exe -m benchmarks.evaluate_benchmark

# Run regression gate directly
.\venv\Scripts\python.exe benchmarks/regression_gate.py --compare-only

# Run cross-format parity evaluator & performance profiler
.\venv\Scripts\python.exe benchmarks/cross_format_evaluator.py
.\venv\Scripts\python.exe -m benchmarks.profile_parser
```

## 17. Optional OCR Setup & Limitations

- Standard text-based `.pdf` and `.docx` resumes work with **no** OCR installation.
- Scanning image-only PDFs requires a **separately installed local `tesseract` executable** (`winget install UB-Mannheim.TesseractOCR` on Windows, `brew install tesseract` on macOS, or `sudo apt install tesseract-ocr` on Ubuntu/Debian).
- If `tesseract` is not installed, `modules/ocr_processor.py` reports clear setup instructions without breaking normal parsing.

## 18. Export Functionality

Shareable reports can be exported from the **Contextual NLP & Export** tab in **JSON**, **Markdown**, and **PDF** (`ReportLab` with styled tables, page breaks, and `"Page X of Y"` footers). Contact fields (`name`, `email`, `phone`, `location`, `links`) are redacted (`[Redacted]`) by default unless the user checks *"Include personal contact info in exported reports"*.

## 19. Known Limitations & Future Improvements

- **Known Limitations**:
  - Local `tesseract` binary is required for real scanned PDFs.
  - PDF block ordering targets 1- and 2-column layouts; 3+ column or overlapping graphic layouts fall back to default extraction order.
  - `en_core_web_sm` is lightweight and offline-friendly but relies on dictionary/context fallbacks for rare institutions or international names.
  - System Unicode TTF fonts (`Arial` on Windows, `DejaVuSans` on Linux) are registered automatically when available for PDF exports, falling back to `Helvetica` otherwise.
  - Quality and match scores measure deterministic text alignment only—they do **not** predict hiring outcomes or guarantee ATS compatibility.
- **Future Improvements**: Broaden non-software skill/institution dictionaries, register a Unicode TTF font for non-Latin PDF exports, and add optional multi-column (>2) PDF clustering.

## 20. Author & Repository

- **Author**: Prudhvi Raavi
- **GitHub Repository**: [https://github.com/PrudhviRaavi/Resume-Parser-NLP](https://github.com/PrudhviRaavi/Resume-Parser-NLP)
