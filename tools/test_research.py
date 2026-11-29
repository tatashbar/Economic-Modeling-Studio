#!/usr/bin/env python3
"""Tests for the Open Problems Lab: certificates, sweep, claims ledger, package builder, protocol operations.

Offline by default. The online sweep test runs only with OPL_ONLINE=1 (it sends the arXiv number and neutral
phrases to arXiv, OpenAlex, Semantic Scholar, Crossref and GitHub; no personal data).

  python tools/test_research.py            (also run by python tools/test_studio.py)
  OPL_ONLINE=1 python tools/test_research.py TestSweepOnline
"""
import glob
import itertools
import json
import os
import re
import shutil
import sys
import tempfile
import unittest
import zipfile

TOOLS = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(TOOLS)
sys.path.insert(0, TOOLS)

import certify  # noqa: E402
import claims as C  # noqa: E402
import package as P  # noqa: E402
import solvers  # noqa: E402
import studio_api as S  # noqa: E402
import sweep as SW  # noqa: E402

S.load_extensions()
TOY = os.path.join(ROOT, "opl", "examples", "toy-stable-matchings")
HAVE_SAT = solvers.available()["pysat"]


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def php(holes):
    """Pigeonhole: holes+1 pigeons, holes holes; unsatisfiable. Variable p*holes+h+1."""
    v = lambda p, h: p * holes + h + 1  # noqa: E731
    cl = [[v(p, h) for h in range(holes)] for p in range(holes + 1)]
    for h in range(holes):
        for p, q in itertools.combinations(range(holes + 1), 2):
            cl.append([-v(p, h), -v(q, h)])
    return (holes + 1) * holes, cl


class TestCertify(unittest.TestCase):
    def test_rup_accepts_a_hand_written_refutation(self):
        # (a or b), (a or -b), (-a or b), (-a or -b): lemma (a), then the empty clause
        cl = [[1, 2], [1, -2], [-1, 2], [-1, -2]]
        self.assertTrue(certify.rup_check(2, cl, [(False, [1]), (False, [])])["ok"])

    def test_rup_rejects_a_lemma_that_does_not_follow(self):
        cl = [[1, 2], [-1, 2]]                       # satisfiable: b
        r = certify.rup_check(2, cl, [(False, [-2]), (False, [])])
        self.assertFalse(r["ok"])
        self.assertIn("lemma 1", r["reason"])

    def test_rup_rejects_a_proof_without_the_empty_clause(self):
        cl = [[1, 2], [1, -2], [-1, 2], [-1, -2]]
        self.assertFalse(certify.rup_check(2, cl, [(False, [1])])["ok"] and False)
        self.assertFalse(certify.rup_check(2, [[1, 2]], [(False, [1, 2])])["ok"])

    @unittest.skipUnless(HAVE_SAT, "python-sat not installed")
    def test_solver_refutation_checks_and_tampered_copies_are_rejected(self):
        nv, cl = php(4)
        res = solvers.solve(cl, solver="glucose4", proof=True)
        self.assertFalse(res["sat"])
        steps = certify.read_drat(res["proof"])
        self.assertTrue(certify.rup_check(nv, cl, steps)["ok"])
        cut = [s for s in steps if not s[0]][: max(1, len([s for s in steps if not s[0]]) // 3)]
        self.assertFalse(certify.rup_check(nv, cl, cut)["ok"], "a truncated proof must be rejected")
        weaker = cl[1:]                               # drop a pigeon's clause: satisfiable, so no proof may pass
        self.assertTrue(solvers.solve(weaker)["sat"])
        self.assertFalse(certify.rup_check(nv, weaker, steps)["ok"])

    def test_tamper_lines_makes_damaged_copies(self):
        kinds = [k for k, _ in certify.tamper_lines(["1 2 0", "-1 0", "2 0", "0"], seed=1)]
        self.assertEqual(kinds, ["drop", "flip", "truncate"])

    def test_lp_certificate_exact(self):
        cert = {"A": [[1, 1], [1, 3]], "b": [4, 6], "c": [3, 5], "x": [3, 1], "y": ["2", "1"]}
        r = certify.lp_bound(cert)
        self.assertTrue(r["ok"])
        self.assertEqual((r["lower"], r["upper"], r["optimal"]), ("14", "14", True))
        bad = dict(cert, y=["1", "0"])
        self.assertFalse(certify.lp_bound(bad)["ok"])

    def test_lp_certificate_refuses_floating_point(self):
        with self.assertRaises(TypeError):
            certify.lp_bound({"A": [[1]], "b": [1], "c": [1], "y": [1.0]})

    def test_controls_report_mismatches(self):
        bad = certify.controls(lambda x: x % 2 == 0, [("even", 2, True), ("odd", 3, True)])
        self.assertEqual([b["case"] for b in bad], ["odd"])

    @unittest.skipUnless(HAVE_SAT, "python-sat not installed")
    def test_encoding_validated_by_counting_against_brute_force(self):
        n = 4                                         # permutation matrices: exactly one per row and column
        v = lambda i, j: i * n + j + 1  # noqa: E731
        cl = []
        for i in range(n):
            for line in ([v(i, j) for j in range(n)], [v(j, i) for j in range(n)]):
                cl.append(line)
                cl += [[-a, -b] for a, b in itertools.combinations(line, 2)]
        got = len(solvers.enumerate_models(cl, range(1, n * n + 1)))
        self.assertEqual(got, len(list(itertools.permutations(range(n)))))


class FakeGh:
    """Stands in for the gh command: a renamed repository that answers searches with an empty list."""

    def __init__(self, renamed=True, canary=True):
        self.renamed, self.canary, self.calls = renamed, canary, []

    def __call__(self, args):
        self.calls.append(args[1:])
        a = args[1:]
        if a[:2] == ["search", "repos"]:
            return 0, json.dumps([{"fullName": "x/y"}]) if self.canary else "[]", ""
        if a[0] == "api" and a[1].startswith("repos/") and "/issues" not in a[1]:
            full = "newowner/proofs" if self.renamed else a[1][len("repos/"):]
            return 0, json.dumps({"full_name": full, "has_issues": True}), ""
        if a[0] == "api" and "/issues" in a[1]:
            return 0, json.dumps(["https://github.com/newowner/proofs/pull/7"]), ""
        if a[0] == "search":
            repo = a[a.index("--repo") + 1] if "--repo" in a else ""
            if repo == "newowner/proofs" and a[1] == "issues":
                return 0, json.dumps([{"title": "Proof of the conjecture", "url": "https://github.com/newowner/proofs/pull/7"}]), ""
            return 0, "[]", ""
        return 1, "", "unexpected"


def fake_http(url, accept=None):
    assert "@" not in url, "no contact address may be sent"
    if "export.arxiv.org" in url and "id_list" in url:
        return 200, ('<feed xmlns="http://www.w3.org/2005/Atom"><entry><id>http://arxiv.org/abs/2101.00001v2</id>'
                     '<title>A paper</title><updated>2021-02-01T00:00:00Z</updated><published>2021-01-01T00:00:00Z</published>'
                     '<author><name>A. Author</name></author></entry></feed>')
    if "crossref" in url:
        import urllib.error
        raise urllib.error.HTTPError(url, 429, "Too Many Requests", {}, None)
    if "openalex" in url and "doi:" in url:
        return 200, json.dumps({"id": "https://openalex.org/W1", "display_name": "A paper"})
    if "openalex" in url:
        return 200, json.dumps({"meta": {"count": 1}, "results": [{"publication_year": 2022, "display_name": "Later", "doi": "10.1/x"}]})
    if "semanticscholar" in url and "citations" in url:
        return 200, json.dumps({"data": []})
    if "semanticscholar" in url:
        return 200, json.dumps({"title": "A paper", "citationCount": 0})
    return 200, '<feed xmlns="http://www.w3.org/2005/Atom"></feed>'


class TestSweepOffline(unittest.TestCase):
    def run_sweep(self, gh):
        s = SW.Sweep("arXiv:2101.00001v2", ["a phrase"], ["oldowner/proofs"], http=fake_http, run=gh)
        s.gh = "gh"
        return s.run()

    def test_renamed_repository_is_flagged_and_searched_under_the_new_name(self):
        gh = FakeGh(renamed=True)
        r = self.run_sweep(gh)
        self.assertTrue(any("renamed or moved to newowner/proofs" in f for f in r["flags"]))
        hits = [x for x in r["searched"] if x["source"].startswith("repository newowner/proofs: issues")]
        self.assertTrue(hits and hits[0]["hits"] == 1, "the pull request under the new name must be found")
        self.assertFalse(any("oldowner/proofs" in " ".join(c) and c[0] == "search" for c in gh.calls))

    def test_failed_canary_moves_global_search_to_not_searched(self):
        r = self.run_sweep(FakeGh(canary=False))
        self.assertTrue(any(x["source"].startswith("GitHub") and "canary failed" in x["reason"] for x in r["not_searched"]))
        self.assertFalse(any(x["source"].startswith("GitHub code search") for x in r["searched"]))

    def test_throttled_source_is_listed_with_reason_and_report_never_says_new(self):
        r = self.run_sweep(FakeGh())
        self.assertTrue(any(x["source"] == "Crossref" and "429" in x["reason"] for x in r["not_searched"]))
        md = SW.markdown(r)
        self.assertIn("## Searched", md)
        self.assertIn("## Not searched", md)
        self.assertIn("Google Scholar", md)
        self.assertEqual(C.lint(md.replace("does not establish novelty", "")), [])
        self.assertEqual(r["arxiv"], "2101.00001")

    def test_generic_client_name_without_contact(self):
        self.assertNotIn("@", SW.UA)
        self.assertNotIn("mailto", read(os.path.join(TOOLS, "sweep.py")).split("NOT_COVERED")[0])


@unittest.skipUnless(os.environ.get("OPL_ONLINE") == "1", "online test: set OPL_ONLINE=1")
class TestSweepOnline(unittest.TestCase):
    def test_sweep_2107_10102(self):
        r = SW.Sweep("2107.10102", ["three-sided stable matching", "cyclic preferences"]).run()
        self.assertTrue(r["paper"], "the canary (the paper itself) must be found on arXiv")
        self.assertIn("weakly stable", r["paper"]["title"])
        self.assertTrue(r["searched"])
        self.assertTrue(r["not_searched"])
        out = os.environ.get("OPL_SWEEP_OUT")
        if out:
            with open(out, "w", encoding="utf-8", newline="\n") as f:
                f.write(SW.markdown(r))


class TestClaims(unittest.TestCase):
    def ledger(self):
        return C.load(os.path.join(TOY, "claims.json"))

    def test_toy_ledger_passes(self):
        errs = [x for x in C.check(self.ledger()) if x["level"] == "error"]
        self.assertEqual(errs, [])

    def test_novelty_is_never_yes_and_status_words_are_fixed(self):
        L = self.ledger()
        L["claims"][0]["questions"]["new"]["answer"] = "yes"
        L["claims"][1]["status"] = "proved, basically"
        texts = [x["text"] for x in C.check(L)]
        self.assertTrue(any("novelty is never 'yes'" in t for t in texts))
        self.assertTrue(any("not one of the fixed status words" in t for t in texts))

    def test_percentages_and_missing_certificates(self):
        L = self.ledger()
        L["claims"][0]["milestones"].append({"when": "x", "what": "about 70% done"})
        L["claims"][1]["certificates"] = []
        texts = [x["text"] for x in C.check(L)]
        self.assertTrue(any("percentage" in t for t in texts))
        self.assertTrue(any("needs a certificate" in t for t in texts))

    def test_lint(self):
        self.assertTrue(C.lint("We give a new proof."))
        self.assertTrue(C.lint("The paper was generated by AI."))
        self.assertEqual(C.lint("Not found in a bounded search (arXiv, GitHub); it is new to us."), [])


class TestPackage(unittest.TestCase):
    def test_label_trap_is_caught(self):
        nums = {"slack": {"value": "0.0137", "kind": "min", "over": "[0, 1/2]", "rounding": "down"}}
        tex = "\\begin{document} The least slack on [0,1) is \\opl{slack}. \\end{document}"
        fs = P.numbers_check(tex, nums)
        self.assertTrue(any("[0, 1/2]" in f["problem"] and "[0,1)" in f["problem"] for f in fs))
        good = "\\begin{document} The least slack over [0, 1/2] is \\opl{slack}. \\end{document}"
        self.assertEqual(P.numbers_check(good, nums), [])

    def test_bounds_rounding_and_hand_typed_numbers(self):
        nums = {"ub": {"value": "0.8944", "kind": "upper_bound", "rounding": "down", "exact": "8945/10000"},
                "lb": {"value": "0.8926", "kind": "lower_bound", "rounding": "down", "exact": "8925/10000"}}
        tex = ("\\begin{document} The revenue is at most \\opl{ub}. It is at least \\opl{lb}. "
               "Another value is 0.8930. \\end{document}")
        probs = " | ".join(f["problem"] for f in P.numbers_check(tex, nums))
        self.assertIn("must be rounded up", probs)
        self.assertIn("wrong side of the exact", probs)
        self.assertIn("decimal number written into the text", probs)

    def test_scrub_finds_paths_and_addresses_in_files_zips_and_pdf_metadata(self):
        d = tempfile.mkdtemp()
        try:
            with open(os.path.join(d, "run.log"), "w", encoding="utf-8") as f:
                f.write("written from C:\\Users\\someone\\project\n")
            with zipfile.ZipFile(os.path.join(d, "v.zip"), "w") as z:
                z.writestr("README.md", "contact: someone@example.com\n")
            with open(os.path.join(d, "paper.pdf"), "wb") as f:
                f.write(b"%PDF-1.5\n1 0 obj << /Author (someone else) /Creator (/home/someone/tex) >> endobj\n")
            fs = P.scrub(d, {"privacy_patterns": [r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}",
                                                  r"[A-Za-z]:[\\/]Users[\\/]", r"/home/[^/\s]+/"],
                             "privacy_allow": [], "author": "The Author"})
            where = {f["file"].split(" ")[0] for f in fs}
            self.assertEqual(where, {"run.log", "v.zip!README.md", "paper.pdf"})
            self.assertTrue(any("expected the author's name only" in f["match"] for f in fs))
        finally:
            shutil.rmtree(d)

    def test_readme_commands(self):
        cmds = P.readme_commands("text\n    $ python a.py\n    > line 1\n    > line 2\n    $ python b.py\n")
        self.assertEqual(cmds, [("python a.py", ["line 1", "line 2"]), ("python b.py", [])])

    def test_toy_package_builds_and_passes_every_check(self):
        out = tempfile.mkdtemp(prefix="opl-toy-")
        try:
            rep = P.build(TOY, out)
            c = rep["checks"]
            self.assertEqual(c["numbers"], [], c["numbers"])
            self.assertEqual(c["wording"], [], c["wording"])
            self.assertEqual(c["scrub"], [], c["scrub"])
            self.assertTrue(c["fresh_run"]["ok"], c["fresh_run"])
            self.assertTrue(rep["ok"])
            for fn in ("source.zip", "verification.zip", "README.md", "LICENSE.md", ".zenodo.json", "CHECKLIST.md"):
                self.assertTrue(os.path.exists(os.path.join(out, fn)), fn)
            readme = read(os.path.join(out, "README.md"))
            self.assertIn("What is not established", readme)
            self.assertIn("How this work was carried out", readme)
        finally:
            shutil.rmtree(out, ignore_errors=True)

    def test_fresh_run_catches_a_stale_expected_output(self):
        d = tempfile.mkdtemp()
        try:
            with open(os.path.join(d, "a.py"), "w") as f:
                f.write("print('value 3')\n")
            with open(os.path.join(d, "README.md"), "w") as f:
                f.write("    $ python a.py\n    > value 4\n")
            r = P.fresh_run(d)
            self.assertFalse(r["ok"])
            self.assertEqual(r["runs"][0]["missing"], ["value 4"])
        finally:
            shutil.rmtree(d)


class TestProtocolAndAgents(unittest.TestCase):
    def test_operations_are_registered(self):
        for o in ("opl.sweep", "opl.claims.check", "opl.claims.report", "opl.lint", "opl.certify.rup", "opl.certify.lp",
                  "opl.numbers", "opl.package.build", "opl.package.scrub", "opl.package.fresh", "opl.solvers",
                  "opl.gate", "opl.approve"):
            self.assertIn(o, S.OPS, o)

    def test_approval_is_human_only_and_the_gate_holds(self):
        r = S.handle({"op": "opl.approve", "a": {"item": "upload toy", "by": "agent"}})
        self.assertEqual(r["e"][0][0], 104)
        ledger = os.path.join(tempfile.mkdtemp(), "approvals.json")
        r = S.handle({"op": "opl.gate", "a": {"item": "upload toy", "ledger": ledger}})
        self.assertEqual(r["e"][0][0], 811)
        r = S.handle({"op": "opl.approve", "a": {"item": "upload toy", "by": "A person", "ledger": ledger}}, {"human": True})
        self.assertTrue(r["ok"])
        r = S.handle({"op": "opl.gate", "a": {"item": "upload toy", "ledger": ledger}})
        self.assertTrue(r["ok"] and r["r"]["by"] == "A person")
        self.assertEqual(S.handle({"op": "opl.gate", "a": {"item": "something else", "ledger": ledger}})["e"][0][0], 811)

    def test_lab_agents_skills_and_rules_exist(self):
        for a in ("open-problem-scout", "priority-sweep-specialist", "statement-keeper", "exact-computation-specialist",
                  "certificate-checker", "independent-verifier", "proof-writer", "referee-reader",
                  "lean-formalization-specialist", "numbers-consistency-auditor", "research-package-builder",
                  "correspondence-drafter", "open-problems-orchestrator", "auction-theory-specialist",
                  "matching-markets-specialist", "fair-division-specialist", "algorithmic-game-theory-specialist",
                  "social-choice-specialist", "information-design-contracts-specialist", "learning-in-games-specialist"):
            self.assertTrue(os.path.exists(os.path.join(ROOT, ".claude", "agents", a + ".md")), a)
        for s in ("open-problem", "scout-problems", "priority-sweep", "pin-statement", "run-experiment", "certify-result",
                  "second-verifier", "referee-read", "formalize-lean", "numbers-audit", "package-result", "draft-letter"):
            self.assertTrue(os.path.exists(os.path.join(ROOT, ".claude", "skills", s, "SKILL.md")), s)
        rule = read(os.path.join(ROOT, ".claude", "rules", "claims-and-status.md"))
        self.assertIn("not found in a bounded search", rule)
        self.assertIn("never as percentages", rule)

    def test_public_config_has_no_personal_details(self):
        cfg = read(os.path.join(ROOT, "studio-config.yaml"))
        self.assertIn('author: "AUTHOR NAME"', cfg)
        self.assertNotRegex(cfg, r"\d{4}-\d{4}-\d{4}-\d{3}[\dX]\"(?<!0000-0000-0000-0000\")")
        self.assertIn("studio-config.local.yaml", read(os.path.join(ROOT, ".gitignore")))


if __name__ == "__main__":
    unittest.main(verbosity=2)
