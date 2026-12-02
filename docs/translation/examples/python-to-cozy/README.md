# Worked example: Python to Cozy

A test of the translation pipeline on a language that AI models have not seen in training. [Cozy](https://github.com/micomrkaic/cozy) is a functional matrix language for econometrics, written in C23 on top of LAPACK and NLopt. The Cozy code was written from its manual and packages guide alone, and every construct was run before it was relied on.

| Folder or file | Contents |
|---|---|
| `source/` | The source program: `estimate.py` (OLS with classical and HC1 standard errors, then a Poisson regression fitted by maximum likelihood with BFGS) and `make_data.py`, which simulated the data in `source/data/` once |
| `workspace/plan.md`, `workspace/inventory.md` | The plan and inventory made by `python tools/translate.py plan source --to cozy` |
| `workspace/target/estimate.cz` | The Cozy translation (faithful first pass) |
| `workspace/target/estimate-idiomatic.cz` | The referee's revision, as a fluent Cozy user would write it |
| `workspace/review.md` | The referee's findings and the checks made on them |
| `workspace/reference-outputs/`, `workspace/translated-outputs/` | Outputs of the Python program and of the Cozy program, at full precision |
| `workspace/equivalence/report.md` | The comparison: **PASS**, 24 of 24 numbers within a relative tolerance of 1e-6 |
| `workspace/construct-log.md` | Every construct that did not translate one-to-one, and its effect |
| `workspace/translation-report.md` | Scope, evidence and what was not assessed |

The largest difference (1.3e-7, relative) is in the Poisson estimates and comes from the two optimizers' stopping rules. Measured against the exact optimum, the Cozy result is within 1.8e-9 and the SciPy result within 2.7e-8.

To run the comparison again:

```
python tools/translate.py compare docs/translation/examples/python-to-cozy/workspace/reference-outputs docs/translation/examples/python-to-cozy/workspace/translated-outputs --key term
```

The Cozy program ran in the WebAssembly build of Cozy 0.1.64. Mico Mrkaic, Cozy's author, refereed it on a native build of the same version: it runs as written and reproduces the outputs, and the construct log is accurate, but the first pass found a correct path rather than the idiomatic one (`workspace/review.md`). His revision writes byte-identical outputs. His suggestion, an idiom pass after the comparison passes, is now a step of `/translate-code`.
