# Benchmark Regression Gate Report (Phase 8.5)

- **Result**: **PASS**
- **Baseline**: Phase 8.4.4 (commit `938ee4f`)
- **Accuracy Decline Tolerance**: 1.00%
- **Regressed Metrics**: 0
- **Improved Metrics**: 4
- **Unchanged Metrics**: 71
- **Performance Warnings**: 0

## Format-Wise Comparison

| Format | Docs (Base/Curr) | Runtime ms (Base/Curr) | Improvements | Regressions | Avoid Violations (Base/Curr) |
|---|---|---|---:|---:|---|
| DOCX | 6 / 6 | 765.62 / 249.83 | 2 | 0 | 0 / 0 |
| PDF | 5 / 5 | 809.06 / 275.73 | 2 | 0 | 0 / 0 |
| TXT | 10 / 10 | 1262.13 / 340.9 | 0 | 0 | 0 / 0 |

## Improved Metrics

- **[DOCX] certifications.recall**: 75.00% → 100.00% (+25.00%)
- **[DOCX] certifications.f1**: 85.71% → 100.00% (+14.29%)
- **[PDF] certifications.recall**: 71.43% → 100.00% (+28.57%)
- **[PDF] certifications.f1**: 83.33% → 100.00% (+16.67%)
