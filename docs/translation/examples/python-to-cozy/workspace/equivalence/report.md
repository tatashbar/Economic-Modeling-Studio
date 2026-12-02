# Equivalence report

Reference outputs: `reference-outputs`  
Translated outputs: `translated-outputs`  
Tolerance: |reference - translation| <= 1e-09 + 1e-06 x |reference|  
Made: 2026-12-02T10:13:27

**Verdict: PASS** (3 of 3 files pass)

| File | Status | Rows (ref, new) | Cells compared | Cells outside tolerance | Max abs. difference | Max rel. difference | Largest difference |
|---|---|---|---|---|---|---|---|
| `ols.csv` | PASS | (3, 3) | 12 | 0 | 6.66e-16 | 2.66e-15 | row 2, coef: 0.64242103856722321 against 0.64242103856722388 |
| `poisson.csv` | PASS | (3, 3) | 9 | 0 | 2.72e-08 | 1.3e-07 | row 3, coef: 0.49585979799288005 against 0.49585977075761123 |
| `stats.csv` | PASS | (1, 1) | 3 | 0 | 0 | 0 | - |

## stats.csv

- key columns not found in both files: term; compared by row order

Every difference is explained in `construct-log.md` (cause, size, accepted or fixed) before sign-off.
