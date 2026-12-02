# Code inventory

Source: `C:\Users\Windows\AppData\Local\Temp\claude\48268e4c83d5a6d7\f811f0a9-b85c-4d74-bc85-03a8e1afabf9\scratchpad\cozy_test\source`  
Made: 2026-12-02T10:12:36

## Languages

| Language | Files | Lines | Code lines |
|---|---|---|---|
| Python (NumPy, pandas, SciPy, statsmodels, linearmodels) | 2 | 61 | 50 |

## Files in translation order (called files first)

| # | File | Language | Code lines | Calls | Reads | Writes | Packages |
|---|---|---|---|---|---|---|---|
| 1 | `estimate.py` | python | 39 | - | data/households.csv, output/ols.csv, output/poisson.csv, output/stats.csv | - | numpy, os, scipy |
| 2 | `make_data.py` | python | 11 | - | data/households.csv | - | numpy |

## Entry points (not called by another file)

- `estimate.py`
- `make_data.py`

## Constructs to check

| File | Construct | Count |
|---|---|---|
| `make_data.py` | random draws (seeds and streams differ across software) | 6 |

## Data files in the folder

- `data/households.csv` (25,207 bytes)

## Other files

- none

The scan is automatic and approximate: dependencies built at run time (macros, eval, file names in variables) are not found. The source-code analyst confirms the list by reading the code.
