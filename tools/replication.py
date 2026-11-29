#!/usr/bin/env python3
"""Paper Replication Lab (PRL): how far the results of a paper hold, and by how much.

A replication ledger (replication.json) lists the paper's claims: each table cell, coefficient, statistic or
sentence that is to be checked, with the value the paper reports and its precision. Every attempt to check a
claim is added to the ledger with its level:

  reproduction      the authors' data and code, rerun in a clean environment
  reimplementation  the authors' data (or the same sources), new code written from the paper's text only
  reanalysis        the same data with other reasonable choices (sample, estimator, controls, clustering ...)
  extension         new data: other years, countries or vintages

This module compares each attempt with the original, gives it one of a fixed list of status words, summarizes
the reanalysis variants of each claim ("holds in k of n variants") and writes a report. Standard library only.

  python tools/replication.py init <ledger>                      start an empty ledger
  python tools/replication.py scan <paper.pdf|.tex|.txt> [--out draft.json]
                                                                 draft claims: numbers with standard errors and stars
  python tools/replication.py check <ledger>                     findings on the ledger (missing values, reasons ...)
  python tools/replication.py assess <ledger> [--out report.md] [--json assessment.json]
                                                                 compare, classify and summarize
"""
import argparse
import datetime as dt
import json
import math
import os
import re
import shutil
import statistics
import subprocess
import sys

LEVELS = ("reproduction", "reimplementation", "reanalysis", "extension")
KINDS = ("coefficient", "statistic", "share", "count", "text")

# Fixed status words for one attempt compared with the original value.
EXACT = "reproduced exactly"            # equal at the precision the paper reports
TOL = "reproduced within tolerance"     # relative difference within the ledger's tolerance
SAME = "same direction and significance"   # a text claim: the sentence holds in the replication
SIZE = "same sign and significance, different size"
SIG = "same sign, different significance"
SIGN = "opposite sign"
NOTREP = "not reproduced"               # a count, share or statistic outside the tolerance (no sign logic)
NOTTEST = "not tested"                  # with the reason
STATUSES = (EXACT, TOL, SAME, SIZE, SIG, SIGN, NOTREP, NOTTEST)
REPRODUCED = (EXACT, TOL, SAME)

# Root causes a gap can be attributed to (one per attempt that is not reproduced).
CAUSES = ("data vintage", "data not available", "sample definition", "undocumented step", "ambiguous description",
          "error in the original code", "typo in the paper", "software or version", "randomness or seed",
          "error in our attempt", "unknown")

# Wording a replication report must not use: it judges people or intent, or overstates.
BANNED = [(r"\bfraud\w*", "judges intent"), (r"\bfabricat\w*", "judges intent"), (r"\bmanipulat\w*", "judges intent"),
          (r"\bp-hack\w*", "judges intent"), (r"\bdishonest\w*", "judges intent"), (r"\bdebunk\w*", "overstates"),
          (r"\bfailed replication\b", "use the status words"), (r"\bthe paper is (wrong|false)\b", "use the status words"),
          (r"\bproves? that the (paper|authors?)\b", "overstates")]


def _today():
    return dt.date.today().isoformat()


# ------------------------------------------------------------------ ledger
def new_ledger():
    return {"format": "prl/1",
            "paper": {"title": "", "authors": "", "source": "", "version": "", "read": "", "type": "empirical"},
            "package": {"status": "not searched", "where": "", "searched": [], "not_searched": [], "date": ""},
            "settings": {"rel_tol": 0.05, "alpha": 0.05, "headline_only": False},
            "claims": []}


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def save(led, path):
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(led, f, indent=1, ensure_ascii=False)
        f.write("\n")


def check(led):
    """Findings: [{'level': 'error'|'warning', 'claim': id, 'text': ...}]."""
    out = []

    def f(level, cid, text):
        out.append({"level": level, "claim": cid, "text": text})

    p = led.get("paper", {})
    for k in ("title", "source", "version"):
        if not p.get(k):
            f("warning", "", f"paper.{k} is empty")
    pk = led.get("package", {})
    if pk.get("status") in (None, "", "not searched"):
        f("warning", "", "the replication package has not been searched for")
    elif not pk.get("not_searched"):
        f("warning", "", "package.not_searched is empty: list what could not be searched (an empty list is rarely true)")
    seen = set()
    for c in led.get("claims", []):
        cid = c.get("id", "?")
        if cid in seen:
            f("error", cid, "duplicate claim id")
        seen.add(cid)
        if c.get("kind") not in KINDS:
            f("error", cid, f"kind must be one of {', '.join(KINDS)}")
        if not c.get("location"):
            f("error", cid, "no location (table, column, row, page)")
        o = c.get("original", {})
        if c.get("kind") == "text":
            if not c.get("quote"):
                f("error", cid, "a text claim needs the quoted sentence")
            if o.get("sign") not in ("+", "-", None):
                f("error", cid, "original.sign must be '+' or '-'")
        elif not isinstance(o.get("value"), (int, float)):
            f("error", cid, "original.value is missing or not a number")
        elif "decimals" not in o:
            f("warning", cid, "original.decimals missing: 'reproduced exactly' cannot be judged")
        atts = c.get("attempts", [])
        if not atts and not c.get("not_tested_reason"):
            f("warning", cid, "no attempt and no reason why it was not tested")
        for i, a in enumerate(atts):
            tag = f"{cid} attempt {i + 1}"
            if a.get("level") not in LEVELS:
                f("error", tag, f"level must be one of {', '.join(LEVELS)}")
            if a.get("value") is None and not a.get("not_tested_reason"):
                f("error", tag, "no value and no not_tested_reason")
            if a.get("level") in ("reproduction", "reimplementation") and not a.get("environment"):
                f("warning", tag, "environment not recorded (software, versions, operating system)")
            if a.get("level") in ("reanalysis", "extension") and not a.get("label"):
                f("error", tag, "a reanalysis or extension needs a label saying what was changed")
            if a.get("cause") and a["cause"] not in CAUSES:
                f("error", tag, f"cause must be one of: {', '.join(CAUSES)}")
    return out


def lint(text):
    out = []
    for n, line in enumerate(text.splitlines(), 1):
        for pat, why in BANNED:
            m = re.search(pat, line, re.I)
            if m and not re.search(r"\b(no|not|never|without)\b[^.]*" + re.escape(m.group(0)), line, re.I):
                out.append({"line": n, "match": m.group(0), "why": why, "text": line.strip()[:160]})
    return out


# ------------------------------------------------------------------ comparison
def _z(alpha):
    return statistics.NormalDist().inv_cdf(1 - alpha / 2)


def _sig(v, se, alpha, stars=None):
    if se:
        return abs(v / se) > _z(alpha)
    if stars is not None:
        return len(stars) > 0
    return None


def compare(orig, att, kind, rel_tol=0.05, alpha=0.05):
    """Metrics and a status word for one attempt against the original."""
    if att.get("value") is None:
        return {"status": NOTTEST, "reason": att.get("not_tested_reason", "")}
    v = float(att["value"])
    if kind == "text":  # a directional sentence: sign and, if stated, significance
        want = orig.get("sign")
        same = (v > 0) == (want == "+") if want else None
        sr = _sig(v, att.get("se"), alpha)
        need_sig = orig.get("significant", False)
        if same is False:
            st = SIGN
        elif need_sig and sr is False:
            st = SIG
        else:
            st = SAME if same else NOTREP
        return {"status": st, "original": want, "replicated": v, "same_sign": same, "sig_original": need_sig or None,
                "sig_replicated": sr}
    o = float(orig["value"])
    m = {"original": o, "replicated": v, "difference": v - o}
    m["rel_diff"] = (v - o) / abs(o) if o else (0.0 if v == 0 else math.inf)
    m["ratio"] = v / o if o else None
    d = orig.get("decimals")
    m["equal_at_reported_precision"] = d is not None and round(v, d) == round(o, d)
    within = abs(m["rel_diff"]) <= rel_tol or (o == 0 and v == 0)
    if kind in ("count", "share", "statistic") and not orig.get("se"):
        m["status"] = EXACT if m["equal_at_reported_precision"] else (TOL if within else NOTREP)
        return m
    so, sr = orig.get("se"), att.get("se")
    m["same_sign"] = (v >= 0) == (o >= 0) if o else None
    m["sig_original"] = _sig(o, so, alpha, orig.get("stars"))
    m["sig_replicated"] = _sig(v, sr, alpha, att.get("stars"))
    z = _z(alpha)
    if so:
        m["in_original_ci"] = abs(v - o) <= z * so
    if so and sr:
        pooled = math.sqrt(so ** 2 + sr ** 2)
        m["z_difference"] = (v - o) / pooled
        # Prediction interval (Patil, Peng and Leek 2016): where an independent replication would fall
        m["in_prediction_interval"] = abs(v - o) <= z * pooled
    if m["equal_at_reported_precision"] and (d is None or orig.get("se") is None or sr is None
                                             or round(sr, d) == round(so, d)):
        st = EXACT
    elif within:
        st = TOL
    elif m["same_sign"] is False:
        st = SIGN
    elif None not in (m["sig_original"], m["sig_replicated"]) and m["sig_original"] != m["sig_replicated"]:
        st = SIG
    else:
        st = SIZE
    m["status"] = st
    return m


def holds(orig, att, kind, alpha):
    """Does the claim hold in this variant? Same sign, and significant if the original was."""
    if att.get("value") is None:
        return None
    v = float(att["value"])
    if kind == "text":
        want = orig.get("sign")
        ok = (v > 0) == (want == "+")
        if ok and orig.get("significant"):
            s = _sig(v, att.get("se"), alpha, att.get("stars"))
            ok = bool(s) if s is not None else ok
        return ok
    o = float(orig["value"])
    if kind in ("count", "share", "statistic") and not orig.get("se"):
        return None
    ok = (v >= 0) == (o >= 0)
    so = _sig(o, orig.get("se"), alpha, orig.get("stars"))
    if ok and so:
        s = _sig(v, att.get("se"), alpha, att.get("stars"))
        ok = bool(s) if s is not None else ok
    return ok


def _holds_word(k, n):
    if n == 0:
        return "no variants"
    if k == n:
        return f"holds in all {n} variants"
    if k == 0:
        return f"holds in none of {n} variants"
    return f"holds in {k} of {n} variants"


def assess(led):
    s = led.get("settings", {})
    tol, alpha = s.get("rel_tol", 0.05), s.get("alpha", 0.05)
    rows = []
    for c in led.get("claims", []):
        kind, orig = c.get("kind"), c.get("original", {})
        r = {"id": c["id"], "location": c.get("location", ""), "kind": kind, "headline": bool(c.get("headline")),
             "original": orig.get("value", orig.get("sign")), "levels": {}}
        if not c.get("attempts"):
            r["status"] = NOTTEST
            r["reason"] = c.get("not_tested_reason", "no attempt")
            rows.append(r)
            continue
        r["decimals"] = orig.get("decimals")
        for lev in LEVELS:
            atts = [a for a in c["attempts"] if a.get("level") == lev]
            if not atts:
                continue
            cmp = []
            for a in atts:
                m = compare(orig, a, kind, tol, alpha)
                m["label"] = a.get("label", "")
                m["cause"] = a.get("cause", "")
                m["holds"] = holds(orig, a, kind, alpha)
                cmp.append(m)
            entry = {"attempts": cmp}
            if lev in ("reanalysis", "extension"):
                hs = [m["holds"] for m in cmp if m.get("holds") is not None]
                ratios = [m["ratio"] for m in cmp if m.get("ratio") is not None]
                entry["holds_k"], entry["holds_n"] = sum(hs), len(hs)
                entry["summary"] = _holds_word(sum(hs), len(hs))
                if ratios:
                    entry["ratio_median"] = statistics.median(ratios)
                    entry["ratio_min"], entry["ratio_max"] = min(ratios), max(ratios)
            else:
                entry["status"] = cmp[-1]["status"]  # the last attempt at this level is the current one
            r["levels"][lev] = entry
        base = r["levels"].get("reproduction") or r["levels"].get("reimplementation")
        r["status"] = base["status"] if base else NOTTEST
        if not base:
            r["reason"] = c.get("not_tested_reason") or "no reproduction or reimplementation attempt"
        rows.append(r)
    return {"settings": {"rel_tol": tol, "alpha": alpha}, "claims": rows, "summary": summarize(rows)}


def summarize(rows):
    def block(rs):
        counts = {st: sum(1 for r in rs if r["status"] == st) for st in STATUSES}
        tested = [r for r in rs if r["status"] != NOTTEST]
        repro = sum(1 for r in tested if r["status"] in REPRODUCED)
        devs = []
        for r in tested:
            base = r["levels"].get("reproduction") or r["levels"].get("reimplementation")
            last = base["attempts"][-1] if base else {}
            if isinstance(last.get("rel_diff"), float) and math.isfinite(last["rel_diff"]):
                devs.append(abs(last["rel_diff"]))
        hk = sum(r["levels"][lv].get("holds_k", 0) for r in rs for lv in ("reanalysis", "extension") if lv in r["levels"])
        hn = sum(r["levels"][lv].get("holds_n", 0) for r in rs for lv in ("reanalysis", "extension") if lv in r["levels"])
        return {"claims": len(rs), "tested": len(tested), "reproduced": repro, "counts": counts,
                "median_abs_rel_diff": statistics.median(devs) if devs else None,
                "max_abs_rel_diff": max(devs) if devs else None, "variants_hold": hk, "variants": hn}
    return {"all": block(rows), "headline": block([r for r in rows if r["headline"]])}


# ------------------------------------------------------------------ report
def _fmt(x, nd=3):
    nd = 3 if nd is None else nd
    if x is None:
        return "—"
    if isinstance(x, bool):
        return "yes" if x else "no"
    if isinstance(x, float):
        if not math.isfinite(x):
            return "∞"
        if x.is_integer() and abs(x) >= 10:
            return str(int(x))
        return f"{x:.{nd}f}"
    return str(x)


def _pct(x):
    return "—" if x is None else f"{100 * x:.1f}%"


def report(led, a=None):
    a = a or assess(led)
    p, pk, S = led.get("paper", {}), led.get("package", {}), a["summary"]
    L = [f"# Replication report: {p.get('title') or 'untitled'}", ""]
    L += [f"- Paper: {p.get('authors', '')}, {p.get('source', '')} (version: {p.get('version') or 'not recorded'})",
          f"- Read: {p.get('read') or 'not recorded'}",
          f"- Replication package: {pk.get('status', 'not searched')}" + (f" ({pk['where']})" if pk.get("where") else ""),
          f"- Tolerance: relative difference up to {_pct(a['settings']['rel_tol'])}; significance level {a['settings']['alpha']}",
          f"- Assessed: {_today()}", ""]
    L += ["## Extent: how far the results hold", ""]
    for name, key in (("Headline claims", "headline"), ("All claims", "all")):
        b = S[key]
        if not b["claims"]:
            continue
        L.append(f"**{name}.** {b['reproduced']} of {b['tested']} tested claims reproduced (exactly or within tolerance); "
                 f"{b['claims'] - b['tested']} not tested."
                 + (f" Variants: the claim holds in {b['variants_hold']} of {b['variants']} reanalysis and extension variants."
                    if b["variants"] else ""))
        L.append("")
    L += ["| Status | Headline | All |", "|---|---:|---:|"]
    for st in STATUSES:
        L.append(f"| {st} | {S['headline']['counts'][st]} | {S['all']['counts'][st]} |")
    L += ["", "## Size: by how much", ""]
    b = S["all"]
    L.append(f"Median absolute relative difference (reproduction or reimplementation): {_pct(b['median_abs_rel_diff'])}; "
             f"largest: {_pct(b['max_abs_rel_diff'])}.")
    L += ["", "| Claim | Location | Original | Replicated | Rel. diff. | Ratio | Same sign | Sig. orig./repl. | In orig. CI | Status | Cause |",
          "|---|---|---:|---:|---:|---:|:-:|:-:|:-:|---|---|"]
    L.insert(len(L) - 2, "Relative difference is (replicated - original) / |original|: for a negative coefficient a negative "
             "difference means a larger effect in absolute value; the ratio replicated / original is above 1 when the effect is larger.\n")
    for r in a["claims"]:
        base = r["levels"].get("reproduction") or r["levels"].get("reimplementation")
        if not base:
            L.append(f"| {r['id']}{' ★' if r['headline'] else ''} | {r['location']} | {_fmt(r['original'])} | — | — | — | — | — | — | "
                     f"{r['status']}: {r.get('reason', '')} | |")
            continue
        m = base["attempts"][-1]
        sig = f"{_fmt(m.get('sig_original'))}/{_fmt(m.get('sig_replicated'))}" if "sig_original" in m else "—"
        nd = r.get("decimals")
        L.append(f"| {r['id']}{' ★' if r['headline'] else ''} | {r['location']} | {_fmt(m.get('original', r['original']), nd)} | "
                 f"{_fmt(m.get('replicated'), nd)} | {_pct(m.get('rel_diff')) if isinstance(m.get('rel_diff'), float) else '—'} | "
                 f"{_fmt(m.get('ratio'))} | {_fmt(m.get('same_sign'))} | {sig} | {_fmt(m.get('in_original_ci'))} | {m['status']} | {m.get('cause', '')} |")
    var = [(r, lv) for r in a["claims"] for lv in ("reanalysis", "extension") if lv in r["levels"]]
    if var:
        L += ["", "## Robustness: reanalysis and extension", "",
              "| Claim | Level | Result | Median ratio | Range of ratios |", "|---|---|---|---:|---|"]
        for r, lv in var:
            e = r["levels"][lv]
            rng = f"{_fmt(e.get('ratio_min'))} to {_fmt(e.get('ratio_max'))}" if "ratio_min" in e else "—"
            L.append(f"| {r['id']} | {lv} | {e['summary']} | {_fmt(e.get('ratio_median'))} | {rng} |")
        L += ["", "Variants:", ""]
        for r, lv in var:
            for m in r["levels"][lv]["attempts"]:
                L.append(f"- {r['id']} ({lv}) {m.get('label', '')}: {_fmt(m.get('replicated'))}"
                         f" — {'holds' if m.get('holds') else 'does not hold' if m.get('holds') is False else 'not judged'}")
    L += ["", "## What was not tested", ""]
    nt = [r for r in a["claims"] if r["status"] == NOTTEST]
    L += [f"- {r['id']} ({r['location']}): {r.get('reason', '')}" for r in nt] or ["- Every listed claim was tested."]
    L += ["", "## Replication package: searched and not searched", ""]
    L += [f"- Searched: {x}" for x in pk.get("searched", [])] or ["- Searched: nothing recorded"]
    L += [f"- Not searched: {x}" for x in pk.get("not_searched", [])] or ["- Not searched: nothing recorded"]
    L += ["", "## Reading this report", "",
          "Status words: *reproduced exactly* (equal at the precision the paper reports), *reproduced within tolerance*, "
          "*same direction and significance* (for sentences), *same sign and significance, different size*, *same sign, different significance*, *opposite sign*, "
          "*not reproduced* (for counts, shares and statistics) and *not tested* (with the reason). A gap is a "
          "difference between two computations, with its most likely cause; it is not a judgment of the authors. "
          "Claims marked ★ are the paper's headline results.", ""]
    return "\n".join(L)


# ------------------------------------------------------------------ scanning a paper for draft claims
NUM = r"[-−–]?\d+(?:\.\d+)?"
CELL = re.compile(rf"(?<![\w.])({NUM})(\*{{1,3}})?\s*[\s&]*\(\s*({NUM})\s*\)")
SE_LINE = re.compile(rf"^\s*(?:\(\s*{NUM}\s*\)\s*[&\s]*)+\\*\\*?\s*$")


def pdf_text(path):
    """Text of a PDF, page by page: pdftotext (layout) if installed, else pypdf, else PyMuPDF."""
    exe = shutil.which("pdftotext")
    if exe:
        r = subprocess.run([exe, "-layout", path, "-"], capture_output=True)
        if r.returncode == 0:
            return r.stdout.decode("utf-8", "replace").split("\f")
    try:
        import pypdf
        return [pg.extract_text() or "" for pg in pypdf.PdfReader(path).pages]
    except ImportError:
        pass
    try:
        import fitz
        return [pg.get_text() for pg in fitz.open(path)]
    except ImportError:
        raise RuntimeError("no PDF text extractor: install poppler (pdftotext) or pip install pypdf")


def _n(s):
    return float(s.replace("−", "-").replace("–", "-"))


def scan(path):
    """Draft claims from a paper: coefficients with stars and a standard error in parentheses, on the same line
    or the next line (the usual table layouts). A draft for a person or an agent to confirm, never final."""
    if path.lower().endswith(".pdf"):
        pages = pdf_text(path)
    else:
        with open(path, encoding="utf-8", errors="replace") as f:
            pages = f.read().split("\f")
    drafts = []
    for pno, page in enumerate(pages, 1):
        lines = page.splitlines()
        tables = [ln for ln in lines if re.match(r"\s*Table\s+[A-Z]?\d+", ln)]
        for i, ln in enumerate(lines):
            found = [(m.group(1), m.group(2) or "", m.group(3)) for m in CELL.finditer(ln)]
            if not found and i + 1 < len(lines):
                ses = re.findall(rf"\(\s*({NUM})\s*\)", lines[i + 1])
                coefs = re.findall(rf"(?<![\w.(])({NUM})(\*{{0,3}})(?![\w.)])", ln)
                if ses and len(ses) == len(coefs) and re.fullmatch(r"[\s(\d.)\-−–&\\]*", lines[i + 1]):
                    found = [(c, st, s) for (c, st), s in zip(coefs, ses)]
            label = re.split(r"\s{2,}|&", ln.strip())[0].strip() if found else ""
            for col, (c, stars, se) in enumerate(found, 1):
                try:
                    v, s = _n(c), _n(se)
                except ValueError:
                    continue
                if ("." not in se and (1800 <= s <= 2100 or "." not in c)) or ("." not in c and not stars):
                    continue   # a year, a reference such as "7 (2012)" or a count such as "100 (0.024)"
                dec = len(c.split(".")[1]) if "." in c else 0
                drafts.append({"id": f"p{pno}.l{i + 1}.c{col}", "kind": "coefficient", "printed": f"{c}{stars} ({se})",
                               "location": f"page {pno}, line {i + 1}, column {col}" + (f" ({tables[-1].strip()[:60]})" if tables else ""),
                               "row_label": label[:60], "headline": False,
                               "original": {"value": v, "se": s, "decimals": dec, "stars": stars},
                               "attempts": [], "draft": True})
    return drafts


# ------------------------------------------------------------------ protocol operations (esp/1)
def register(api):
    op, ok, E = api.op, api.ok, api.OpError
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

    def _abs(p):
        return p if os.path.isabs(p) else os.path.join(root, p)

    api.code(821, "replication_ledger_error", "the replication ledger has an error (a missing value, location, level or label)")
    api.code(822, "replication_ledger_warning", "the replication ledger has a warning (no environment, no reason, package not searched)")
    api.code(823, "replication_wording", "a replication text uses wording it must not (judging intent, overstating)")
    api.code(824, "no_pdf_text", "the paper's text could not be extracted")

    @op("prl.scan", "draft claims from a paper (coefficients with stars and standard errors); a draft to confirm", {
        "path": "str paper (.pdf, .tex or .txt)"}, group="prl")
    def _scan(a, ctx):
        try:
            d = scan(_abs(a["path"]))
        except RuntimeError as x:
            raise E(824, str(x))
        return ok({"drafts": d, "n": len(d)})

    @op("prl.check", "findings on a replication ledger", {"path": "str replication.json"}, group="prl")
    def _check(a, ctx):
        fs = check(load(_abs(a["path"])))
        e = [[821, x["claim"], x["text"]] for x in fs if x["level"] == "error"]
        w = [[822, x["claim"], x["text"]] for x in fs if x["level"] != "error"]
        return ok({"findings": fs, "pass": not e}, e=e or None, w=w or None)

    @op("prl.assess", "compare every attempt with the original, classify, summarize how far and by how much results hold", {
        "path": "str replication.json", "out": "str? write the Markdown report here"}, group="prl")
    def _assess(a, ctx):
        led = load(_abs(a["path"]))
        res = assess(led)
        if a.get("out"):
            with open(_abs(a["out"]), "w", encoding="utf-8", newline="\n") as f:
                f.write(report(led, res))
        return ok({"summary": res["summary"], "claims": res["claims"]})

    @op("prl.lint", "wording a replication report must not use", {"path": "str? a text file", "text": "str? or the text"},
        group="prl")
    def _lint(a, ctx):
        text = a.get("text")
        if text is None:
            if not a.get("path"):
                raise E(102, "give 'path' or 'text'")
            with open(_abs(a["path"]), encoding="utf-8") as f:
                text = f.read()
        fs = lint(text)
        return ok({"findings": fs}, w=[[823, "", str(x["line"]), x["match"]] for x in fs] or None)

    return api


# ------------------------------------------------------------------ command line
def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("init"); s.add_argument("ledger")
    s = sub.add_parser("scan"); s.add_argument("paper"); s.add_argument("--out")
    s = sub.add_parser("check"); s.add_argument("ledger")
    s = sub.add_parser("assess"); s.add_argument("ledger"); s.add_argument("--out"); s.add_argument("--json")
    s = sub.add_parser("lint"); s.add_argument("path")
    a = ap.parse_args(argv)
    if a.cmd == "init":
        if os.path.exists(a.ledger):
            print(f"{a.ledger} exists; not overwritten"); return 1
        save(new_ledger(), a.ledger); print(f"wrote {a.ledger}"); return 0
    if a.cmd == "scan":
        d = scan(a.paper)
        if a.out:
            save({**new_ledger(), "claims": d}, a.out)
            print(f"{len(d)} draft claims written to {a.out} (confirm each against the paper)")
        else:
            for c in d:
                o = c["original"]
                print(f"{c['location']:<60} {c['row_label'][:25]:<25} {c['printed']}")
        return 0
    if a.cmd == "check":
        fs = check(load(a.ledger))
        for x in fs:
            print(f"{x['level']:<8} {x['claim']:<20} {x['text']}")
        print(f"{sum(x['level'] == 'error' for x in fs)} errors, {sum(x['level'] != 'error' for x in fs)} warnings")
        return 1 if any(x["level"] == "error" for x in fs) else 0
    if a.cmd == "assess":
        led = load(a.ledger)
        res = assess(led)
        txt = report(led, res)
        if a.out:
            with open(a.out, "w", encoding="utf-8", newline="\n") as f:
                f.write(txt)
        if a.json:
            with open(a.json, "w", encoding="utf-8", newline="\n") as f:
                json.dump(res, f, indent=1, default=str)
        if not a.out:
            print(txt)
        else:
            b = res["summary"]["all"]
            print(f"{b['reproduced']} of {b['tested']} tested claims reproduced; report in {a.out}")
        return 0
    if a.cmd == "lint":
        with open(a.path, encoding="utf-8") as f:
            fs = lint(f.read())
        for x in fs:
            print(f"line {x['line']}: '{x['match']}' ({x['why']}): {x['text']}")
        return 1 if fs else 0


if __name__ == "__main__":
    sys.exit(main())
