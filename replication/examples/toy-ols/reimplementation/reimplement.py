"""Reimplementation written from the toy paper's text only (not from authors_code/).
Coefficient on x by partialling out (Frisch-Waugh-Lovell); classical or HC1 standard errors."""
import csv
import math


def load(path):
    with open(path) as f:
        return [{k: float(v) for k, v in r.items()} for r in csv.DictReader(f)]


def _resid(v, Z):
    """Residuals of v on the columns Z (list of lists) by Gram-Schmidt."""
    basis = []
    for col in Z:
        u = col[:]
        for q in basis:
            c = sum(a * b for a, b in zip(u, q))
            u = [a - c * b for a, b in zip(u, q)]
        nrm = math.sqrt(sum(a * a for a in u))
        basis.append([a / nrm for a in u])
    r = v[:]
    for q in basis:
        c = sum(a * b for a, b in zip(r, q))
        r = [a - c * b for a, b in zip(r, q)]
    return r


def coef(d, y="y", x="x", controls=(), hc1=False):
    """Coefficient on x and its standard error, with a constant and the given controls."""
    n = len(d)
    Z = [[1.0] * n] + [[r[c] if isinstance(c, str) else c(r) for r in d] for c in controls]
    yr, xr = _resid([r[y] for r in d], Z), _resid([r[x] for r in d], Z)
    sxx = sum(a * a for a in xr)
    b = sum(a * c for a, c in zip(xr, yr)) / sxx
    e = [a - b * c for a, c in zip(yr, xr)]
    k = len(Z) + 1
    if hc1:
        se = math.sqrt(sum((c * u) ** 2 for c, u in zip(xr, e)) / sxx ** 2 * n / (n - k))
    else:
        se = math.sqrt(sum(u * u for u in e) / (n - k) / sxx)
    return b, se, n, e
