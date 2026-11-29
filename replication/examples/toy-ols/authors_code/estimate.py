"""The 'authors' code' of the toy paper: OLS by normal equations, classical standard errors.
Prints Table 1: (1) y on x; (2) y on x and z; (3) as (2) for years up to 2014."""
import csv
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def ols(y, X):
    k = len(X[0])
    A = [[sum(r[i] * r[j] for r in X) for j in range(k)] for i in range(k)]
    b = [sum(r[i] * yy for r, yy in zip(X, y)) for i in range(k)]
    M = [A[i][:] + [1.0 if j == i else 0.0 for j in range(k)] for i in range(k)]
    for c in range(k):
        p = max(range(c, k), key=lambda r: abs(M[r][c]))
        M[c], M[p] = M[p], M[c]
        piv = M[c][c]
        M[c] = [v / piv for v in M[c]]
        for r in range(k):
            if r != c:
                f = M[r][c]
                M[r] = [a - f * bb for a, bb in zip(M[r], M[c])]
    inv = [row[k:] for row in M]
    beta = [sum(inv[i][j] * b[j] for j in range(k)) for i in range(k)]
    res = [yy - sum(bb * v for bb, v in zip(beta, r)) for r, yy in zip(X, y)]
    s2 = sum(e * e for e in res) / (len(y) - k)
    return beta, [math.sqrt(s2 * inv[i][i]) for i in range(k)], len(y)


def main(path):
    with open(path) as f:
        d = [{k: float(v) for k, v in r.items()} for r in csv.DictReader(f)]
    out = {}
    y = [r["y"] for r in d]
    out["(1)"] = ols(y, [[1, r["x"]] for r in d])
    out["(2)"] = ols(y, [[1, r["x"], r["z"]] for r in d])
    s = [r for r in d if r["year"] <= 2014]
    out["(3)"] = ols([r["y"] for r in s], [[1, r["x"], r["z"]] for r in s])
    for col, (b, se, n) in out.items():
        print(col, "x", f"{b[1]:.3f}", f"({se[1]:.3f})", *([f"z {b[2]:.3f} ({se[2]:.3f})"] if len(b) > 2 else []), "N", n)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..", "data", "data.csv"))
