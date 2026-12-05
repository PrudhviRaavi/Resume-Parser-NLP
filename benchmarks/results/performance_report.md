# Parser Performance Profile (Phase 8.6)

- **Documents Profiled**: 21 | **Runs per Document**: 3
- **spaCy Model Init**: 563.33 ms

## Format Summary (End-to-End Extract + Parse)

| Format | Samples | Mean (ms) | Median (ms) | Min (ms) | Max (ms) |
|---|---:|---:|---:|---:|---:|
| TXT | 30 | 209.6 | 192.14 | 40.48 | 749.77 |
| PDF | 15 | 199.43 | 205.85 | 114.82 | 286.13 |
| DOCX | 18 | 194.94 | 188.08 | 119.82 | 283.26 |

## Stage Breakdown

| Stage | Samples | Mean (ms) | Median (ms) | Max (ms) |
|---|---:|---:|---:|---:|
| `document_read` | 33 | 9.79 | 11.81 | 34.87 |
| `section_detector` | 63 | 0.4 | 0.33 | 1.33 |
| `context_analyzer` | 63 | 149.72 | 138.97 | 394.56 |
| `personal_info` | 63 | 6.13 | 7.07 | 17.33 |
| `technical_skills` | 63 | 6.37 | 4.66 | 22.06 |
| `education` | 63 | 2.89 | 2.77 | 7.65 |
| `experience` | 63 | 3.95 | 3.13 | 11.63 |
| `projects` | 63 | 10.84 | 7.96 | 27.6 |
| `certifications` | 63 | 9.11 | 8.62 | 19.28 |
| `full_parse_resume` | 63 | 197.86 | 191.04 | 749.77 |
