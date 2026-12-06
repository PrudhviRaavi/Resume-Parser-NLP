# Resume-Parser-NLP Benchmark Evaluation Report (Phase 8.3)

- **Total Documents Evaluated**: 21 (TXT: 10, PDF: 5, DOCX: 6)

## Aggregate Metrics by Format

| Format | Docs | Avg ms | PI Acc | Skills F1 | Edu F1 | Exp F1 | Intern F1 | Proj F1 | Cert F1 | Ach F1 | Sec F1 | Avoid Violations |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| TXT | 10 | 340.9 | 97.14% | 96.70% | 100.00% | 100.00% | 100.00% | 100.00% | 100.00% | 100.00% | 99.01% | 0 |
| PDF | 5 | 275.73 | 97.14% | 95.05% | 100.00% | 100.00% | 100.00% | 100.00% | 100.00% | 100.00% | 100.00% | 0 |
| DOCX | 6 | 249.83 | 97.62% | 94.92% | 100.00% | 100.00% | 100.00% | 100.00% | 100.00% | 100.00% | 98.51% | 0 |

## Per-Document Results & Mismatches

### BM-01 (TXT) — `benchmarks\resumes\01_fresher_standard.txt` (1351.91 ms, 1 mismatch(es))
- PI Acc: 100.00% | Skills F1: 96.30% | Edu F1: 100.00% | Exp F1: 100.00% | Proj F1: 100.00% | Cert F1: 100.00% | Ach F1: 100.00% | Sec F1: 100.00%
  - [technical_skills.false_positives] (false_positive): expected `[]` vs actual `['AWS']`

### BM-01 (PDF) — `benchmarks\documents\pdf\01_fresher_standard.pdf` (523.0 ms, 1 mismatch(es))
- PI Acc: 100.00% | Skills F1: 96.30% | Edu F1: 100.00% | Exp F1: 100.00% | Proj F1: 100.00% | Cert F1: 100.00% | Ach F1: 100.00% | Sec F1: 100.00%
  - [technical_skills.false_positives] (false_positive): expected `[]` vs actual `['AWS']`

### BM-01 (DOCX) — `benchmarks\documents\docx\01_fresher_standard.docx` (332.97 ms, 1 mismatch(es))
- PI Acc: 100.00% | Skills F1: 96.30% | Edu F1: 100.00% | Exp F1: 100.00% | Proj F1: 100.00% | Cert F1: 100.00% | Ach F1: 100.00% | Sec F1: 100.00%
  - [technical_skills.false_positives] (false_positive): expected `[]` vs actual `['AWS']`

### BM-02 (TXT) — `benchmarks\resumes\02_experienced_multi_role.txt` (275.09 ms, 1 mismatch(es))
- PI Acc: 85.71% | Skills F1: 100.00% | Edu F1: 100.00% | Exp F1: 100.00% | Proj F1: 100.00% | Cert F1: 100.00% | Ach F1: 100.00% | Sec F1: 100.00%
  - [personal_information.location] (mismatch): expected `San Francisco, CA` vs actual `San Francisco`

### BM-02 (PDF) — `benchmarks\documents\pdf\02_experienced_multi_role.pdf` (208.36 ms, 1 mismatch(es))
- PI Acc: 85.71% | Skills F1: 100.00% | Edu F1: 100.00% | Exp F1: 100.00% | Proj F1: 100.00% | Cert F1: 100.00% | Ach F1: 100.00% | Sec F1: 100.00%
  - [personal_information.location] (mismatch): expected `San Francisco, CA` vs actual `San Francisco`

### BM-02 (DOCX) — `benchmarks\documents\docx\02_experienced_multi_role.docx` (258.82 ms, 1 mismatch(es))
- PI Acc: 85.71% | Skills F1: 100.00% | Edu F1: 100.00% | Exp F1: 100.00% | Proj F1: 100.00% | Cert F1: 100.00% | Ach F1: 100.00% | Sec F1: 100.00%
  - [personal_information.location] (mismatch): expected `San Francisco, CA` vs actual `San Francisco`

### BM-03 (TXT) — `benchmarks\resumes\03_same_company_promotions.txt` (288.11 ms, 1 mismatch(es))
- PI Acc: 85.71% | Skills F1: 100.00% | Edu F1: 100.00% | Exp F1: 100.00% | Proj F1: 100.00% | Cert F1: 100.00% | Ach F1: 100.00% | Sec F1: 100.00%
  - [personal_information.location] (mismatch): expected `Seattle, WA` vs actual `Seattle`

### BM-04 (TXT) — `benchmarks\resumes\04_unusual_headings.txt` (171.94 ms, 2 mismatch(es))
- PI Acc: 100.00% | Skills F1: 94.12% | Edu F1: 100.00% | Exp F1: 100.00% | Proj F1: 100.00% | Cert F1: 100.00% | Ach F1: 100.00% | Sec F1: 92.31%
  - [technical_skills.false_negatives] (missed): expected `['Data Science']` vs actual `[]`
  - [sections.missed_expected] (missed): expected `['skills']` vs actual `[]`

### BM-04 (DOCX) — `benchmarks\documents\docx\04_unusual_headings.docx` (144.28 ms, 2 mismatch(es))
- PI Acc: 100.00% | Skills F1: 94.12% | Edu F1: 100.00% | Exp F1: 100.00% | Proj F1: 100.00% | Cert F1: 100.00% | Ach F1: 100.00% | Sec F1: 92.31%
  - [technical_skills.false_negatives] (missed): expected `['Data Science']` vs actual `[]`
  - [sections.missed_expected] (missed): expected `['skills']` vs actual `[]`

### BM-05 (TXT) — `benchmarks\resumes\05_international_eu_uk.txt` (145.84 ms, 1 mismatch(es))
- PI Acc: 100.00% | Skills F1: 88.89% | Edu F1: 100.00% | Exp F1: 100.00% | Proj F1: 100.00% | Cert F1: 100.00% | Ach F1: 100.00% | Sec F1: 100.00%
  - [technical_skills.false_positives] (false_positive): expected `[]` vs actual `['Artificial Intelligence', 'Machine Learning']`

### BM-05 (PDF) — `benchmarks\documents\pdf\05_international_eu_uk.pdf` (188.84 ms, 1 mismatch(es))
- PI Acc: 100.00% | Skills F1: 88.89% | Edu F1: 100.00% | Exp F1: 100.00% | Proj F1: 100.00% | Cert F1: 100.00% | Ach F1: 100.00% | Sec F1: 100.00%
  - [technical_skills.false_positives] (false_positive): expected `[]` vs actual `['Artificial Intelligence', 'Machine Learning']`

### BM-05 (DOCX) — `benchmarks\documents\docx\05_international_eu_uk.docx` (162.63 ms, 1 mismatch(es))
- PI Acc: 100.00% | Skills F1: 88.89% | Edu F1: 100.00% | Exp F1: 100.00% | Proj F1: 100.00% | Cert F1: 100.00% | Ach F1: 100.00% | Sec F1: 100.00%
  - [technical_skills.false_positives] (false_positive): expected `[]` vs actual `['Artificial Intelligence', 'Machine Learning']`

### BM-06 (TXT) — `benchmarks\resumes\06_incomplete_missing_sections.txt` (56.69 ms, 0 mismatch(es))
- PI Acc: 100.00% | Skills F1: 100.00% | Edu F1: 100.00% | Exp F1: 100.00% | Proj F1: 100.00% | Cert F1: 100.00% | Ach F1: 100.00% | Sec F1: 100.00%

### BM-07 (TXT) — `benchmarks\resumes\07_cybersecurity_specialist.txt` (252.83 ms, 0 mismatch(es))
- PI Acc: 100.00% | Skills F1: 100.00% | Edu F1: 100.00% | Exp F1: 100.00% | Proj F1: 100.00% | Cert F1: 100.00% | Ach F1: 100.00% | Sec F1: 100.00%

### BM-07 (PDF) — `benchmarks\documents\pdf\07_cybersecurity_specialist.pdf` (201.22 ms, 0 mismatch(es))
- PI Acc: 100.00% | Skills F1: 100.00% | Edu F1: 100.00% | Exp F1: 100.00% | Proj F1: 100.00% | Cert F1: 100.00% | Ach F1: 100.00% | Sec F1: 100.00%

### BM-07 (DOCX) — `benchmarks\documents\docx\07_cybersecurity_specialist.docx` (252.65 ms, 0 mismatch(es))
- PI Acc: 100.00% | Skills F1: 100.00% | Edu F1: 100.00% | Exp F1: 100.00% | Proj F1: 100.00% | Cert F1: 100.00% | Ach F1: 100.00% | Sec F1: 100.00%

### BM-08 (TXT) — `benchmarks\resumes\08_data_science_analyst.txt` (206.24 ms, 0 mismatch(es))
- PI Acc: 100.00% | Skills F1: 100.00% | Edu F1: 100.00% | Exp F1: 100.00% | Proj F1: 100.00% | Cert F1: 100.00% | Ach F1: 100.00% | Sec F1: 100.00%

### BM-09 (TXT) — `benchmarks\resumes\09_devops_cloud_engineer.txt` (366.06 ms, 0 mismatch(es))
- PI Acc: 100.00% | Skills F1: 100.00% | Edu F1: 100.00% | Exp F1: 100.00% | Proj F1: 100.00% | Cert F1: 100.00% | Ach F1: 100.00% | Sec F1: 100.00%

### BM-10 (TXT) — `benchmarks\resumes\10_dense_projects_certs_awards.txt` (294.24 ms, 2 mismatch(es))
- PI Acc: 100.00% | Skills F1: 91.67% | Edu F1: 100.00% | Exp F1: 100.00% | Proj F1: 100.00% | Cert F1: 100.00% | Ach F1: 100.00% | Sec F1: 100.00%
  - [education.score] (mismatch): expected `94%` vs actual `94`
  - [technical_skills.false_positives] (false_positive): expected `[]` vs actual `['GitHub', 'Kubernetes']`

### BM-10 (PDF) — `benchmarks\documents\pdf\10_dense_projects_certs_awards.pdf` (257.23 ms, 2 mismatch(es))
- PI Acc: 100.00% | Skills F1: 91.67% | Edu F1: 100.00% | Exp F1: 100.00% | Proj F1: 100.00% | Cert F1: 100.00% | Ach F1: 100.00% | Sec F1: 100.00%
  - [education.score] (mismatch): expected `94%` vs actual `94`
  - [technical_skills.false_positives] (false_positive): expected `[]` vs actual `['GitHub', 'Kubernetes']`

### BM-10 (DOCX) — `benchmarks\documents\docx\10_dense_projects_certs_awards.docx` (347.6 ms, 2 mismatch(es))
- PI Acc: 100.00% | Skills F1: 91.67% | Edu F1: 100.00% | Exp F1: 100.00% | Proj F1: 100.00% | Cert F1: 100.00% | Ach F1: 100.00% | Sec F1: 100.00%
  - [education.score] (mismatch): expected `94%` vs actual `94`
  - [technical_skills.false_positives] (false_positive): expected `[]` vs actual `['GitHub', 'Kubernetes']`
