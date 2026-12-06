#!/usr/bin/env python3
"""Checks for ARDL models and the bounds test that a reviewer working from memory cannot do (used by
tools/econ_audit.py and /audit-econometrics). Standard library only.

  critical values   Pesaran-Shin-Smith bounds-test critical values and p-value bounds, simulated for the
                    actual sample size, number of regressors, lags and case, instead of quoted from a table
                    or from memory
  grid              every ARDL(p, q) up to the maximum lags, with and without a trend: residual checks, the
                    bounds test against simulated critical values, and the long-run coefficient. The result
                    "holds in k of n clean specifications", so the conclusion does not depend on which
                    specification one analyst (or one AI run) happened to pick
  power             how often the bounds test detects a long-run relation that is really there, simulated from
                    the estimated model: a test that cannot see the relation proves little by not rejecting

The error-correction form estimated for ARDL(p, q), p >= 1, q >= 1:
  dy_t = c [+ d t] + pi_y y_{t-1} + sum_j pi_j x_{j,t-1} + sum_{i=1}^{p-1} g_i dy_{t-i}
         + sum_j sum_{i=0}^{q-1} h_{j,i} dx_{j,t-i} + e_t
Case 3: unrestricted constant, no trend. Case 5: unrestricted constant and trend. The F-test is
pi_y = pi_1 = ... = pi_k = 0 and the t-test is pi_y = 0; the long-run coefficient of x_j is -pi_j / pi_y.
"""
import math
import random

CASES = (3, 5)


# ---------------------------------------------------------------- least squares

def _inv(a):
    n = len(a)
    m = [row[:] + [1.0 if i == j else 0.0 for j in range(n)] for i, row in enumerate(a)]
    for col in range(n):
        piv = max(range(col, n), key=lambda r: abs(m[r][col]))
        if abs(m[piv][col]) < 1e-14:
            raise ValueError("regressors are collinear")
        m[col], m[piv] = m[piv], m[col]
        p = m[col][col]
        m[col] = [v / p for v in m[col]]
        for r in range(n):
            if r != col and m[r][col] != 0.0:
                f = m[r][col]
                m[r] = [a_ - f * b_ for a_, b_ in zip(m[r], m[col])]
    return [row[n:] for row in m]


def ols(y, X):
    """X: list of rows. Returns beta, standard errors, residuals, sum of squared residuals."""
    n, k = len(y), len(X[0])
    xtx = [[0.0] * k for _ in range(k)]
    xty = [0.0] * k
    for row, v in zip(X, y):
        for i in range(k):
            ri = row[i]
            xty[i] += ri * v
            xi = xtx[i]
            for j in range(i, k):
                xi[j] += ri * row[j]
    for i in range(k):
        for j in range(i):
            xtx[i][j] = xtx[j][i]
    inv = _inv(xtx)
    beta = [sum(inv[i][j] * xty[j] for j in range(k)) for i in range(k)]
    resid = [v - sum(b * x for b, x in zip(beta, row)) for row, v in zip(X, y)]
    sse = sum(e * e for e in resid)
    s2 = sse / (n - k)
    se = [math.sqrt(max(inv[i][i] * s2, 0.0)) for i in range(k)]
    return beta, se, resid, sse


# ---------------------------------------------------------------- error-correction form

def uecm(y, xs, p, q, case=3, start=None):
    """Build and estimate the error-correction form. xs: list of regressor series. Returns a dict with the
    level coefficients, F and t statistics, long-run coefficients, residuals, n and the regressors."""
    if p < 1 or q < 1 or case not in CASES:
        raise ValueError("p >= 1, q >= 1 and case 3 or 5")
    T = len(y)
    m = max(p, q) if start is None else start
    dy = [None] + [y[t] - y[t - 1] for t in range(1, T)]
    dxs = [[None] + [x[t] - x[t - 1] for t in range(1, T)] for x in xs]
    rows, yy, rows_r = [], [], []
    for t in range(m, T):
        det = [1.0] + ([float(t)] if case == 5 else [])
        level = [y[t - 1]] + [x[t - 1] for x in xs]
        short = [dy[t - i] for i in range(1, p)] + [dx[t - i] for dx in dxs for i in range(0, q)]
        rows.append(det + level + short)
        rows_r.append(det + short)
        yy.append(dy[t])
    nd = 2 if case == 5 else 1
    beta, se, resid, sse = ols(yy, rows)
    _, _, _, sse_r = ols(yy, rows_r) if rows_r[0] else (None, None, None, sum(v * v for v in yy))
    n, K, mlev = len(yy), len(rows[0]), 1 + len(xs)
    F = ((sse_r - sse) / mlev) / (sse / (n - K))
    pi_y = beta[nd]
    return {"p": p, "q": q, "case": case, "n": n, "k": len(xs), "F": F, "t": pi_y / se[nd], "pi_y": pi_y,
            "pi_x": beta[nd + 1:nd + mlev], "long_run": [-b / pi_y for b in beta[nd + 1:nd + mlev]],
            "resid": resid, "rows": rows, "sse": sse, "K": K,
            "aic": n * math.log(sse / n) + 2 * K, "bic": n * math.log(sse / n) + K * math.log(n)}


def bg_pvalue(est, lags=4):
    """Breusch-Godfrey on the error-correction residuals (missing lags set to zero)."""
    from econ_audit import chi2_sf
    e = est["resid"]
    n = len(e)
    X = [row + [e[t - k] if t - k >= 0 else 0.0 for k in range(1, lags + 1)] for t, row in enumerate(est["rows"])]
    _, _, r, sse = ols(e, X)
    ebar = sum(e) / n
    sst = sum((v - ebar) ** 2 for v in e)
    lm = n * (1 - sse / sst)
    return lm, chi2_sf(lm, lags)


# ---------------------------------------------------------------- simulated critical values

def _walk(rng, n, sd=1.0, start=0.0):
    out, v = [], start
    for _ in range(n):
        v += rng.gauss(0, sd)
        out.append(v)
    return out


def _quantile(xs, q):
    s = sorted(xs)
    i = q * (len(s) - 1)
    lo = int(math.floor(i))
    hi = min(lo + 1, len(s) - 1)
    return s[lo] + (s[hi] - s[lo]) * (i - lo)


def simulate_bounds(T, k, p=1, q=1, case=3, reps=2000, seed=12345):
    """Null distributions of F and t with all regressors I(0) and all I(1) (y a random walk with no level
    relation), for a sample of T observations and the same lags and case. Returns the simulated draws and
    critical values at 10, 5 and 1 percent."""
    rng = random.Random(seed)
    draws = {}
    for order in ("I0", "I1"):
        Fs, ts = [], []
        for _ in range(reps):
            y = _walk(rng, T)
            xs = [_walk(rng, T) if order == "I1" else [rng.gauss(0, 1) for _ in range(T)] for _ in range(k)]
            est = uecm(y, xs, p, q, case)
            Fs.append(est["F"])
            ts.append(est["t"])
        draws[order] = (Fs, ts)
    cv = {lvl: {"F": (_quantile(draws["I0"][0], 1 - lvl), _quantile(draws["I1"][0], 1 - lvl)),
                "t": (_quantile(draws["I0"][1], lvl), _quantile(draws["I1"][1], lvl))}
          for lvl in (0.10, 0.05, 0.01)}
    return {"T": T, "k": k, "p": p, "q": q, "case": case, "reps": reps, "draws": draws, "cv": cv}


def bounds_decision(F, t, sim, level=0.05):
    """PSS logic with both statistics: a level relation only if F is above the I(1) bound and t below the I(1)
    bound; none if F is below the I(0) bound or t above the I(0) bound; otherwise inconclusive. Also p-value
    bounds: the share of simulated statistics beyond the observed one under I(0) and under I(1)."""
    (f0, f1), (t0, t1) = sim["cv"][level]["F"], sim["cv"][level]["t"]
    if F > f1 and t < t1:
        d = "level relation"
    elif F < f0 or t > t0:
        d = "no level relation"
    else:
        d = "inconclusive"
    pF = tuple(sum(1 for v in sim["draws"][o][0] if v >= F) / sim["reps"] for o in ("I0", "I1"))
    pt = tuple(sum(1 for v in sim["draws"][o][1] if v <= t) / sim["reps"] for o in ("I0", "I1"))
    return d, pF, pt


# ---------------------------------------------------------------- grid of specifications

def grid(y, xs, pmax=4, qmax=4, cases=CASES, reps=1000, bg_lags=4, seed=12345):
    """Every ARDL(p, q), 1 <= p <= pmax, 1 <= q <= qmax, for each case, on a common sample. The critical values
    are simulated once per case for this sample size; short-run lags do not change them asymptotically."""
    m = max(pmax, qmax)
    sims = {c: simulate_bounds(len(y) - m, len(xs), 1, 1, c, reps, seed) for c in cases}
    rows = []
    for c in cases:
        for p in range(1, pmax + 1):
            for q in range(1, qmax + 1):
                est = uecm(y, xs, p, q, c, start=m)
                _, bp = bg_pvalue(est, bg_lags)
                d, pF, pt = bounds_decision(est["F"], est["t"], sims[c])
                rows.append({"p": p, "q": q, "case": c, "n": est["n"], "F": est["F"], "t": est["t"],
                             "long_run": est["long_run"], "adjust": est["pi_y"], "bg_p": bp,
                             "clean": bp >= 0.05, "decision": d, "pF": pF, "aic": est["aic"], "bic": est["bic"]})
    clean = [r for r in rows if r["clean"]]
    count = {d: sum(1 for r in clean if r["decision"] == d) for d in ("level relation", "inconclusive", "no level relation")}
    best = {c: min((r for r in rows if r["case"] == c), key=lambda r: r["bic"]) for c in cases}
    return {"rows": rows, "clean": len(clean), "total": len(rows), "count": count, "best_bic": best, "sims": sims}


def grid_text(g, names=("x",)):
    L = [f"ARDL specification grid: {g['total']} specifications, {g['clean']} with clean residuals "
         f"(Breusch-Godfrey p >= 0.05). Critical values simulated for this sample "
         f"({g['sims'][next(iter(g['sims']))]['reps']} draws per case), computed by tools/econ_audit.py.", "",
         "| p | q | case | n | F | t | decision at 5% | long run | adjustment | BG p | clean |",
         "|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in g["rows"]:
        lr = ", ".join(f"{n}={v:.3f}" for n, v in zip(names, r["long_run"]))
        L.append(f"| {r['p']} | {r['q']} | {r['case']} | {r['n']} | {r['F']:.2f} | {r['t']:.2f} | {r['decision']} | "
                 f"{lr} | {r['adjust']:.3f} | {r['bg_p']:.3f} | {'yes' if r['clean'] else 'no'} |")
    L += ["", "Critical values (5%): " + "; ".join(
        f"case {c}: F I(0) {s['cv'][0.05]['F'][0]:.2f}, I(1) {s['cv'][0.05]['F'][1]:.2f}; "
        f"t I(0) {s['cv'][0.05]['t'][0]:.2f}, I(1) {s['cv'][0.05]['t'][1]:.2f}" for c, s in g["sims"].items()), ""]
    c = g["count"]
    L.append(f"Among the {g['clean']} clean specifications: level relation in {c['level relation']}, inconclusive in "
             f"{c['inconclusive']}, no level relation in {c['no level relation']}.")
    clean_lr = [r["long_run"][0] for r in g["rows"] if r["clean"]]
    if clean_lr:
        L.append(f"Long-run coefficient of {names[0]} across clean specifications: {min(clean_lr):.3f} to "
                 f"{max(clean_lr):.3f}.")
    for case, r in g["best_bic"].items():
        L.append(f"Lowest BIC, case {case}: ARDL({r['p']},{r['q']}), {r['decision']}, clean residuals: "
                 f"{'yes' if r['clean'] else 'no'}.")
    return "\n".join(L) + "\n"


# ---------------------------------------------------------------- power

def power(y, xs, p=1, q=1, case=3, reps=500, sim=None, seed=777):
    """Simulate from the estimated error-correction model with its own adjustment speed, long-run coefficients
    and error size (regressors: random walks with the observed step size), and count how often the bounds test
    at 5% finds the level relation that is there by construction."""
    est = uecm(y, xs, p, q, case)
    T, k = len(y), len(xs)
    sim = sim or simulate_bounds(T - max(p, q), k, p, q, case, reps=1000, seed=seed + 1)
    sd_e = math.sqrt(est["sse"] / (est["n"] - est["K"]))
    sd_x = [math.sqrt(sum((x[t] - x[t - 1]) ** 2 for t in range(1, T)) / (T - 1)) for x in xs]
    alpha, theta = est["pi_y"], est["long_run"]
    rng = random.Random(seed)
    hits = 0
    for _ in range(reps):
        X = [_walk(rng, T, s, x[0]) for s, x in zip(sd_x, xs)]
        yy = [y[0]]
        for t in range(1, T):
            gap = yy[-1] - sum(th * x[t - 1] for th, x in zip(theta, X)) - (y[0] - sum(th * x[0] for th, x in zip(theta, xs)))
            yy.append(yy[-1] + alpha * gap + sum(th * (x[t] - x[t - 1]) for th, x in zip(theta, X)) + rng.gauss(0, sd_e))
        e = uecm(yy, X, p, q, case)
        if bounds_decision(e["F"], e["t"], sim)[0] == "level relation":
            hits += 1
    return {"power": hits / reps, "alpha": alpha, "long_run": theta, "sd_e": sd_e, "reps": reps, "p": p, "q": q,
            "case": case}
