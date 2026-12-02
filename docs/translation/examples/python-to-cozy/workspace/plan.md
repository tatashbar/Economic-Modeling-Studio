# Translation plan: wages to Cozy (functional matrix language for econometrics)

Source: `C:\Users\Windows\AppData\Local\Temp\claude\48268e4c83d5a6d7\f811f0a9-b85c-4d74-bc85-03a8e1afabf9\scratchpad\cozy_test\source` (read-only; fingerprints in `source-manifest.json`)  
Target: Cozy (functional matrix language for econometrics)  
Made: 2026-12-02T10:12:36  
Status: DRAFT, waiting for approval

## Summary

- 2 source files, 50 code lines, in Python (NumPy, pandas, SciPy, statsmodels, linearmodels).
- Entry points: `estimate.py`, `make_data.py`.
- Data files in the folder: 1.

## Checks before translating

- **Target toolchain is not in the approved list** (`studio-config.yaml`: python, julia, matlab-dynare, r, gams, stata, eviews, gempack). Confirm with the user and the organization's IT policy before writing target code.
- Source software Python (NumPy, pandas, SciPy, statsmodels, linearmodels): found on this machine (python, python3); reference outputs can be produced here.
- Target software: not found on this machine; set it up with `/setup-environment` first.
- Confidentiality: classify the source code and any data next to it before reading them (`.claude/docs/confidentiality-and-ai-use.md`). Restricted code or data stay out of prompts and external services.

## Decisions for the user (options; recommendation first)

| Decision | Options | Recommendation |
|---|---|---|
| Fidelity | (a) faithful first: same results, same structure, bugs kept and logged; (b) faithful then idiomatic refactor; (c) idiomatic rewrite | (b): faithful translation proven equivalent, then a separate idiomatic pass re-tested against the same outputs |
| Structure | (a) one target file per source file; (b) a package with modules by function | (a) for the first pass; it keeps the side-by-side mapping simple |
| Reference outputs | (a) run the source here; (b) outputs supplied by the user; (c) outputs from a published paper | (a) where the software is available, else (b) |
| Tolerances | exact for counts and identifiers; relative 1e-6 for estimates; 1e-4 for iterative solutions and optimizers; distribution tests for simulations | as listed, recorded in the equivalence report |
| Random draws | (a) export source draws and read them in the target; (b) compare distributions | (a) where the source can be run |
| Known bugs found | (a) keep and log; (b) fix during translation | (a), fixes as a separate approved change after equivalence |

## File mapping in translation order

Called files come before the files that call them. Data files are not translated; the target reads the same files.

| # | Source file | Language | Code lines | Target file | Agent | Status |
|---|---|---|---|---|---|---|
| 1 | `estimate.py` | python | 39 | `target/estimate.cz` | `model-code-translation-specialist` | to do |
| 2 | `make_data.py` | python | 11 | `target/make_data.cz` | `model-code-translation-specialist` | to do |

## Constructs to check (automatic scan)

- `make_data.py`: random draws (seeds and streams differ across software) (6)

## Pitfalls for this pair

### Source: Python (NumPy, pandas, SciPy, statsmodels, linearmodels)
- Indexing starts at 0 and slices exclude the end point (x[0:3] is three elements).
- NumPy std and var default to ddof=0 (population); pandas std and var default to ddof=1.
- round() and numpy.round round half to even (2.5 becomes 2); Stata, MATLAB, SAS and Excel round half away from zero.
- pandas aligns on the index when assigning a Series, so rows can be silently reordered or set to NaN.
- NumPy arrays are row-major by default; reshape from MATLAB, Fortran, R or Julia needs order='F'.
- Comparisons with NaN are False, so filters drop missing values silently.
- pandas sort_values is not stable for a single key unless kind='mergesort' or 'stable'.
- statsmodels OLS has no constant unless the formula interface or add_constant is used.

### Target: Cozy (functional matrix language for econometrics)
- New language, not in AI models' training data: translate from its manual (MANUAL.md, PACKAGES.md), not from memory, and run every construct.
- Octave-like syntax, but let binds a name and a plain name = value assigns to an existing one; values are immutable, and indexed assignment cannot grow an array.
- Strict types: Bool is not a number (1 == true is an error), and a scalar is not a 1x1 array.
- Only scalars broadcast: two arrays in an elementwise operation must have the same shape (a column minus a row is an error, not a table as in NumPy and Octave); use repmat.
- reshape is row-major, unlike Octave, MATLAB, R, Julia and Fortran.
- ' is the conjugate transpose and .' the plain one; * is the matrix product and .* elementwise.
- var and std divide by N-1; quantile interpolates linearly (NumPy's default), unlike Stata's and Octave's definitions.
- Objectives for the optim and autodiff packages must work on dual numbers (elementwise operations, *, reductions); \, eig and other dense kernels reject dual numbers.
- nan propagates through min, max, median and quantile; pass "omit" to skip missing values.
- nlmin (NLopt) exists only in builds linked with NLopt; the optim package (minimize, maximize, minimize_con) is pure Cozy and always available.

### Every translation
- Translate behavior, not syntax: write down what each piece of source code computes before writing target code.
- Bugs in the source are preserved in the first translation and logged; they are fixed only after equivalence is shown, as a separate approved change.
- Random draws do not reproduce across software even with the same seed; export the draws from the source run and read them in the target, or compare distributions.
- Default options differ more often than functions do: standard errors, degrees of freedom, quantile definitions, filters, optimizer methods and tolerances.
- Missing values, sorting, rounding, indexing and storage order are the most common causes of differences after translation.
- A translation is complete only when the target reproduces the source outputs to stated tolerances, or the differences are explained.

## Equivalence plan

1. Produce reference outputs from the source code into `reference-outputs/` (or copy the outputs the user supplies), writing full precision, not display formats.
2. Run the translated code from a clean start into `translated-outputs/`, with the same file names.
3. Compare: `python tools/translate.py compare reference-outputs translated-outputs --out equivalence/report.md`.
4. Explain every difference (cause, size, accepted or fixed) in `construct-log.md`.
5. Check the source is unchanged: `python tools/translate.py verify-source <this folder>`.

Outputs the source writes (automatic scan):

- none found; agree the outputs to compare with the user.

## Sign-off

- [ ] Plan approved by the user
- [ ] All files translated
- [ ] Equivalence report: PASS or differences explained
- [ ] Independent review by `translation-equivalence-auditor`
- [ ] Translation report written
