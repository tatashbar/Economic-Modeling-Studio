"""Wage growth and job offers: OLS with classical and HC1 standard errors, then a Poisson regression
fitted by maximum likelihood with BFGS, standard errors from the inverse Hessian."""
import os

import numpy as np
from scipy.optimize import minimize

d = np.genfromtxt("data/households.csv", delimiter=",", names=True)
n = len(d)
X = np.column_stack([np.ones(n), d["x1"], d["x2"]])
y, c = d["y"], d["offers"]
k = X.shape[1]

# 1. OLS
b = np.linalg.solve(X.T @ X, X.T @ y)
u = y - X @ b
XtXi = np.linalg.inv(X.T @ X)
s2 = u @ u / (n - k)
se = np.sqrt(np.diag(s2 * XtXi))
meat = (X * u[:, None] ** 2).T @ X
se_hc1 = np.sqrt(np.diag(XtXi @ meat @ XtXi) * n / (n - k))
r2 = 1 - (u @ u) / np.sum((y - y.mean()) ** 2)

# 2. Poisson regression by maximum likelihood
def negll(t):
    xb = X @ t
    return -np.sum(c * xb - np.exp(xb))       # the log(c!) term does not depend on t

fit = minimize(negll, np.zeros(k), method="BFGS", options={"gtol": 1e-10})
t = fit.x
H = (X * np.exp(X @ t)[:, None]).T @ X       # Hessian of the negative log-likelihood
se_p = np.sqrt(np.diag(np.linalg.inv(H)))

os.makedirs("output", exist_ok=True)
terms = ["const", "x1", "x2"]
with open("output/ols.csv", "w") as f:
    f.write("term,coef,se,se_hc1\n")
    for i in range(k):
        f.write(f"{terms[i]},{b[i]:.17g},{se[i]:.17g},{se_hc1[i]:.17g}\n")
with open("output/poisson.csv", "w") as f:
    f.write("term,coef,se\n")
    for i in range(k):
        f.write(f"{terms[i]},{t[i]:.17g},{se_p[i]:.17g}\n")
with open("output/stats.csv", "w") as f:
    f.write("n,r2,loglik_kernel\n")
    f.write(f"{n},{r2:.17g},{-fit.fun:.17g}\n")
print("OLS", b.round(4), "Poisson", t.round(4), "converged", fit.success)
