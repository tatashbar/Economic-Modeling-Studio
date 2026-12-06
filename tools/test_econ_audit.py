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


MODEL = """import json, random, sys
sys.path.insert(0, {tools!r})
import ardl_checks as ac
a = dict(x.split("=", 1) for x in sys.argv[1:])
if "simulate" in a:                      # data with a known effect of x on y
    rng, eff = random.Random(int(a["simulate"])), float(a["effect"])
    x = [rng.gauss(0, 1) for _ in range(120)]
    y = [eff * v + rng.gauss(0, 1) for v in x]
    rows = [[1.0, v] for v in x]
else:                                    # x has no effect; z drives both x and y
    rng = random.Random(1)
    z = [rng.gauss(0, 1) for _ in range(300)]
    x = [v + rng.gauss(0, 1) for v in z]
    y = [v + rng.gauss(0, 1) for v in z]
    n = 300 if a.get("sample") == "all" else 150
    rows = [[1.0, x[i]] + ([z[i]] if a.get("controls") == "z" else []) for i in range(n)]
    y = y[:n]
beta, se, _, _ = ac.ols(y, rows)
print(json.dumps({{"estimate": beta[1], "se": se[1]}}))
"""


class TestGeneralChecks(unittest.TestCase):
    """The checks that apply to every model: multiverse, calibration, fingerprints, other estimators."""

    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.model = os.path.join(self.dir, "model.py")
        with open(self.model, "w", encoding="utf-8") as f:
            f.write(MODEL.format(tools=HERE))

    def tearDown(self):
        shutil.rmtree(self.dir, ignore_errors=True)

    def test_multiverse_finds_a_result_that_depends_on_one_control(self):
        cmd = f'"{sys.executable}" "{self.model}" controls={{controls}} sample={{sample}}'
        m = ea.multiverse({"controls": ["none", "z"], "sample": ["all", "half"]}, cmd)
        self.assertEqual((m["n"], m["clean"]), (4, 4))
        self.assertLess(m["baseline"]["p"], 0.001)         # spurious effect without the control
        self.assertLess(m["significant"], 4)
        self.assertTrue(m["fragile"])
        self.assertIn("FRAGILE", ea.multiverse_text(m, cmd))

    def test_calibration_measures_size_and_power(self):
        cmd = f'"{sys.executable}" "{self.model}" simulate={{seed}} effect={{effect}}'
        rows = ea.calibrate(cmd, [0.0, 0.5], reps=40)
        self.assertLessEqual(rows[0]["reject"], 0.15)
        self.assertGreaterEqual(rows[1]["reject"], 0.95)
        self.assertAlmostEqual(rows[1]["mean_estimate"], 0.5, delta=0.05)
        text, flags = ea.calibrate_text(rows, cmd)
        self.assertEqual(flags, [])
        weak = ea.calibrate(cmd, [0.05], reps=20)
        self.assertIn("low power", ea.calibrate_text(weak, cmd)[1])

    def test_changed_inputs_send_every_pass_back_to_not_checked(self):
        data = os.path.join(self.dir, "data.csv")
        with open(data, "w") as f:
            f.write("y\n1\n")
        led = ea.start("other", "m", inputs=[data])
        self.assertEqual({c["id"] for c in led["conditions"]},
                         {c["id"] for c in ea.checklists()["common"]})
        led["claims"] = [{"text": "x", "relies_on": ["reproduce"]}]
        with open(os.path.join(self.dir, "ev.md"), "w") as f:
            f.write("ok")
        for c in led["conditions"]:
            c.update(status="PASS", evidence={"test": "t", "result": "ok", "output": "ev.md"})
        self.assertEqual(ea.assess(led, self.dir)[0], "ACCEPTED")
        with open(data, "a") as f:
            f.write("2\n")
        v, findings, claims = ea.assess(led, self.dir)
        self.assertTrue(v.startswith("NOT ACCEPTED"), v)
        self.assertTrue(any("inputs changed" in f for f in findings))
        self.assertEqual(claims[0][1], "UNVERIFIED")

    def test_common_conditions_apply_to_every_estimator(self):
        common = {c["id"] for c in ea.checklists()["common"]}
        self.assertLessEqual({"blind-rebuild", "spec-robust", "size-power", "computed"}, common)
        for key in ea.checklists()["estimators"]:
            ids = {c["id"] for c in ea.start(key, "m")["conditions"]}
            self.assertLessEqual(common, ids, key)

    def test_every_command_runs_from_the_command_line(self):
        """Each subcommand through main(): output written and a meaningful exit code (no silent pass)."""
        tool = os.path.join(HERE, "econ_audit.py")
        choices = os.path.join(self.dir, "choices.json")
        with open(choices, "w") as f:
            json.dump({"controls": ["none", "z"], "sample": ["all", "half"]}, f)
        out = os.path.join(self.dir, "multiverse.md")
        p = subprocess.run([sys.executable, tool, "multiverse", "--choices", choices, "--cmd",
                            f'"{sys.executable}" "{self.model}" controls={{controls}} sample={{sample}}', "--out", out],
                           capture_output=True, text=True, timeout=300)
        self.assertEqual(p.returncode, 1, p.stdout + p.stderr)      # fragile
        self.assertIn("FRAGILE", ea._read(out))
        out = os.path.join(self.dir, "calibration.md")
        p = subprocess.run([sys.executable, tool, "calibrate", "--cmd",
                            f'"{sys.executable}" "{self.model}" simulate={{seed}} effect={{effect}}',
                            "--effects", "0,0.5", "--reps", "20", "--out", out],
                           capture_output=True, text=True, timeout=300)
        self.assertIn(p.returncode, (0, 1), p.stdout + p.stderr)
        self.assertIn("Rejects at 5%", ea._read(out))
        for args in (["list"], ["start", "other", "--model", "m", "--out", os.path.join(self.dir, "l.json")]):
            p = subprocess.run([sys.executable, tool] + args, capture_output=True, text=True, timeout=60)
            self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
            self.assertTrue(p.stdout.strip())


class TestArdlChecks(unittest.TestCase):
    def setUp(self):
        import ardl_checks
        self.ac = ardl_checks

    def test_simulated_bounds_match_the_published_table(self):
        s = self.ac.simulate_bounds(300, 1, 1, 1, 3, reps=1500)
        f0, f1 = s["cv"][0.05]["F"]
        t0, t1 = s["cv"][0.05]["t"]
        # Pesaran, Shin and Smith (2001), case III, k = 1, 5%: F 4.94 / 5.73, t -2.86 / -3.22
        self.assertAlmostEqual(f0, 4.94, delta=0.45)
        self.assertAlmostEqual(f1, 5.73, delta=0.45)
        self.assertAlmostEqual(t0, -2.86, delta=0.15)
        self.assertAlmostEqual(t1, -3.22, delta=0.15)

    def test_power_is_high_for_fast_adjustment(self):
        rng = random.Random(5)
        x = [0.0]
        for _ in range(199):
            x.append(x[-1] + rng.gauss(0, 1))
        y = [0.0]
        for t in range(1, 200):
            y.append(y[-1] - 0.5 * (y[-1] - x[t - 1]) + (x[t] - x[t - 1]) + rng.gauss(0, 0.5))
        sim = self.ac.simulate_bounds(199, 1, 1, 1, 3, reps=400)
        self.assertGreater(self.ac.power(y, [x], reps=40, sim=sim)["power"], 0.9)

    @unittest.skipUnless(HAVE_SM, "statsmodels not installed")
    def test_bounds_statistic_matches_statsmodels(self):
        import pandas as pd
        from statsmodels.tsa.ardl import UECM
        d = sm.datasets.macrodata.load_pandas().data
        y, x = list(np.log(d.realcons)), list(np.log(d.realdpi))
        for p, q, case, trend in ((2, 2, 3, "c"), (3, 2, 5, "ct")):
            ours = self.ac.uecm(y, [x], p, q, case)["F"]
            theirs = UECM(pd.Series(y), p, pd.DataFrame({"x": x}), q, trend=trend).fit().bounds_test(case=case).statistic
            self.assertAlmostEqual(ours, theirs, places=6)


if __name__ == "__main__":
    unittest.main(verbosity=2)
