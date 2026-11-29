#!/usr/bin/env python3
"""Tests for the Paper Replication Lab: comparison, status words, robustness counts, ledger checks, scan, lint,
protocol operations and the worked example.

  python tools/test_replication.py            (also run by python tools/test_studio.py)
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

TOOLS = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(TOOLS)
sys.path.insert(0, TOOLS)

import replication as R  # noqa: E402
import studio_api as S  # noqa: E402

S.load_extensions()
TOY = os.path.join(ROOT, "replication", "examples", "toy-ols")


def coef(v, se, d=3, stars="***"):
    return {"value": v, "se": se, "decimals": d, "stars": stars}


def run_toy(out):
    return subprocess.run([sys.executable, os.path.join(TOY, "run_example.py"), out], capture_output=True, text=True)


class TestPrlCompare(unittest.TestCase):
    def st(self, orig, v, se=None, kind="coefficient"):
        return R.compare(orig, {"value": v, "se": se}, kind)["status"]

    def test_exact_at_printed_precision(self):
        self.assertEqual(self.st(coef(0.620, 0.087), 0.62049, 0.0871), R.EXACT)

    def test_within_tolerance(self):
        self.assertEqual(self.st(coef(0.557, 0.100), 0.575, 0.100), R.TOL)

    def test_size_differs(self):
        self.assertEqual(self.st(coef(0.681, 0.121), 0.612, 0.125), R.SIZE)

    def test_significance_differs(self):
        self.assertEqual(self.st(coef(0.30, 0.10), 0.15, 0.10), R.SIG)

    def test_opposite_sign(self):
        self.assertEqual(self.st(coef(0.30, 0.10), -0.05, 0.10), R.SIGN)

    def test_count(self):
        self.assertEqual(self.st({"value": 225, "decimals": 0}, 225, kind="count"), R.EXACT)
        self.assertEqual(self.st({"value": 225, "decimals": 0}, 240, kind="count"), R.NOTREP)

    def test_text_claim(self):
        o = {"sign": "+", "significant": True}
        self.assertEqual(self.st(o, 0.5, 0.1, kind="text"), R.SAME)
        self.assertEqual(self.st(o, 0.05, 0.1, kind="text"), R.SIG)
        self.assertEqual(self.st(o, -0.5, 0.1, kind="text"), R.SIGN)

    def test_intervals(self):
        m = R.compare(coef(0.50, 0.10), {"value": 0.30, "se": 0.10}, "coefficient")
        self.assertFalse(m["in_original_ci"])          # 0.2 > 1.96 * 0.1
        self.assertTrue(m["in_prediction_interval"])   # 0.2 < 1.96 * sqrt(0.02)
        self.assertAlmostEqual(m["ratio"], 0.6)

    def test_not_tested(self):
        self.assertEqual(R.compare(coef(1, 1), {"not_tested_reason": "restricted data"}, "coefficient")["status"], R.NOTTEST)

    def test_stars_used_without_se(self):
        self.assertTrue(R.compare({"value": 0.4, "decimals": 2, "stars": "**"}, {"value": 0.41}, "coefficient")["sig_original"])


class TestPrlLedger(unittest.TestCase):
    def test_check_findings(self):
        led = R.new_ledger()
        led["claims"] = [{"id": "a", "kind": "coefficient", "location": "", "original": {"value": 1.0},
                          "attempts": [{"level": "reanalysis", "value": 1.0}]},
                         {"id": "a", "kind": "oops", "location": "x", "original": {}, "attempts": []}]
        txt = " | ".join(f["text"] for f in R.check(led))
        for want in ("no location", "needs a label", "duplicate claim id", "kind must be", "not been searched"):
            self.assertIn(want, txt)

    def test_robustness_counts(self):
        led = R.new_ledger()
        att = [{"level": "reanalysis", "label": f"v{i}", "value": v, "se": 0.1} for i, v in enumerate((0.5, 0.4, 0.1, -0.2))]
        led["claims"] = [{"id": "c", "kind": "coefficient", "location": "T1", "original": coef(0.5, 0.1), "attempts": att}]
        e = R.assess(led)["claims"][0]["levels"]["reanalysis"]
        self.assertEqual((e["holds_k"], e["holds_n"]), (2, 4))
        self.assertEqual(e["summary"], "holds in 2 of 4 variants")

    def test_lint(self):
        self.assertTrue(R.lint("The authors committed fraud."))
        self.assertTrue(R.lint("This is a failed replication."))
        self.assertFalse(R.lint("We find no evidence of fraud."))
        self.assertFalse(R.lint("Column 3 differs by 10%; the cause is unknown."))


class TestPrlExample(unittest.TestCase):
    def test_toy_end_to_end(self):
        out = tempfile.mkdtemp()
        try:
            r = run_toy(out)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn("5 of 6 tested claims reproduced", r.stdout)
            led = R.load(os.path.join(out, "replication.json"))
            self.assertFalse([f for f in R.check(led) if f["level"] == "error"])
            st = {c["id"]: c["status"] for c in R.assess(led)["claims"]}
            self.assertEqual(st, {"T1.c1.x": R.EXACT, "T1.c2.x": R.TOL, "T1.c2.z": R.EXACT, "T1.c3.x": R.SIZE,
                                  "T1.c3.N": R.EXACT, "S.conclusion": R.SAME})
            with open(os.path.join(out, "report.md"), encoding="utf-8") as f:
                rep = f.read()
            self.assertIn("holds in all 4 variants", rep)
            self.assertFalse(R.lint(rep))
        finally:
            shutil.rmtree(out, ignore_errors=True)

    def test_scan_finds_table(self):
        d = R.scan(os.path.join(TOY, "paper", "paper.tex"))
        vals = [(c["original"]["value"], c["original"]["se"], c["original"]["stars"]) for c in d]
        self.assertEqual(vals, [(0.62, 0.087, "***"), (0.557, 0.1, "***"), (0.681, 0.121, "***"),
                                (0.084, 0.091, ""), (0.044, 0.111, "")])
        self.assertTrue(all(c["original"]["decimals"] == 3 for c in d))

    def test_scan_same_line_layout(self):
        tmp = tempfile.mkdtemp()
        try:
            p = os.path.join(tmp, "t.txt")
            with open(p, "w", encoding="utf-8") as f:
                f.write("Table 2. Results\nDebt ratio   -0.034** (0.015)   −0.021 (0.019)\n")
            d = R.scan(p)
            self.assertEqual([(c["original"]["value"], c["original"]["stars"]) for c in d], [(-0.034, "**"), (-0.021, "")])
            self.assertIn("Table 2", d[0]["location"])
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


class TestPrlProtocol(unittest.TestCase):
    def test_ops_registered(self):
        for op in ("prl.scan", "prl.check", "prl.assess", "prl.lint"):
            self.assertIn(op, S.OPS)

    def test_assess_and_lint_ops(self):
        out = tempfile.mkdtemp()
        try:
            self.assertEqual(run_toy(out).returncode, 0)
            r = S.handle({"op": "prl.assess", "a": {"path": os.path.join(out, "replication.json")}})
            self.assertTrue(r["ok"], r)
            self.assertEqual(r["r"]["summary"]["all"]["reproduced"], 5)
            r = S.handle({"op": "prl.lint", "a": {"text": "This debunks the paper."}})
            self.assertTrue(r["r"]["findings"])
        finally:
            shutil.rmtree(out, ignore_errors=True)


class TestPrlAgentsAndSkills(unittest.TestCase):
    AG = ["paper-replication-orchestrator", "paper-claims-extractor", "replication-package-locator",
          "data-reconstruction-specialist", "computational-reproduction-specialist",
          "independent-reimplementation-specialist", "robustness-reanalysis-specialist",
          "theory-and-model-results-checker", "replication-assessment-specialist", "replication-report-writer"]
    SK = ["replicate-paper", "extract-claims", "find-replication-package", "reproduce-results", "reimplement-paper",
          "reanalyze-robustness", "assess-replication", "replication-report"]

    def test_files_and_links(self):
        for a in self.AG:
            with open(os.path.join(ROOT, ".claude", "agents", a + ".md"), encoding="utf-8") as f:
                t = f.read()
            self.assertIn(".claude/rules/replication.md", t)
            self.assertIn("Paper Replication & Robustness", t)
            for ref in re.findall(r"`([a-z]+(?:-[a-z]+)+)`", t.split("## Collaboration", 1)[1].split("## When", 1)[0]):
                self.assertTrue(os.path.exists(os.path.join(ROOT, ".claude", "agents", ref + ".md")), ref)
        for s in self.SK:
            with open(os.path.join(ROOT, ".claude", "skills", s, "SKILL.md"), encoding="utf-8") as f:
                t = f.read()
            self.assertIn("# /" + s, t)
            for ref in re.findall(r"^- `([a-z-]+)`", t.split("## Agents", 1)[1].split("## Workflow", 1)[0], re.M):
                self.assertTrue(os.path.exists(os.path.join(ROOT, ".claude", "agents", ref + ".md")), ref)


if __name__ == "__main__":
    unittest.main()
