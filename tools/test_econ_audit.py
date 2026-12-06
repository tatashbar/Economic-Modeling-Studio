#!/usr/bin/env python3
"""Tests for the econometric audit (tools/econ_audit.py): checklists, residual tests, verdict rules, wording.
Run with test_studio.py, or alone: python tools/test_econ_audit.py
"""
import json
import math
import os
import random
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import econ_audit as ea  # noqa: E402

try:
    import numpy as np
    import statsmodels.api as sm
    from statsmodels.stats.diagnostic import acorr_ljungbox, het_arch
    HAVE_SM = True
except Exception:  # pragma: no cover
    HAVE_SM = False


def ar1(n, rho, seed):
    r = random.Random(seed)
    e, prev = [], 0.0
    for _ in range(n):
        prev = rho * prev + r.gauss(0, 1)
        e.append(prev)
    return e


class TestEconAudit(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.dir, ignore_errors=True)

    def test_checklists_are_consistent(self):
        c = ea.checklists()
        for key, est in c["estimators"].items():
            ids = [x["id"] for x in est["conditions"]]
            self.assertEqual(len(ids), len(set(ids)), key)
            self.assertTrue(any(x["required"] for x in est["conditions"]), key)
            for x in est["conditions"]:
                self.assertIsInstance(x["required"], bool)
                for f in ("condition", "breaks", "how"):
                    self.assertTrue(x[f].strip(), (key, x["id"], f))
        for alias, key in c["aliases"].items():
            self.assertEqual(ea.resolve(alias), key)
        self.assertIn("serial", [x["id"] for x in c["estimators"]["ardl"]["conditions"]])
        with self.assertRaises(SystemExit):
            ea.resolve("no-such-estimator")

    def test_chi_square_tail_known_values(self):
        self.assertAlmostEqual(ea.chi2_sf(3.2, 2), math.exp(-1.6), places=12)
        self.assertAlmostEqual(ea.chi2_sf(3.841458820694124, 1), 0.05, places=10)
        self.assertAlmostEqual(ea.chi2_sf(40.0, 10), 1.694474393006737e-05, places=15)

    def test_diagnose_finds_autocorrelation_and_passes_white_noise(self):
        self.assertTrue(ea.diagnose(ar1(150, 0.6, 1))["autocorrelation"])
        self.assertFalse(ea.diagnose(ar1(150, 0.0, 2))["autocorrelation"])
        self.assertLess(ea.diagnose(ar1(150, 0.6, 1))["durbin_watson"], 1.5)
        path = os.path.join(self.dir, "resid.csv")
        with open(path, "w", encoding="utf-8") as f:
            f.write("e\n" + "\n".join(str(v) for v in ar1(120, 0.7, 3)))
        out = os.path.join(self.dir, "evidence.md")
        p = subprocess.run([sys.executable, os.path.join(HERE, "econ_audit.py"), "diagnose", path, "--out", out],
                           capture_output=True, text=True, timeout=60)
        self.assertEqual(p.returncode, 1, p.stdout + p.stderr)
        self.assertIn("AUTOCORRELATION FOUND", ea._read(out))

    @unittest.skipUnless(HAVE_SM, "statsmodels not installed")
    def test_residual_tests_match_statsmodels(self):
        rng = np.random.default_rng(1)
        x = rng.normal(size=120)
        u = np.array(ar1(120, 0.5, 4))
        res = sm.OLS(1 + 2 * x + u, sm.add_constant(x)).fit()
        e = list(res.resid)
        q, p = ea.ljung_box(e, 4)
        sq, sp = acorr_ljungbox(e, [4]).values[0]
        self.assertAlmostEqual(q, sq, places=8)
        self.assertAlmostEqual(p, sp, places=10)
        from statsmodels.stats.diagnostic import acorr_breusch_godfrey
        import warnings
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            lm, lp = acorr_breusch_godfrey(res, 2)[:2]
            arch = het_arch(np.array(e), nlags=2)[0]
        self.assertAlmostEqual(ea.breusch_godfrey(e, 2, [list(x)])[0], lm, places=8)
        self.assertAlmostEqual(ea.arch_lm(e, 2)[0], arch, places=8)

    def _ledger(self):
        led = ea.start("bounds", "m")
        self.assertEqual(led["estimator"], "ardl")
        return led, {c["id"]: c for c in led["conditions"]}

    def _pass(self, c, out="ev.md"):
        with open(os.path.join(self.dir, out), "w") as f:
            f.write("output")
        c.update(status="PASS", evidence={"test": "t", "result": "ok", "output": out})

    def test_verdict_rules(self):
        led, cs = self._ledger()
        led["claims"] = [{"text": "Long-run relation", "relies_on": ["ardl.serial", "ardl.case"]}]
        v, findings, claims = ea.assess(led, self.dir)
        self.assertTrue(v.startswith("NOT ACCEPTED"), v)
        self.assertEqual(claims[0][1], "UNVERIFIED")
        for c in cs.values():
            if c["required"]:
                self._pass(c)
            else:
                c.update(status="NOT APPLICABLE", reason="not relevant here")
        v, findings, claims = ea.assess(led, self.dir)
        self.assertEqual((v, findings, claims[0][1]), ("ACCEPTED", [], "SUPPORTED"))
        cs["ardl.normal"].update(status="FAIL", evidence={"test": "JB", "result": "p=0.01", "output": "ev.md"})
        self.assertTrue(ea.assess(led, self.dir)[0].startswith("ACCEPTED WITH CAVEATS"))
        cs["ardl.serial"].update(status="FAIL", evidence={"test": "BG(4)", "result": "p=0.001", "output": "ev.md"})
        v, _, claims = ea.assess(led, self.dir)
        self.assertEqual(v, "REJECTED: ardl.serial")
        self.assertEqual(claims[0][1], "NOT SUPPORTED")
        led["verdict"] = "ACCEPTED"
        self.assertTrue(any("rules give" in f for f in ea.assess(led, self.dir)[1]))

    def test_a_pass_without_evidence_counts_as_not_checked(self):
        led, cs = self._ledger()
        led["claims"] = [{"text": "x", "relies_on": ["ardl.serial"]}]
        for c in cs.values():
            self._pass(c)
        cs["ardl.serial"]["evidence"] = {"test": "BG", "result": "fine"}          # no output file
        v, findings, claims = ea.assess(led, self.dir)
        self.assertEqual(v, "NOT ACCEPTED (unchecked): ardl.serial")
        self.assertEqual(claims[0][1], "UNVERIFIED")
        self.assertTrue(any(f.startswith("ardl.serial:") for f in findings))
        led["claims"] = []
        self.assertTrue(any("no claims" in f for f in ea.assess(led, self.dir)[1]))

    def test_report_command(self):
        led, cs = self._ledger()
        path = os.path.join(self.dir, "econometric-audit.json")
        with open(path, "w", encoding="utf-8") as f:
            json.dump(led, f)
        p = subprocess.run([sys.executable, os.path.join(HERE, "econ_audit.py"), "report", path],
                           capture_output=True, text=True, timeout=60)
        self.assertEqual(p.returncode, 1)
        self.assertIn("verdict: NOT ACCEPTED", p.stdout)
        self.assertIn("Verdict (set by rule)", ea._read(os.path.join(self.dir, "econometric-audit.md")))

    def test_wording_flags_overstatement(self):
        text = ("Higher rates cause lower output.\nThe effect is highly significant.\nThis proves the theory.\n"
                "There is no effect of taxes.\nThere is a 95% probability that the effect is real.\n"
                "The R-squared is high, so the model is good.\nA long-run relationship exists.\n"
                "The coefficient is 0.3 (interval 0.1 to 0.5).\n")
        hits = ea.wording(text, "descriptive")
        lines = {i for i, _ in hits}
        self.assertEqual(lines, {1, 2, 3, 4, 5, 6, 7})
        self.assertFalse(any("causal" in m for i, m in ea.wording(text, "causal")))
        self.assertTrue(ea.wording("Fine.", "causal", "REJECTED: ardl.serial"))

    def test_skills_and_docs(self):
        def read(*p):
            with open(os.path.join(ROOT, *p), encoding="utf-8") as f:
                return f.read()
        roast = read(".claude", "skills", "roast-my-model", "SKILL.md")
        self.assertIn(".claude/skills/audit-econometrics/SKILL.md", roast)
        self.assertIn("never softens the verdict", roast)
        self.assertIn("python tools/econ_audit.py diagnose", read(".claude", "skills", "audit-econometrics", "SKILL.md"))
        self.assertIn("python tools/econ_audit.py wording", read(".claude", "skills", "explain-results", "SKILL.md"))
        self.assertIn("samclemmens", read("README.md"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
