# Construct log

One row for every construct that did not translate one-to-one: different defaults, missing functions, bugs kept from the source, approximations and every difference found by the equivalence test.

| # | Source file:line | Construct | Target choice | Effect on results | Verified by |
|---|---|---|---|---|---|
| 1 | estimate.py:9 | `np.genfromtxt(..., names=True)` (structured array) | `readtable` (record of column vectors named from the header) | none | equivalence test |
| 2 | estimate.py:11 | `np.column_stack` | matrix literal of column vectors `[ones(n, 1), d.x1, d.x2]` | none | equivalence test |
| 3 | estimate.py:16 | `np.linalg.solve(X.T @ X, X.T @ y)` | left division `(X' * X) \ (X' * y)` (LU with partial pivoting) | last digits only (max 6.7e-16) | equivalence test |
| 4 | estimate.py:19 | `u @ u` (a scalar in NumPy) | `sum(u .^ 2)`, because in Cozy `u' * u` is a 1x1 array, not a scalar | none | equivalence test |
| 5 | estimate.py:21 | broadcasting `X * u[:, None] ** 2` | `X .* repmat(u .^ 2, 1, k)`: Cozy broadcasts scalars only, arrays must agree in shape | none | equivalence test |
| 6 | estimate.py:25-30 | `scipy.optimize.minimize(method="BFGS", gtol=1e-10)` | `minimize` from the optim package: BFGS with exact gradients from dual numbers, stops when the gradient norm is below 1e-8 x (1 + |f|) | Poisson coefficients differ by up to 2.7e-8 (relative 1.3e-7). Cause: the stopping rules. Measured against the exact optimum (30 Newton steps, gradient 2e-14): Cozy is within 1.8e-9 and SciPy within 2.7e-8, so the Cozy result is the closer one; SciPy reported success with a gradient norm of 7.8e-6, above its gtol. One Newton step in Cozy from its own solution lands on the exact optimum to 12 digits. Accepted | equivalence test; Newton check in Python and Cozy |
| 7 | estimate.py:26 | objective on NumPy arrays | the same objective must flow dual numbers: only `*`, elementwise operations and `sum` are used (no `\` inside the objective) | none | run |
| 8 | estimate.py:34-45 | f-strings with `:.17g` to CSV | string matrix built with `fmt("{:.17g}", x)` and `writecsv` | none (full precision both sides) | equivalence test |
| 9 | make_data.py | random draws | not translated: the data are generated once by the source and read by both programs (the plan's decision for random draws) | none | - |
