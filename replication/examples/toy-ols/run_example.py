"""Runs the whole toy replication: the claims as printed in paper/paper.tex, the authors' code (reproduction),
the reimplementation from the text, four reanalysis variants fixed in advance, then the assessment.

  python replication/examples/toy-ols/run_example.py [output folder]

Writes replication.json, assessment.json and report.md to the output folder (default: this folder).
"""
import contextlib
import io
import json
import os
import platform
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path[:0] = [os.path.join(ROOT, "tools"), os.path.join(HERE, "authors_code"), os.path.join(HERE, "reimplementation")]
import replication as R  # noqa: E402
import estimate  # noqa: E402  (the authors' code)
import reimplement as RE  # noqa: E402

ENV = f"Python {platform.python_version()}, {platform.system()}"
DATA = os.path.join(HERE, "data", "data.csv")


def main(out):
    os.makedirs(out, exist_ok=True)
    if not os.path.exists(DATA):
        with contextlib.redirect_stdout(io.StringIO()):
            import runpy
            runpy.run_path(os.path.join(HERE, "data", "make_data.py"))
    led = R.new_ledger()
    led["paper"] = {"title": "A toy paper for the Paper Replication Lab", "authors": "Fictitious authors",
                    "source": "replication/examples/toy-ols/paper/paper.tex", "version": "Version 1",
                    "read": "whole paper", "type": "empirical"}
    led["package"] = {"status": "found", "where": "authors_code/ and data/ in this folder",
                      "searched": ["the example folder"], "not_searched": ["outside sources (the paper is fictitious)"],
                      "date": R._today()}

    def coef(cid, loc, v, se, stars, headline=False):
        return {"id": cid, "kind": "coefficient", "location": loc, "headline": headline,
                "original": {"value": v, "se": se, "decimals": 3, "stars": stars}, "attempts": []}

    C = {c["id"]: c for c in [
        coef("T1.c1.x", "Table 1, column (1), row x", 0.620, 0.087, "***", True),
        coef("T1.c2.x", "Table 1, column (2), row x", 0.557, 0.100, "***", True),
        coef("T1.c2.z", "Table 1, column (2), row z", 0.084, 0.091, ""),
        coef("T1.c3.x", "Table 1, column (3), row x", 0.681, 0.121, "***"),
        {"id": "T1.c3.N", "kind": "count", "location": "Table 1, column (3), row N", "original": {"value": 225, "decimals": 0},
         "attempts": []},
        {"id": "S.conclusion", "kind": "text", "location": "Abstract and Conclusion", "headline": True,
         "quote": "The effect of x is positive and significant in all specifications.",
         "original": {"sign": "+", "significant": True}, "attempts": []},
    ]}

    # Reproduction: the authors' code, unchanged
    d = RE.load(DATA)
    y = [r["y"] for r in d]
    b1, s1, _ = estimate.ols(y, [[1, r["x"]] for r in d])
    b2, s2, _ = estimate.ols(y, [[1, r["x"], r["z"]] for r in d])
    sub = [r for r in d if r["year"] <= 2014]
    b3, s3, n3 = estimate.ols([r["y"] for r in sub], [[1, r["x"], r["z"]] for r in sub])
    rep = lambda v, se, **k: {"level": "reproduction", "label": "authors' code, unchanged", "value": v, "se": se,
                              "environment": ENV, **k}
    C["T1.c1.x"]["attempts"].append(rep(b1[1], s1[1]))
    C["T1.c2.x"]["attempts"].append(rep(b2[1], s2[1], cause="typo in the paper",
                                        note="0.575 computed, 0.557 printed: transposed digits"))
    C["T1.c2.z"]["attempts"].append(rep(b2[2], s2[2]))
    C["T1.c3.x"]["attempts"].append(rep(b3[1], s3[1], cause="unknown",
                                        note="the code gives 0.612; the printed 0.681 could not be obtained from it"))
    C["T1.c3.N"]["attempts"].append(rep(n3, None))
    C["S.conclusion"]["attempts"].append(rep(b2[1], s2[1], label="column (2), authors' code"))

    # Reimplementation from the text only
    imp = lambda v, se, **k: {"level": "reimplementation", "label": "from the text (partialling out)", "value": v,
                              "se": se, "environment": ENV, **k}
    C["T1.c1.x"]["attempts"].append(imp(*RE.coef(d)[:2]))
    C["T1.c2.x"]["attempts"].append(imp(*RE.coef(d, controls=("z",))[:2], cause="typo in the paper"))
    first15 = [r for r in d if r["year"] < 2015]
    C["T1.c3.x"]["attempts"].append(imp(*RE.coef(first15, controls=("z",))[:2], cause="unknown"))
    C["T1.c3.N"]["attempts"].append(imp(len(first15), None))

    # Reanalysis: four variants of column (2), fixed before any was run
    b, se, n, e = RE.coef(d, controls=("z",))
    sd = (sum(u * u for u in e) / (n - 3)) ** 0.5
    trimmed = [r for r, u in zip(d, e) if abs(u) <= 3 * sd]
    variants = [("HC1 robust standard errors", RE.coef(d, controls=("z",), hc1=True)),
                ("observations with residuals beyond 3 s.d. dropped", RE.coef(trimmed, controls=("z",))),
                ("linear year trend added", RE.coef(d, controls=("z", "year"))),
                ("years 2010 to 2019 only", RE.coef([r for r in d if r["year"] >= 2010], controls=("z",)))]
    for label, (vb, vse, vn, _) in variants:
        for cid in ("T1.c2.x", "S.conclusion"):
            C[cid]["attempts"].append({"level": "reanalysis", "label": label, "value": vb, "se": vse, "n": vn})

    led["claims"] = list(C.values())
    R.save(led, os.path.join(out, "replication.json"))
    res = R.assess(led)
    with open(os.path.join(out, "assessment.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(res, f, indent=1, default=str)
    with open(os.path.join(out, "report.md"), "w", encoding="utf-8", newline="\n") as f:
        f.write(R.report(led, res))
    b = res["summary"]["all"]
    print(f"{b['reproduced']} of {b['tested']} tested claims reproduced; report in {os.path.join(out, 'report.md')}")
    return res


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else HERE)
