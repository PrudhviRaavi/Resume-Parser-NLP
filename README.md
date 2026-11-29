# Resume Parser NLP

An offline, hybrid Natural Language Processing (NLP) Resume Parser and Streamlit analytics dashboard built with Python, spaCy (`en_core_web_sm`), NLTK, regular expressions, PyMuPDF, and `python-docx`.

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

Run all unit and regression tests:

```bash
python test_nlp_engine.py
python test_section_detector.py
python test_context_analyzer.py
python test_personal_info_extractor.py
python test_skill_extractor.py
python test_education_extractor.py
python test_experience_extractor.py
python test_project_extractor.py
python test_certification_extractor.py
python test_document_reader.py
python test_text_preprocessor.py
python test_keyword_matcher.py
python test_resume_scorer.py
python test_real_resume.py
python test_phase6_regression.py
```

## Limitations & Future Improvements

- **Scanned PDFs**: Image-only/scanned PDFs without selectable text are rejected; OCR support (e.g., Tesseract) can be added in `document_reader.py`.
- **Small spaCy Model**: `en_core_web_sm` is fast and offline-friendly but can misclassify uncommon organization or person names when context is minimal.
- **Multi-column PDF Layouts**: Complex two-column PDF layouts may interleave lines depending on PyMuPDF text block ordering.
- **Custom Skill Taxonomies**: Adding domain-specific dictionaries (e.g., finance, healthcare) can broaden non-software resume coverage.
