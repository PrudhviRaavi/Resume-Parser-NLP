# Resume-Parser-NLP Benchmark Evaluation Report (Phase 8.3)

- **Total Documents Evaluated**: 21 (TXT: 10, PDF: 5, DOCX: 6)

## Aggregate Metrics by Format

| Format | Docs | Avg ms | PI Acc | Skills F1 | Edu F1 | Exp F1 | Intern F1 | Proj F1 | Cert F1 | Ach F1 | Sec F1 | Avoid Violations |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| TXT | 10 | 234.38 | 97.14% | 96.70% | 100.00% | 100.00% | 100.00% | 100.00% | 100.00% | 100.00% | 99.01% | 0 |
| PDF | 5 | 191.09 | 97.14% | 95.05% | 100.00% | 100.00% | 100.00% | 100.00% | 83.33% | 100.00% | 100.00% | 0 |
| DOCX | 6 | 192.09 | 97.62% | 94.92% | 100.00% | 100.00% | 100.00% | 100.00% | 85.71% | 100.00% | 98.51% | 0 |

## Per-Document Results & Mismatches

### BM-01 (TXT) — `benchmarks\resumes\01_fresher_standard.txt` (907.22 ms, 1 mismatch(es))
- PI Acc: 100.00% | Skills F1: 96.30% | Edu F1: 100.00% | Exp F1: 100.00% | Proj F1: 100.00% | Cert F1: 100.00% | Ach F1: 100.00% | Sec F1: 100.00%
  - [technical_skills.false_positives] (false_positive): expected `[]` vs actual `['AWS']`

### BM-01 (PDF) — `benchmarks\documents\pdf\01_fresher_standard.pdf` (210.16 ms, 1 mismatch(es))
- PI Acc: 100.00% | Skills F1: 96.30% | Edu F1: 100.00% | Exp F1: 100.00% | Proj F1: 100.00% | Cert F1: 100.00% | Ach F1: 100.00% | Sec F1: 100.00%
  - [technical_skills.false_positives] (false_positive): expected `[]` vs actual `['AWS']`

### BM-01 (DOCX) — `benchmarks\documents\docx\01_fresher_standard.docx` (233.74 ms, 1 mismatch(es))
- PI Acc: 100.00% | Skills F1: 96.30% | Edu F1: 100.00% | Exp F1: 100.00% | Proj F1: 100.00% | Cert F1: 100.00% | Ach F1: 100.00% | Sec F1: 100.00%
  - [technical_skills.false_positives] (false_positive): expected `[]` vs actual `['AWS']`

### BM-02 (TXT) — `benchmarks\resumes\02_experienced_multi_role.txt` (199.91 ms, 1 mismatch(es))
- PI Acc: 85.71% | Skills F1: 100.00% | Edu F1: 100.00% | Exp F1: 100.00% | Proj F1: 100.00% | Cert F1: 100.00% | Ach F1: 100.00% | Sec F1: 100.00%
  - [personal_information.location] (mismatch): expected `San Francisco, CA` vs actual `San Francisco`

### BM-02 (PDF) — `benchmarks\documents\pdf\02_experienced_multi_role.pdf` (205.74 ms, 1 mismatch(es))
- PI Acc: 85.71% | Skills F1: 100.00% | Edu F1: 100.00% | Exp F1: 100.00% | Proj F1: 100.00% | Cert F1: 100.00% | Ach F1: 100.00% | Sec F1: 100.00%
  - [personal_information.location] (mismatch): expected `San Francisco, CA` vs actual `San Francisco`

### BM-02 (DOCX) — `benchmarks\documents\docx\02_experienced_multi_role.docx` (189.03 ms, 1 mismatch(es))
- PI Acc: 85.71% | Skills F1: 100.00% | Edu F1: 100.00% | Exp F1: 100.00% | Proj F1: 100.00% | Cert F1: 100.00% | Ach F1: 100.00% | Sec F1: 100.00%
  - [personal_information.location] (mismatch): expected `San Francisco, CA` vs actual `San Francisco`

### BM-03 (TXT) — `benchmarks\resumes\03_same_company_promotions.txt` (151.42 ms, 1 mismatch(es))
- PI Acc: 85.71% | Skills F1: 100.00% | Edu F1: 100.00% | Exp F1: 100.00% | Proj F1: 100.00% | Cert F1: 100.00% | Ach F1: 100.00% | Sec F1: 100.00%
  - [personal_information.location] (mismatch): expected `Seattle, WA` vs actual `Seattle`

### BM-04 (TXT) — `benchmarks\resumes\04_unusual_headings.txt` (126.49 ms, 2 mismatch(es))
- PI Acc: 100.00% | Skills F1: 94.12% | Edu F1: 100.00% | Exp F1: 100.00% | Proj F1: 100.00% | Cert F1: 100.00% | Ach F1: 100.00% | Sec F1: 92.31%
  - [technical_skills.false_negatives] (missed): expected `['Data Science']` vs actual `[]`
  - [sections.missed_expected] (missed): expected `['skills']` vs actual `[]`

### BM-04 (DOCX) — `benchmarks\documents\docx\04_unusual_headings.docx` (121.4 ms, 2 mismatch(es))
- PI Acc: 100.00% | Skills F1: 94.12% | Edu F1: 100.00% | Exp F1: 100.00% | Proj F1: 100.00% | Cert F1: 100.00% | Ach F1: 100.00% | Sec F1: 92.31%
  - [technical_skills.false_negatives] (missed): expected `['Data Science']` vs actual `[]`
  - [sections.missed_expected] (missed): expected `['skills']` vs actual `[]`

### BM-05 (TXT) — `benchmarks\resumes\05_international_eu_uk.txt` (123.53 ms, 1 mismatch(es))
- PI Acc: 100.00% | Skills F1: 88.89% | Edu F1: 100.00% | Exp F1: 100.00% | Proj F1: 100.00% | Cert F1: 100.00% | Ach F1: 100.00% | Sec F1: 100.00%
  - [technical_skills.false_positives] (false_positive): expected `[]` vs actual `['Artificial Intelligence', 'Machine Learning']`

### BM-05 (PDF) — `benchmarks\documents\pdf\05_international_eu_uk.pdf` (120.09 ms, 1 mismatch(es))
- PI Acc: 100.00% | Skills F1: 88.89% | Edu F1: 100.00% | Exp F1: 100.00% | Proj F1: 100.00% | Cert F1: 100.00% | Ach F1: 100.00% | Sec F1: 100.00%
  - [technical_skills.false_positives] (false_positive): expected `[]` vs actual `['Artificial Intelligence', 'Machine Learning']`

### BM-05 (DOCX) — `benchmarks\documents\docx\05_international_eu_uk.docx` (158.65 ms, 1 mismatch(es))
- PI Acc: 100.00% | Skills F1: 88.89% | Edu F1: 100.00% | Exp F1: 100.00% | Proj F1: 100.00% | Cert F1: 100.00% | Ach F1: 100.00% | Sec F1: 100.00%
  - [technical_skills.false_positives] (false_positive): expected `[]` vs actual `['Artificial Intelligence', 'Machine Learning']`

### BM-06 (TXT) — `benchmarks\resumes\06_incomplete_missing_sections.txt` (39.73 ms, 0 mismatch(es))
- PI Acc: 100.00% | Skills F1: 100.00% | Edu F1: 100.00% | Exp F1: 100.00% | Proj F1: 100.00% | Cert F1: 100.00% | Ach F1: 100.00% | Sec F1: 100.00%

### BM-07 (TXT) — `benchmarks\resumes\07_cybersecurity_specialist.txt` (192.99 ms, 0 mismatch(es))
- PI Acc: 100.00% | Skills F1: 100.00% | Edu F1: 100.00% | Exp F1: 100.00% | Proj F1: 100.00% | Cert F1: 100.00% | Ach F1: 100.00% | Sec F1: 100.00%

### BM-07 (PDF) — `benchmarks\documents\pdf\07_cybersecurity_specialist.pdf` (179.78 ms, 0 mismatch(es))
- PI Acc: 100.00% | Skills F1: 100.00% | Edu F1: 100.00% | Exp F1: 100.00% | Proj F1: 100.00% | Cert F1: 100.00% | Ach F1: 100.00% | Sec F1: 100.00%

### BM-07 (DOCX) — `benchmarks\documents\docx\07_cybersecurity_specialist.docx` (204.51 ms, 0 mismatch(es))
- PI Acc: 100.00% | Skills F1: 100.00% | Edu F1: 100.00% | Exp F1: 100.00% | Proj F1: 100.00% | Cert F1: 100.00% | Ach F1: 100.00% | Sec F1: 100.00%

### BM-08 (TXT) — `benchmarks\resumes\08_data_science_analyst.txt` (182.77 ms, 0 mismatch(es))
- PI Acc: 100.00% | Skills F1: 100.00% | Edu F1: 100.00% | Exp F1: 100.00% | Proj F1: 100.00% | Cert F1: 100.00% | Ach F1: 100.00% | Sec F1: 100.00%

### BM-09 (TXT) — `benchmarks\resumes\09_devops_cloud_engineer.txt` (155.64 ms, 0 mismatch(es))
- PI Acc: 100.00% | Skills F1: 100.00% | Edu F1: 100.00% | Exp F1: 100.00% | Proj F1: 100.00% | Cert F1: 100.00% | Ach F1: 100.00% | Sec F1: 100.00%

### BM-10 (TXT) — `benchmarks\resumes\10_dense_projects_certs_awards.txt` (264.12 ms, 2 mismatch(es))
- PI Acc: 100.00% | Skills F1: 91.67% | Edu F1: 100.00% | Exp F1: 100.00% | Proj F1: 100.00% | Cert F1: 100.00% | Ach F1: 100.00% | Sec F1: 100.00%
  - [education.score] (mismatch): expected `94%` vs actual `94`
  - [technical_skills.false_positives] (false_positive): expected `[]` vs actual `['GitHub', 'Kubernetes']`

### BM-10 (PDF) — `benchmarks\documents\pdf\10_dense_projects_certs_awards.pdf` (239.68 ms, 4 mismatch(es))
- PI Acc: 100.00% | Skills F1: 91.67% | Edu F1: 100.00% | Exp F1: 100.00% | Proj F1: 100.00% | Cert F1: 50.00% | Ach F1: 100.00% | Sec F1: 100.00%
  - [education.score] (mismatch): expected `94%` vs actual `94`
  - [certifications.entry] (missed): expected `Google Data Analytics Professional Certificate` vs actual `None`
  - [certifications.entry] (missed): expected `AWS Cloud Practitioner` vs actual `None`
  - [technical_skills.false_positives] (false_positive): expected `[]` vs actual `['GitHub', 'Kubernetes']`

### BM-10 (DOCX) — `benchmarks\documents\docx\10_dense_projects_certs_awards.docx` (245.18 ms, 4 mismatch(es))
- PI Acc: 100.00% | Skills F1: 91.67% | Edu F1: 100.00% | Exp F1: 100.00% | Proj F1: 100.00% | Cert F1: 50.00% | Ach F1: 100.00% | Sec F1: 100.00%
  - [education.score] (mismatch): expected `94%` vs actual `94`
  - [certifications.entry] (missed): expected `Google Data Analytics Professional Certificate` vs actual `None`
  - [certifications.entry] (missed): expected `AWS Cloud Practitioner` vs actual `None`
  - [technical_skills.false_positives] (false_positive): expected `[]` vs actual `['GitHub', 'Kubernetes']`
