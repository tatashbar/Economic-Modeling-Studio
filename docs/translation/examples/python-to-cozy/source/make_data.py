"""Simulated data for the translation test: 400 households, wage growth y, two regressors and a count of job offers."""
import numpy as np

rng = np.random.default_rng(20261202)
n = 400
x1 = rng.normal(0, 1, n)                       # years of schooling, standardized
x2 = rng.uniform(0, 1, n)                      # share of time in training
e = rng.normal(0, 1, n) * (0.5 + 0.8 * x2)     # heteroskedastic errors
y = 1.0 + 0.6 * x1 - 0.8 * x2 + e
offers = rng.poisson(np.exp(0.2 + 0.4 * x1 + 0.5 * x2))
np.savetxt("data/households.csv", np.column_stack([y, x1, x2, offers]), delimiter=",",
           header="y,x1,x2,offers", comments="", fmt="%.17g")
