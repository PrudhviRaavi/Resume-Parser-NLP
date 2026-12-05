# Resume-Parser-NLP Benchmark Dataset (Phase 8.2)

A fully synthetic, offline benchmark dataset for evaluating Resume-Parser-NLP across diverse candidate profiles, layouts, and document formats.

## Structure

```text
benchmarks/
├── resumes/            # 10 synthetic plain-text (.txt) resumes
├── ground_truth/       # 10 manually authored ground-truth (.json) annotations
├── documents/
│   ├── pdf/            # PDF variants generated via PyMuPDF
│   └── docx/           # DOCX variants generated via python-docx (including 2-column table layout)
└── README.md
```

## Profiles Covered

| ID | Stem | Profile & Key Challenges | Formats |
|---|---|---|---|
| BM-01 | `01_fresher_standard` | Standard fresher, internship, wrapped project description, `github.io` portfolio | TXT, PDF, DOCX |
| BM-02 | `02_experienced_multi_role` | 3 companies, US contact, `M.S.`/`B.S.`, `MM/YYYY` dates, prose `"express"` & `"go to"` | TXT, PDF, DOCX |
| BM-03 | `03_same_company_promotions` | Multiple promotions under one company (`TechNova Systems`) | TXT |
| BM-04 | `04_unusual_headings` | Alternative headings (`CAREER SNAPSHOT`, `CORE STACK`, `NOTABLE BUILDS`), 2-column DOCX table | TXT, DOCX |
| BM-05 | `05_international_eu_uk` | Accented name/institutions (`Élodie Laurent`, `ETH Zürich`), `YYYY/MM` dates, `B.A. (Hons)` | TXT, PDF, DOCX |
| BM-06 | `06_incomplete_missing_sections` | Intentionally missing education, experience, projects, certs, achievements | TXT |
| BM-07 | `07_cybersecurity_specialist` | `B.Tech. in Computer Science (Cybersecurity)` specialization, security certs | TXT, PDF, DOCX |
| BM-08 | `08_data_science_analyst` | Data analytics stack, BI tools, publications | TXT |
| BM-09 | `09_devops_cloud_engineer` | DevOps/Cloud stack, UK phone, prose `"render"` vs `Render` platform | TXT |
| BM-10 | `10_dense_projects_certs_awards` | Multiple education entries, 3 projects, multi-line & pipe certs, 3 achievements | TXT, PDF, DOCX |

## Ground-Truth Schema

Each `.json` file in `ground_truth/` is manually authored from the `.txt` source and includes:
- `benchmark_id`, `source_file`, `profile_type`
- `personal_information` (`name`, `email`, `phone`, `linkedin`, `github`, `portfolio`, `location`)
- `education`, `experience`, `internships`, `projects`, `technical_skills`, `false_positive_skills_to_avoid`
- `certifications`, `achievements`, `expected_sections`, `absent_sections`

## Validation

Run dataset integrity validation (without running benchmark scoring):

```bash
python test_benchmark_dataset.py
```

## Regression Gate (Phase 8.5)

Run the full benchmark and compare against the frozen Phase 8.4.4 baseline (`benchmarks/baseline.json`):

```bash
python benchmarks/regression_gate.py
```

Compare existing `benchmarks/results/benchmark_results.json` without re-running extraction:

```bash
python benchmarks/regression_gate.py --compare-only
```

Outputs are written to `benchmarks/results/regression_report.json` and `benchmarks/results/regression_report.md`. Exits `0` on `PASS` and non-zero on `FAIL`.
