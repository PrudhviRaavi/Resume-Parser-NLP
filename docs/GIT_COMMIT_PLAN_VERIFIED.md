# Verified Git Commit Plan (Phase 10.12)

## 1. Audit Summary
- Audited `git status --short`, `git diff --name-only`, `git ls-files --others --exclude-standard`, and Section 14 of `docs/PHASE_10_11_FINAL_REVIEW.md`.
- **Duplicate / Missing File Findings**:
  - **No duplicate files** across the six commit groups.
  - **Critical Exclusion Fix**: `docs/PHASE_10_11_FINAL_REVIEW.md` previously listed `benchmarks/baseline.json` in Group 1. Per Phase 10.12 Rule 3, `benchmarks/baseline.json` MUST be excluded alongside `inspect_context.py` and `benchmarks/ground_truth/*`.
  - **New Planning Doc**: Added `docs/GIT_COMMIT_PLAN_VERIFIED.md` to Group 6.
  - **Commit Ordering Risk**: `app.py` (Group 5) imports `modules/privacy_security.py` (Group 6). To keep every intermediate commit import-clean, either commit Group 6's `modules/privacy_security.py` before Group 5, or stage/commit Group 6 before Group 5 (splitting `README.md` / docs if desired).

---

## 2. Excluded Files (Never Stage or Commit)

| File | Reason for Exclusion |
| :--- | :--- |
| `inspect_context.py` | Personal/diagnostic script; must remain untouched and untracked. |
| `benchmarks/baseline.json` | Frozen benchmark baseline; excluded per Phase 10.12 Rule 3 (note: `test_regression_gate.py` / `benchmarks/regression_gate.py` reference it locally). |
| `benchmarks/ground_truth/*` | Protected ground-truth annotations (none modified or untracked). |

---

## 3. Six Verified Commit Groups

### Group 1 — Phase 8.5–8.10 Benchmark, Regression, Edge-Case & CI Infrastructure (23 files)
- **Files**:
  - `modules/experience_extractor.py`
  - `modules/nlp/context_analyzer.py`
  - `modules/nlp/section_detector.py`
  - `modules/skill_extractor.py`
  - `benchmarks/README.md`
  - `benchmarks/cross_format_evaluator.py`
  - `benchmarks/edge_cases/edge_cases.json`
  - `benchmarks/profile_parser.py`
  - `benchmarks/regression_gate.py`
  - `benchmarks/results/benchmark_report.md`
  - `benchmarks/results/benchmark_results.json`
  - `benchmarks/results/cross_format_report.json`
  - `benchmarks/results/cross_format_report.md`
  - `benchmarks/results/performance_report.json`
  - `benchmarks/results/performance_report.md`
  - `benchmarks/results/regression_report.json`
  - `benchmarks/results/regression_report.md`
  - `run_tests.py`
  - `.github/workflows/ci.yml`
  - `test_regression_gate.py`
  - `test_edge_cases.py`
  - `test_cross_format_consistency.py`
  - `docs/PHASE_8_FINAL_REPORT.md`
- **Suggested Commit Message**: `feat(benchmarks): add regression gate, profiler, cross-format, edge-case suites, and CI workflow`
- **Staging & Verification Commands (Do Not Execute Here)**:
```powershell
git add modules/experience_extractor.py modules/nlp/context_analyzer.py modules/nlp/section_detector.py modules/skill_extractor.py benchmarks/README.md benchmarks/cross_format_evaluator.py benchmarks/edge_cases/edge_cases.json benchmarks/profile_parser.py benchmarks/regression_gate.py benchmarks/results/benchmark_report.md benchmarks/results/benchmark_results.json benchmarks/results/cross_format_report.json benchmarks/results/cross_format_report.md benchmarks/results/performance_report.json benchmarks/results/performance_report.md benchmarks/results/regression_report.json benchmarks/results/regression_report.md run_tests.py .github/workflows/ci.yml test_regression_gate.py test_edge_cases.py test_cross_format_consistency.py docs/PHASE_8_FINAL_REPORT.md
git diff --cached --stat
git diff --cached --check
```

---

### Group 2 — Phase 9 Advanced Resume Intelligence (12 files)
- **Files**:
  - `analytics/semantic_skill_analyzer.py`
  - `analytics/achievement_analyzer.py`
  - `analytics/explainable_job_matcher.py`
  - `analytics/resume_quality_analyzer.py`
  - `analytics/resume_intelligence_report.py`
  - `analytics/dashboard_helpers.py`
  - `test_semantic_skill_analyzer.py`
  - `test_achievement_analyzer.py`
  - `test_explainable_job_matcher.py`
  - `test_resume_quality_analyzer.py`
  - `test_resume_intelligence_report.py`
  - `docs/PHASE_9_FINAL_REPORT.md`
- **Suggested Commit Message**: `feat(analytics): add Phase 9 semantic skill, achievement, explainable match, quality, and report engines`
- **Staging & Verification Commands**:
```powershell
git add analytics/semantic_skill_analyzer.py analytics/achievement_analyzer.py analytics/explainable_job_matcher.py analytics/resume_quality_analyzer.py analytics/resume_intelligence_report.py analytics/dashboard_helpers.py test_semantic_skill_analyzer.py test_achievement_analyzer.py test_explainable_job_matcher.py test_resume_quality_analyzer.py test_resume_intelligence_report.py docs/PHASE_9_FINAL_REPORT.md
git diff --cached --stat
git diff --cached --check
```

---

### Group 3 — Phase 10.1–10.2 Document Layout & Optional Local OCR (4 files)
- **Files**:
  - `modules/document_reader.py`
  - `modules/ocr_processor.py`
  - `test_advanced_document_layout.py`
  - `test_ocr_processor.py`
- **Suggested Commit Message**: `feat(ingestion): add multi-column PDF/DOCX layout extraction and optional local OCR support`
- **Staging & Verification Commands**:
```powershell
git add modules/document_reader.py modules/ocr_processor.py test_advanced_document_layout.py test_ocr_processor.py
git diff --cached --stat
git diff --cached --check
```

---

### Group 4 — Phase 10.3–10.4 Resume Comparison & Multi-Job Matching (4 files)
- **Files**:
  - `analytics/resume_comparison.py`
  - `analytics/multi_job_matcher.py`
  - `test_resume_comparison.py`
  - `test_multi_job_matcher.py`
- **Suggested Commit Message**: `feat(analytics): add neutral resume comparison and weighted multi-job matching engines`
- **Staging & Verification Commands**:
```powershell
git add analytics/resume_comparison.py analytics/multi_job_matcher.py test_resume_comparison.py test_multi_job_matcher.py
git diff --cached --stat
git diff --cached --check
```

---

### Group 5 — Phase 10.5–10.6 Dashboard & Report Exports (5 files)
- **Files**:
  - `app.py`
  - `analytics/report_exporter.py`
  - `requirements.txt`
  - `test_dashboard_integration.py`
  - `test_report_exporter.py`
- **Suggested Commit Message**: `feat(dashboard): integrate comparison, multi-job matching, privacy controls, and JSON/MD/PDF exports`
- **Staging & Verification Commands** *(note: commit Group 6's `modules/privacy_security.py` first if running tests at every intermediate commit)*:
```powershell
git add app.py analytics/report_exporter.py requirements.txt test_dashboard_integration.py test_report_exporter.py
git diff --cached --stat
git diff --cached --check
```

---

### Group 6 — Phase 10.7–10.12 Privacy, Reliability, E2E Workflows & Documentation (10 files)
- **Files**:
  - `modules/privacy_security.py`
  - `test_privacy_security.py`
  - `test_application_reliability.py`
  - `test_e2e_workflows.py`
  - `README.md`
  - `docs/PRIVACY_AND_DATA_HANDLING.md`
  - `docs/PHASE_10_FINAL_REPORT.md`
  - `docs/PHASE_10_11_AUDIT.md`
  - `docs/PHASE_10_11_FINAL_REVIEW.md`
  - `docs/GIT_COMMIT_PLAN_VERIFIED.md`
- **Suggested Commit Message**: `feat(security,docs): add upload privacy validation, reliability/E2E tests, and Phase 10 documentation`
- **Staging & Verification Commands**:
```powershell
git add modules/privacy_security.py test_privacy_security.py test_application_reliability.py test_e2e_workflows.py README.md docs/PRIVACY_AND_DATA_HANDLING.md docs/PHASE_10_FINAL_REPORT.md docs/PHASE_10_11_AUDIT.md docs/PHASE_10_11_FINAL_REVIEW.md docs/GIT_COMMIT_PLAN_VERIFIED.md
git diff --cached --stat
git diff --cached --check
```

---

## 4. Remaining Risks
1. **Cross-Group Import Order**: `app.py` (Group 5) imports `modules/privacy_security.py` (Group 6). Commit `modules/privacy_security.py` (or Group 6) before Group 5 if CI/tests run on every intermediate commit.
2. **Baseline Reference in CI**: Because `benchmarks/baseline.json` is excluded from commits here, ensure `benchmarks/baseline.json` is already present in the target branch or handled separately before pushing `.github/workflows/ci.yml` (`--with-regression-gate`), otherwise CI would fail on a missing `baseline.json` unless `--compare-only` / baseline is already committed.
3. **CRLF Line-Ending Warnings**: Git reported LF-to-CRLF warnings on 5 modified files (`README.md`, `analytics/dashboard_helpers.py`, `app.py`, `benchmarks/README.md`, `test_dashboard_integration.py`); harmless on Windows, verified clean by `git diff --check`.
