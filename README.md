# Resume Parser NLP

An offline, hybrid Natural Language Processing (NLP) Resume Intelligence Platform and Streamlit dashboard built with Python, spaCy (`en_core_web_sm`), NLTK, regular expressions, PyMuPDF, `python-docx`, scikit-learn, Plotly, and ReportLab.

## Key Capabilities

- **Document Layout Extraction (`modules/document_reader.py`)**: Extracts text from `.pdf` (single- and two-column block-coordinate reading order) and `.docx` (paragraphs, multi-column layout tables, nested tables, headers/footers, and `w:txbxContent` text boxes).
- **Optional Local OCR (`modules/ocr_processor.py`)**: Detects scanned/image-only PDFs and supports optional local Tesseract OCR (never cloud APIs). Standard text-based PDF/DOCX parsing does not require Tesseract.
- **Hybrid NLP Parsing (`modules/resume_parser.py`)**: Extracts personal info, technical skills, education, work experience, internships, projects, certifications, achievements, publications, languages, interests, and section/sentence context.
- **Resume Intelligence (`analytics/`)**:
  - Semantic skill analysis (`semantic_skill_analyzer.py`) and certification/achievement intelligence (`achievement_analyzer.py`).
  - Explainable single-job (`explainable_job_matcher.py`) and multi-job (`multi_job_matcher.py`) matching with user-adjustable weights.
  - Neutral, evidence-based resume comparison (`resume_comparison.py`) excluding personal identifiers from scoring.
  - 10-dimension resume quality assessment (`resume_quality_analyzer.py`) and intelligence report generation (`resume_intelligence_report.py`).
- **Shareable Report Exports (`analytics/report_exporter.py`)**: Exports JSON, Markdown, and ReportLab PDF reports with personal contact information redacted by default.
- **Privacy & Security (`modules/privacy_security.py`)**: 100% local/offline processing, magic-byte file verification, 10 MB upload limit, filename sanitization, SHA-256 content-keyed cache isolation, and user cache-clear controls (see [docs/PRIVACY_AND_DATA_HANDLING.md](docs/PRIVACY_AND_DATA_HANDLING.md)).

## Hybrid NLP Architecture (Phase 6)

The parser combines three complementary layers while preserving original resume text and exact character offsets:

1. **Shared NLP Engine (`modules/nlp/nlp_engine.py`)**
   - Cached `en_core_web_sm` spaCy pipeline for tokenization, lemmatization, POS tagging, sentence segmentation, and named entity recognition.
2. **Resume Section Detector (`modules/nlp/section_detector.py`)**
   - Normalizes headings and maps variations (e.g., *Academic Background*, *Employment History*, *Selected Technical Work*, *Credentials*) to standardized section categories with exact character boundaries.
3. **Contextual Sentence & Entity Analyzer (`modules/nlp/context_analyzer.py`)**
   - Line-aware sentence classification (`professional_summary`, `skill_statement`, `experience_heading`, `date_range`, `responsibility`, `achievement`, `project_title`, `project_description`, `technology_statement`, `project_link`, `education_detail`, `certification_detail`).
   - Contextual skill matching with URL/email false-positive filtering and duplicate prevention.
   - Evidence-based entity interpretation (resolving spaCy misclassifications against known skills/locations) and action–skill–organization relationship extraction.
4. **Domain Extractors & Central Pipeline (`modules/resume_parser.py`)**
   - `parse_resume(text)` integrates personal info (name, email, Indian/international phone, LinkedIn, GitHub, portfolio, location), technical skills, education entries, work experience & internship entries, projects, certifications, achievements, publications, languages, interests, contextual analysis, and completeness scoring.

## Project Structure

```text
Resume-Parser-NLP/
├── app.py                              # Streamlit dashboard
├── requirements.txt                    # Python dependencies
├── analytics/
│   ├── keyword_matcher.py              # Job description skill matching
│   └── resume_scorer.py                # Resume completeness scoring
├── data/
│   ├── certification_dictionary.py
│   ├── education_dictionary.py
│   ├── experience_dictionary.py
│   ├── project_dictionary.py
│   ├── section_dictionary.py
│   └── skills_dictionary.py
├── modules/
│   ├── document_reader.py              # PDF (PyMuPDF) & DOCX reader
│   ├── text_preprocessor.py            # Cleaning & NLTK preprocessing
│   ├── personal_info_extractor.py
│   ├── skill_extractor.py
│   ├── education_extractor.py
│   ├── experience_extractor.py
│   ├── project_extractor.py
│   ├── certification_extractor.py
│   ├── resume_parser.py                # Central hybrid NLP pipeline
│   └── nlp/
│       ├── nlp_engine.py
│       ├── section_detector.py
│       └── context_analyzer.py
└── test_*.py                           # Unit & regression test suites
```

## Installation

```bash
# 1. Create and activate a virtual environment
python -m venv venv
# Windows PowerShell:
.\venv\Scripts\Activate.ps1
# macOS/Linux:
source venv/bin/activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Download required spaCy and NLTK models
python -m spacy download en_core_web_sm
python -c "import nltk; nltk.download('punkt'); nltk.download('punkt_tab'); nltk.download('stopwords'); nltk.download('wordnet')"
```

## Usage

### Run the Streamlit Dashboard

```bash
streamlit run app.py
```

Upload a `.pdf` or `.docx` resume (up to 10 MB) to view extracted structured data, completeness score breakdown, contextual NLP analysis, and optional job description keyword matching.

### Use the Python Pipeline Directly

```python
from modules.resume_parser import parse_resume

result = parse_resume(resume_text)
print(result["personal_information"])
print(result["experience"])
print(result["score"]["overall_score"])
```

## Testing

Run all unit, integration, edge-case, and benchmark tests with one command (requires Python 3.10+, verified on Python 3.13):

```bash
python run_tests.py
```

Run all tests plus the automated benchmark regression gate:

```bash
python run_tests.py --with-regression-gate
```

### Benchmark, Profiling & Cross-Format Tools

```bash
# Run offline benchmark evaluator (TXT, PDF, DOCX)
python -m benchmarks.evaluate_benchmark

# Run regression gate against frozen Phase 8.4.4 baseline
python benchmarks/regression_gate.py
python benchmarks/regression_gate.py --compare-only

# Run multi-iteration parser performance profiler
python benchmarks/profile_parser.py

# Run cross-format consistency evaluator (TXT vs PDF & DOCX)
python benchmarks/cross_format_evaluator.py
```

## Limitations & Honest Scope

- **Optional Local OCR**: Image-only/scanned PDFs require a locally installed `tesseract` executable (`winget install UB-Mannheim.TesseractOCR` / `brew install tesseract` / `sudo apt install tesseract-ocr`). If Tesseract is not installed, standard text-based PDFs and DOCX files continue to work normally.
- **Complex Multi-Column PDFs**: Two-column PDFs are ordered using PyMuPDF block coordinates; 3+ column or heavily overlapping graphic layouts may fall back to default extraction order.
- **Small spaCy Model**: `en_core_web_sm` is fast and offline-friendly but can misclassify uncommon organization or person names when context is minimal.
- **PDF Unicode Fonts**: ReportLab's built-in Helvetica font family supports Latin-1 characters cleanly; non-Latin scripts in PDF exports require registering an external TTF font.
- **No Predictive Claims**: Quality and job-match scores measure deterministic evidence alignment in extracted text; they do not predict hiring outcomes or guarantee ATS compatibility.
