# Review of the Cozy translation

**Referee.** Mico Mrkaic, the author of Cozy, ran `target/estimate.cz` on a native build of Cozy 0.1.64.

**Verdict.** The code runs as written and reproduces the output files. The Poisson coefficients differ from the WebAssembly run only in the last digit. The construct log is accurate about Cozy: `u' * u` is a 1x1 array, and only scalars broadcast, so `repmat` is the right call. Cozy's author plans to relax the broadcasting rule in a later version.

**Where the first pass is not what a fluent Cozy user would write.** Everything below is in Cozy's MANUAL.md or PACKAGES.md. The translation found a correct path through an unfamiliar language, but not the idiomatic one.

| # | First pass | Idiomatic Cozy | Checked here (WebAssembly build, 0.1.64) |
|---|---|---|---|
| 1 | `(X' * X) \ (X' * y)` | `X \ y`, because `\` solves overdetermined systems by least squares | agrees to 4.0e-15 (absolute), 3.7e-15 (relative) |
| 2 | Statements without semicolons | Semicolons at the end of statements: no effect in a script, and they suppress long outputs in the REPL | - |
| 3 | `sum(u .^ 2)` for NumPy's `u @ u` | `dot(u, u)`, the one-to-one equivalent, which returns a scalar; `norm(u)^2` also works | identical outputs |
| 4 | Output rows typed out one by one | `map(g, v)` formats a whole column | identical outputs |
| 5 | Hessian derived by hand | `hess(negll)(t)` from the autodiff package: exact, from hyper-dual numbers | equal to the hand-derived Hessian to the last digit (largest difference 0) |
| 6 | BFGS (`minimize`) | `minimize_newton` for a smooth likelihood: 5 iterations | lands 3.0e-9 from the BFGS estimates; BFGS kept, because the source uses it |

**Revision.** `target/estimate-idiomatic.cz` applies items 2 to 5 and notes item 6 in a comment. Run in the WebAssembly build, it writes `ols.csv`, `poisson.csv` and `stats.csv` byte-identical to `translated-outputs/`, so the comparison with the Python outputs is unchanged: **PASS**, 24 of 24 numbers.

**What changed in the studio.** The referee suggested a second pass: after equivalence passes, look in the target's packages for functions that replace hand-written math in the source. That is now the idiom pass of `/translate-code` (step 7). A language's catalog entry can list such functions under `native`, and `plan.md` shows them; Cozy's entry lists the six above.
