#!/usr/bin/env python3
"""Econometric model audit (/audit-econometrics, also /roast-my-model) and plain-language checks (/explain-results).

An audit ledger (econometric-audit.json) lists every condition an estimator needs (docs/audit/estimators.json),
each with a status and the evidence for it, and the claims the write-up makes, each with the conditions it
relies on. The verdict is set by rule, not by judgment:

  PASS, FAIL          need evidence: the test, its result, and a file with the output
  NOT CHECKED         needs a reason; a required condition not checked blocks acceptance
  NOT APPLICABLE      needs a reason

  any required condition FAIL          -> REJECTED
  any required condition NOT CHECKED   -> NOT ACCEPTED (unchecked)
  an advisory condition FAIL           -> ACCEPTED WITH CAVEATS
  otherwise                            -> ACCEPTED

A claim is SUPPORTED only when every condition it relies on passed (or does not apply).

`diagnose` runs the residual tests itself (Ljung-Box, Breusch-Godfrey, Durbin-Watson, Jarque-Bera, ARCH LM), so a
statement such as "the residuals are fine" always has numbers behind it. `wording` flags sentences that say more
than the estimates do. Standard library only.

  python tools/econ_audit.py list
  python tools/econ_audit.py start <estimator> --model <name> [--out ledger.json]
  python tools/econ_audit.py diagnose <residuals.csv> [--column e] [--regressors x1,x2] [--lags 1,2,4] [--out file]
  python tools/econ_audit.py report <ledger.json> [--out report.md]
  python tools/econ_audit.py wording <text.md> [--design causal|descriptive] [--ledger ledger.json]
"""
import argparse
import csv
import json
import math
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
CHECKLISTS = os.path.join("docs", "audit", "estimators.json")
STATUSES = ("PASS", "FAIL", "NOT CHECKED", "NOT APPLICABLE")
ALPHA = 0.05


def _read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def checklists(root=ROOT):
    return json.loads(_read(os.path.join(root, CHECKLISTS)))


def resolve(estimator, root=ROOT):
    c = checklists(root)
    key = c["aliases"].get(estimator, estimator)
    if key not in c["estimators"]:
        raise SystemExit(f"unknown estimator '{estimator}'; known: {', '.join(sorted(c['estimators']))}")
    return key


# ---------------------------------------------------------------- statistics (standard library)

def _gammq(a, x):
    """Regularized upper incomplete gamma Q(a, x)."""
    if x <= 0:
        return 1.0
    gln = math.lgamma(a)
    if x < a + 1:                       # series for P, then 1 - P
        ap, s, d = a, 1.0 / a, 1.0 / a
        for _ in range(1000):
            ap += 1
            d *= x / ap
            s += d
            if abs(d) < abs(s) * 1e-15:
                break
        return max(0.0, 1.0 - s * math.exp(-x + a * math.log(x) - gln))
    b, c, d = x + 1 - a, 1e300, 1.0 / (x + 1 - a)   # continued fraction (Lentz)
    h = d
    for i in range(1, 1000):
        an = -i * (i - a)
        b += 2
        d = an * d + b
        d = 1e-300 if abs(d) < 1e-300 else d
        c = b + an / c
        c = 1e-300 if abs(c) < 1e-300 else c
        d = 1.0 / d
        h *= d * c
        if abs(d * c - 1) < 1e-15:
            break
    return math.exp(-x + a * math.log(x) - gln) * h


def chi2_sf(x, df):
    return _gammq(df / 2.0, x / 2.0)


def _solve(a, b):
    """Solve a x = b (a square, list of lists) by Gaussian elimination with partial pivoting."""
    n = len(a)
    m = [row[:] + [b[i]] for i, row in enumerate(a)]
    for col in range(n):
        piv = max(range(col, n), key=lambda r: abs(m[r][col]))
        if abs(m[piv][col]) < 1e-12:
            raise ValueError("regressors are collinear")
        m[col], m[piv] = m[piv], m[col]
        for r in range(n):
            if r != col:
                f = m[r][col] / m[col][col]
                for k in range(col, n + 1):
                    m[r][k] -= f * m[col][k]
    return [m[i][n] / m[i][i] for i in range(n)]


def r_squared(y, cols):
    """R-squared of y on the columns (a constant is added)."""
    X = [[1.0] + [c[t] for c in cols] for t in range(len(y))]
    k = len(X[0])
    xtx = [[sum(X[t][i] * X[t][j] for t in range(len(y))) for j in range(k)] for i in range(k)]
    xty = [sum(X[t][i] * y[t] for t in range(len(y))) for i in range(k)]
    beta = _solve(xtx, xty)
    fit = [sum(b * x for b, x in zip(beta, row)) for row in X]
    ybar = sum(y) / len(y)
    sst = sum((v - ybar) ** 2 for v in y)
    sse = sum((v - f) ** 2 for v, f in zip(y, fit))
    return 1 - sse / sst if sst > 0 else 0.0


def ljung_box(e, h):
    n = len(e)
    m = sum(e) / n
    d = [v - m for v in e]
    c0 = sum(v * v for v in d)
    q = sum((sum(d[t] * d[t - k] for t in range(k, n)) / c0) ** 2 / (n - k) for k in range(1, h + 1))
    q *= n * (n + 2)
    return q, chi2_sf(q, h)


def breusch_godfrey(e, p, regressors=()):
    """LM = n R^2 of e on the regressors and p lags of e (missing lags set to zero)."""
    n = len(e)
    lags = [[0.0] * k + e[:n - k] for k in range(1, p + 1)]
    lm = n * r_squared(e, list(regressors) + lags)
    return lm, chi2_sf(lm, p)


def durbin_watson(e):
    return sum((e[t] - e[t - 1]) ** 2 for t in range(1, len(e))) / sum(v * v for v in e)


def jarque_bera(e):
    n = len(e)
    m = sum(e) / n
    m2 = sum((v - m) ** 2 for v in e) / n
    s = sum((v - m) ** 3 for v in e) / n / m2 ** 1.5
    k = sum((v - m) ** 4 for v in e) / n / m2 ** 2
    jb = n / 6.0 * (s * s + (k - 3) ** 2 / 4.0)
    return jb, math.exp(-jb / 2.0)


def arch_lm(e, p):
    sq = [v * v for v in e]
    y = sq[p:]
    lags = [sq[p - k:len(sq) - k] for k in range(1, p + 1)]
    lm = len(y) * r_squared(y, lags)
    return lm, chi2_sf(lm, p)


def read_columns(path):
    with open(path, encoding="utf-8", newline="") as f:
        rows = list(csv.reader(f))
    head, body = rows[0], [r for r in rows[1:] if any(c.strip() for c in r)]
    cols = {}
    for i, name in enumerate(head):
        try:
            cols[name.strip()] = [float(r[i]) for r in body]
        except (ValueError, IndexError):
            continue
    return cols


def diagnose(e, lags=(1, 2, 4), regressors=()):
    """All residual tests; each row: test, lags, statistic, p-value, verdict at 5 percent."""
    rows = []
    for h in lags:
        q, p = ljung_box(e, h)
        rows.append(("Ljung-Box (no autocorrelation)", h, q, p))
    for h in lags:
        lm, p = breusch_godfrey(e, h, regressors)
        rows.append(("Breusch-Godfrey LM (no autocorrelation)", h, lm, p))
    for h in lags[:1] + lags[-1:] if len(lags) > 1 else lags:
        lm, p = arch_lm(e, h)
        rows.append(("ARCH LM (no ARCH)", h, lm, p))
    jb, p = jarque_bera(e)
    rows.append(("Jarque-Bera (normality)", None, jb, p))
    out = [{"test": t, "lags": h, "statistic": round(s, 4), "p_value": round(p, 4),
            "verdict": "REJECTED at 5%" if p < ALPHA else "not rejected at 5%"} for t, h, s, p in rows]
    return {"n": len(e), "durbin_watson": round(durbin_watson(e), 4), "tests": out,
            "autocorrelation": any(r["p_value"] < ALPHA for r in out if "autocorrelation" in r["test"])}


def diagnose_text(d, source):
    lines = [f"Residual diagnostics for {source} (n = {d['n']}), computed by tools/econ_audit.py", "",
             f"Durbin-Watson: {d['durbin_watson']} (about 2 means no first-order autocorrelation)", "",
             "| Test (null hypothesis) | Lags | Statistic | p-value | Verdict |", "|---|---|---|---|---|"]
    for r in d["tests"]:
        lines.append(f"| {r['test']} | {r['lags'] if r['lags'] is not None else ''} | {r['statistic']} | "
                     f"{r['p_value']} | {r['verdict']} |")
    lines += ["", "AUTOCORRELATION FOUND: the standard errors, and with a lagged dependent variable the coefficients, "
              "cannot be used as they are." if d["autocorrelation"] else "No autocorrelation found at the lags tested."]
    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------- audit ledger

def start(estimator, model, root=ROOT):
    c = checklists(root)
    key = resolve(estimator, root)
    est = c["estimators"][key]
    conds = []
    for group, items in (("common", c["common"]), (key, est["conditions"])):
        for it in items:
            conds.append({"id": it["id"] if group == "common" else f"{key}.{it['id']}", "condition": it["condition"],
                          "required": it["required"], "breaks": it["breaks"], "how": it["how"],
                          "status": "NOT CHECKED", "reason": "not yet checked", "evidence": {}})
    return {"model": model, "estimator": key, "estimator_name": est["name"], "conditions": conds, "claims": [],
            "verdict": ""}


def _evidence_file(ev, base):
    out = (ev or {}).get("output", "")
    return out and (os.path.exists(os.path.join(base, out)) or os.path.exists(out))


def assess(ledger, base="."):
    """Return (verdict, findings, claim statuses). Findings are problems with the ledger itself."""
    findings = []
    conds = {c["id"]: c for c in ledger.get("conditions", [])}
    for cid, c in conds.items():
        st = c.get("status", "")
        if st not in STATUSES:
            findings.append(f"{cid}: status '{st}' is not one of {', '.join(STATUSES)}")
            continue
        ev = c.get("evidence") or {}
        if st in ("PASS", "FAIL"):
            if not ev.get("test") or not ev.get("result"):
                findings.append(f"{cid}: {st} without evidence (the test and its result)")
            elif not _evidence_file(ev, base):
                findings.append(f"{cid}: {st} without an output file to back it (evidence.output)")
        elif not (c.get("reason") or "").strip() or (st == "NOT APPLICABLE" and c.get("reason") == "not yet checked"):
            findings.append(f"{cid}: {st} without a reason")
    bad = [cid for cid, c in conds.items() if c.get("status") == "PASS" and
           any(f.startswith(cid + ":") for f in findings)]
    def eff(cid):   # a PASS without evidence counts as not checked
        st = conds[cid].get("status")
        return "NOT CHECKED" if cid in bad or st not in STATUSES else st
    req_fail = [cid for cid, c in conds.items() if c.get("required") and eff(cid) == "FAIL"]
    req_open = [cid for cid, c in conds.items() if c.get("required") and eff(cid) == "NOT CHECKED"]
    adv_fail = [cid for cid, c in conds.items() if not c.get("required") and eff(cid) == "FAIL"]
    if req_fail:
        verdict = "REJECTED: " + ", ".join(req_fail)
    elif req_open:
        verdict = "NOT ACCEPTED (unchecked): " + ", ".join(req_open)
    elif adv_fail:
        verdict = "ACCEPTED WITH CAVEATS: " + ", ".join(adv_fail)
    else:
        verdict = "ACCEPTED"
    claims = []
    if not ledger.get("claims"):
        findings.append("no claims listed: write down what the model is said to show")
    for i, cl in enumerate(ledger.get("claims", []), 1):
        rel = cl.get("relies_on") or []
        unknown = [r for r in rel if r not in conds]
        if not rel:
            findings.append(f"claim {i}: names no conditions it relies on")
        if unknown:
            findings.append(f"claim {i}: unknown conditions {', '.join(unknown)}")
        known = [r for r in rel if r in conds]
        if any(eff(r) == "FAIL" for r in known):
            s = "NOT SUPPORTED"
        elif not rel or unknown or any(eff(r) == "NOT CHECKED" for r in known):
            s = "UNVERIFIED"
        else:
            s = "SUPPORTED"
        claims.append((cl.get("text", ""), s, rel))
    stated = (ledger.get("verdict") or "").strip()
    if stated and stated.split(":")[0] != verdict.split(":")[0]:
        findings.append(f"the ledger states '{stated}' but the rules give '{verdict}'")
    return verdict, findings, claims


def report(ledger, base="."):
    verdict, findings, claims = assess(ledger, base)
    L = [f"# Econometric audit: {ledger.get('model', '')}", "",
         f"**Estimator:** {ledger.get('estimator_name', ledger.get('estimator', ''))}", "",
         f"**Verdict (set by rule):** {verdict}", "", "## Claims", "",
         "| Claim | Status | Relies on |", "|---|---|---|"]
    L += [f"| {t} | {s} | {', '.join(r)} |" for t, s, r in claims] or ["| (none listed) | | |"]
    L += ["", "## Conditions", "", "| Condition | Required | Status | Evidence or reason |", "|---|---|---|---|"]
    for c in ledger.get("conditions", []):
        ev = c.get("evidence") or {}
        what = (f"{ev.get('test', '')}: {ev.get('result', '')} ({ev.get('output', '')})"
                if c.get("status") in ("PASS", "FAIL") else c.get("reason", ""))
        L.append(f"| `{c['id']}` {c['condition']} | {'yes' if c.get('required') else 'no'} | "
                 f"{c.get('status', '')} | {what} |")
    if findings:
        L += ["", "## Problems with the audit itself", ""] + [f"- {f}" for f in findings]
    return "\n".join(L) + "\n", verdict, findings


# ---------------------------------------------------------------- wording

CAUSAL = re.compile(r"\b(caus(e|es|ed|ing)|causal(ly)?|leads? to|led to|drives?|driven by|impact of|effect of|"
                    r"results? in)\b", re.I)
RULES = [
    (re.compile(r"\b(prove[sd]?|proof|confirm(s|ed)?|demonstrate[sd]?)\b", re.I),
     "estimates do not prove or confirm; say what they are consistent with, and under which assumptions"),
    (re.compile(r"\bno (significant )?(effect|impact|relationship|relation)\b", re.I),
     "an insignificant estimate is not evidence of no effect: give the estimate and its interval"),
    (re.compile(r"\b(\d+(\.\d+)?\s?%|percent) (chance|probability) that\b|probability that the (null|hypothesis|result|effect)",
                re.I), "a p-value is not the probability that a hypothesis is true"),
    (re.compile(r"\b(highly|very|marginally|strongly|weakly) significant\b", re.I),
     "significance is not strength: give the size of the effect in units and its interval"),
    (re.compile(r"\bR(-| )?squared\b.*\b(high|good|strong|excellent|validat)|\b(high|good|strong) R(-| )?squared\b", re.I),
     "a high R-squared does not show the model is valid (trending series give high R-squared spuriously)"),
    (re.compile(r"\blong[- ]run (relationship|relation|equilibrium)\b", re.I),
     "a long-run relation needs the cointegration or bounds test and the residual checks to have passed"),
]


def wording(text, design="unknown", verdict=None):
    out = []
    if verdict and not verdict.startswith("ACCEPTED"):
        out.append((0, "the audit verdict is '" + verdict + "': every result statement needs that caveat"))
    for i, line in enumerate(text.splitlines(), 1):
        if CAUSAL.search(line) and design != "causal":
            out.append((i, "causal wording; the design is " + ("not causal" if design == "descriptive" else
                                                             "not stated") + ": say 'is associated with', or state "
                                                             "the assumption that makes it causal"))
        if re.search(r"\bsignifican", line, re.I) and not re.search(r"\d", line):
            out.append((i, "'significant' with no number: give the estimate in units, its interval, and say "
                           "whether 'significant' means statistical or economic significance"))
        for pat, msg in RULES:
            if pat.search(line):
                out.append((i, msg))
    return out


# ---------------------------------------------------------------- command line

def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("list")
    s = sub.add_parser("start")
    s.add_argument("estimator")
    s.add_argument("--model", required=True)
    s.add_argument("--out")
    d = sub.add_parser("diagnose")
    d.add_argument("csv")
    d.add_argument("--column")
    d.add_argument("--regressors", default="")
    d.add_argument("--lags", default="1,2,4")
    d.add_argument("--out")
    r = sub.add_parser("report")
    r.add_argument("ledger")
    r.add_argument("--out")
    w = sub.add_parser("wording")
    w.add_argument("text")
    w.add_argument("--design", choices=("causal", "descriptive", "unknown"), default="unknown")
    w.add_argument("--ledger")
    a = ap.parse_args(argv)

    if a.cmd == "list":
        c = checklists()
        for k, v in sorted(c["estimators"].items()):
            req = sum(1 for x in v["conditions"] if x["required"])
            print(f"{k:18} {v['name']} ({len(v['conditions'])} conditions, {req} required)")
        print("aliases: " + ", ".join(f"{k}={v}" for k, v in sorted(c["aliases"].items())))
        return 0
    if a.cmd == "start":
        led = start(a.estimator, a.model)
        out = a.out or os.path.join("validation", a.model, "econometric-audit.json")
        if os.path.exists(out):
            raise SystemExit(f"{out} exists; not overwritten")
        os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
        with open(out, "w", encoding="utf-8") as f:
            json.dump(led, f, indent=2)
        print(f"wrote {out}: {len(led['conditions'])} conditions, all NOT CHECKED")
        return 0
    if a.cmd == "diagnose":
        cols = read_columns(a.csv)
        if not cols:
            raise SystemExit("no numeric column found")
        name = a.column or next(iter(cols))
        if name not in cols:
            raise SystemExit(f"column '{name}' not found; numeric columns: {', '.join(cols)}")
        regs = [cols[x] for x in a.regressors.split(",") if x]
        lags = tuple(int(x) for x in a.lags.split(","))
        res = diagnose(cols[name], lags, regs)
        text = diagnose_text(res, f"{a.csv}:{name}")
        if a.out:
            with open(a.out, "w", encoding="utf-8") as f:
                f.write(text)
        print(text)
        return 1 if res["autocorrelation"] else 0
    if a.cmd == "report":
        led = json.loads(_read(a.ledger))
        text, verdict, findings = report(led, os.path.dirname(os.path.abspath(a.ledger)))
        out = a.out or os.path.join(os.path.dirname(a.ledger), "econometric-audit.md")
        with open(out, "w", encoding="utf-8") as f:
            f.write(text)
        print(f"verdict: {verdict}")
        for x in findings:
            print("problem: " + x)
        print(f"wrote {out}")
        return 1 if findings else 0
    if a.cmd == "wording":
        verdict = None
        if a.ledger:
            led = json.loads(_read(a.ledger))
            verdict = assess(led, os.path.dirname(os.path.abspath(a.ledger)))[0]
        hits = wording(_read(a.text), a.design, verdict)
        for i, msg in hits:
            print(f"{a.text}:{i}: {msg}" if i else msg)
        print(f"{len(hits)} finding(s)")
        return 1 if hits else 0


if __name__ == "__main__":
    sys.exit(main())
