# Translation report: estimate.py (Python) to Cozy

**Scope.** `estimate.py`: OLS with classical and HC1 standard errors and R squared, then a Poisson regression fitted by maximum likelihood with BFGS and standard errors from the inverse Hessian. `make_data.py` was not translated; both programs read the same data file (400 rows).

**How it was translated.** From the Cozy manual and packages guide alone (MANUAL.md, PACKAGES.md; Cozy 0.1.64), with each construct run in the Cozy WebAssembly build. Faithful first pass: same steps, same outputs, same file names.

**Evidence.** `python tools/translate.py compare reference-outputs translated-outputs --key term --rtol 1e-6 --atol 1e-9`: **PASS**, 24 of 24 numbers within tolerance (`equivalence/report.md`).

| Output | Largest relative difference | Cause |
|---|---|---|
| OLS coefficients and both sets of standard errors, R squared | 2.7e-15 | rounding in the last digits |
| Poisson coefficients and standard errors | 1.3e-7 | optimizer stopping rules (construct log row 6); Cozy is closer to the exact optimum than SciPy |
| n, R squared, log-likelihood | 0 | - |

**Not assessed.** The native Cozy binary (the test ran on the WebAssembly build of the same interpreter), `nlmin` (NLopt), and timing. **Review.** Refereed by Mico Mrkaic, Cozy's author, on a native build of 0.1.64: runs as written, reproduces the outputs (Poisson coefficients differ from the WebAssembly run only in the last digit), construct log accurate. Idiomatic revision in `target/estimate-idiomatic.cz`, which writes byte-identical outputs; findings in `review.md`.

**Source unchanged.** `python tools/translate.py verify-source .`: OK.
