#!/usr/bin/env python3
"""Tests for model routing (tools/models.py): groups, profiles, agent files, local settings, partner requests.
Run with test_studio.py, or alone: python tools/test_models.py
"""
import json
import os
import shutil
import sys
import tempfile
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import models  # noqa: E402

AGENT = "---\nname: {n}\ndescription: \"x\"\ntools: Read\nmodel: inherit\nmaxTurns: 5\n---\n\nBody of {n}.\n"


class TestModelRouting(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        os.makedirs(os.path.join(self.dir, ".claude", "agents"))
        os.makedirs(os.path.join(self.dir, "docs", "models"))
        shutil.copy(os.path.join(ROOT, models.ROUTING), os.path.join(self.dir, models.ROUTING))
        for n in ("proof-writer", "statement-keeper", "hank-specialist", "trade-gvc-specialist"):
            with open(os.path.join(self.dir, ".claude", "agents", n + ".md"), "w", encoding="utf-8", newline="") as f:
                f.write(AGENT.format(n=n).replace("\n", "\r\n") if n == "hank-specialist" else AGENT.format(n=n))
        with open(os.path.join(self.dir, "studio-config.yaml"), "w", encoding="utf-8") as f:
            f.write('studio:\n  name: "x"\n\nmodels:\n  profile: "single"\n  external_models_allowed: false\n'
                    '  roles: {"supervisor": {"provider": "openai", "model": "", "effort": "high"}}\n  max_file_kb: 1\n')
        with open(os.path.join(self.dir, "studio-config.local.yaml"), "w", encoding="utf-8") as f:
            f.write('# local\nresearch:\n  author: "A"\n')

    def tearDown(self):
        shutil.rmtree(self.dir, ignore_errors=True)

    def agent(self, n):
        with open(os.path.join(self.dir, ".claude", "agents", n + ".md"), encoding="utf-8", newline="") as f:
            return f.read()

    def test_routing_file_is_consistent_with_the_agents(self):
        r = models.routing()
        names = set(models.agent_names())
        hard, light = set(r["agents"]["hard"]), set(r["agents"]["light"])
        self.assertFalse(hard & light)
        self.assertLessEqual(hard | light, names)
        for name, p in r["profiles"].items():
            self.assertEqual(set(p["groups"]), set(r["groups"]), name)
            for spec in p["groups"].values():
                self.assertIn(spec["model"], r["claude_models"], name)
                self.assertIn(spec.get("effort", "medium"), r["efforts"], name)
        self.assertEqual(models.mismatches("single"), [], "the published agent files use the single profile")
        guide = models._read(os.path.join(ROOT, "docs", "model-routing.md"))
        self.assertIn(f"**hard** ({len(hard)} agents)", guide)
        self.assertIn(f"**light** ({len(light)} agents)", guide)

    def test_profile_is_written_into_agent_files_and_undone(self):
        models.apply("mixed", self.dir)
        self.assertIn("model: fable\neffort: high\n", self.agent("proof-writer"))
        self.assertIn("model: opus\neffort: medium\n", self.agent("statement-keeper"))
        self.assertIn("model: fable\neffort: medium\n", self.agent("trade-gvc-specialist"))
        self.assertIn("model: fable\r\neffort: high\r\nmaxTurns: 5\r\n", self.agent("hank-specialist"))
        self.assertEqual(models.mismatches("mixed", self.dir), [])
        self.assertEqual(models.apply("mixed", self.dir), [])
        models.apply("economy", self.dir)
        self.assertIn("model: haiku\neffort: low\n", self.agent("statement-keeper"))
        self.assertEqual(self.agent("statement-keeper").count("effort:"), 1)
        models.apply("single", self.dir)
        for n in ("proof-writer", "statement-keeper", "trade-gvc-specialist"):
            self.assertEqual(self.agent(n), AGENT.format(n=n))
        self.assertEqual(self.agent("hank-specialist"), AGENT.format(n="hank-specialist").replace("\n", "\r\n"))
        with self.assertRaises(SystemExit):
            models.apply("no-such-profile", self.dir)

    def test_profile_choice_is_saved_in_the_local_file_only(self):
        models.save_profile("mixed", self.dir)
        self.assertEqual(models.config(self.dir)["profile"], "mixed")
        models.save_profile("economy", self.dir)
        local = models._read(os.path.join(self.dir, "studio-config.local.yaml"))
        self.assertEqual(local.count("profile:"), 1)
        self.assertIn('author: "A"', local)
        self.assertEqual(models.config(self.dir)["profile"], "economy")
        self.assertIn('profile: "single"', models._read(os.path.join(self.dir, "studio-config.yaml")))
        self.assertEqual(models.config(self.dir)["roles"]["supervisor"]["effort"], "high")

    def test_partner_requests_are_guarded(self):
        draft = os.path.join(self.dir, "draft.md")
        with open(draft, "w", encoding="utf-8") as f:
            f.write("The multiplier is 1.4.")
        req, path = models.ask("supervisor", "Check the draft.", [draft], root=self.dir, dry_run=True,
                               overrides={"model": "some-model"})
        self.assertIsNone(path)
        self.assertEqual((req["provider"], req["model"], req["effort"]), ("openai", "some-model", "high"))
        self.assertIn("VERDICT: ACCEPT", req["system"])
        self.assertIn("The multiplier is 1.4.", req["user"])
        with self.assertRaises(SystemExit) as e:   # not allowed: nothing is sent
            models.ask("supervisor", "Check.", [draft], root=self.dir, overrides={"model": "some-model"})
        self.assertIn("external_models_allowed", str(e.exception))
        for rel in ("data/raw/a.csv", "data/processed/a.csv", "data/restricted/a.csv", ".env", "studio-config.local.yaml"):
            p = os.path.join(self.dir, rel)
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, "w") as f:
                f.write("x")
            with self.assertRaises(SystemExit, msg=rel):
                models.ask("supervisor", "Check.", [p], root=self.dir, dry_run=True)
        big = os.path.join(self.dir, "data", "external", "big.csv")
        os.makedirs(os.path.dirname(big))
        with open(big, "w") as f:
            f.write("x" * 2048)
        with self.assertRaises(SystemExit):
            models.ask("supervisor", "Check.", [big], root=self.dir, dry_run=True)

    def test_two_partners_take_the_roles_the_user_gives_them(self):
        with open(os.path.join(self.dir, "studio-config.local.yaml"), "a", encoding="utf-8") as f:
            f.write('models:\n  roles: {"supervisor": {"provider": "openai-compatible", "base_url": "https://x/v1", '
                    '"key_env": "K", "model": "a"}, "worker": {"provider": "openai-compatible", "base_url": "https://x/v1", '
                    '"key_env": "K", "model": "b"}, "critic": {"provider": "openai", "model": "c"}}\n')
        sup, _ = models.ask("supervisor", "Check.", root=self.dir, dry_run=True)
        work, _ = models.ask("worker", "Estimate it.", root=self.dir, dry_run=True)
        other, _ = models.ask("critic", "Read it.", root=self.dir, dry_run=True)
        self.assertEqual((sup["model"], sup["key_env"], work["model"], other["model"]), ("a", "K", "b", "c"))
        self.assertIn("VERDICT", sup["system"])
        self.assertIn("do the task below yourself", work["system"])
        self.assertIn("mark every number", work["system"])
        self.assertEqual(other["system"], models.SYSTEM["reviewer"])   # a role with another name gets the referee text

    def _five_partners(self, allowed=True):
        cfg = ('models:\n  external_models_allowed: ' + ('true' if allowed else 'false') + '\n'
               '  partners: {"luna": {"provider": "openrouter", "model": "openai/gpt-6-luna", "role": "supervisor"}, '
               '"carbon": {"provider": "gemini", "model": "gemini-4-carbon", "role": "supervisor"}, '
               '"hydrogen": {"provider": "openrouter", "model": "google/gemini-4-hydrogen", "role": "worker"}, '
               '"deep": {"provider": "deepseek", "model": "deepseek-v4", "role": "reviewer"}, '
               '"local": {"provider": "ollama", "model": "qwen", "role": "ideation"}}\n')
        with open(os.path.join(self.dir, "studio-config.local.yaml"), "w", encoding="utf-8-sig") as f:   # as PowerShell saves it
            f.write(cfg)
        return models.config(self.dir)

    def test_several_partners_from_different_providers(self):
        cfg = self._five_partners()
        name, role, spec = models.resolve("deep", cfg)
        self.assertEqual((role, spec["base_url"], spec["key_env"]), ("reviewer", "https://api.deepseek.com", "DEEPSEEK_API_KEY"))
        self.assertEqual(models.resolve("worker", cfg)[0], "hydrogen")          # a role finds the partner with it
        self.assertEqual(models.resolve("local", cfg)[2].get("key_env"), None)  # a local model needs no key
        self.assertEqual(models._expand(["supervisor"], cfg), ["luna", "carbon"])
        self.assertEqual(len(models._expand(["all"], cfg)), 5)
        with self.assertRaises(SystemExit):
            models.resolve("nobody", cfg)
        os.environ.pop("DEEPSEEK_API_KEY", None)
        rows = "\n".join(models.partners_table(self.dir))
        self.assertIn("DEEPSEEK_API_KEY (key NOT set)", rows)
        self.assertNotIn("sk-", rows)

    def test_panel_asks_everyone_and_survives_one_failure(self):
        self._five_partners()
        out = os.path.join(self.dir, "out")

        def fake_call(req):
            if req["model"] == "deepseek-v4":
                raise RuntimeError("Error code: 429 - no credits")
            verdict = "VERDICT: REVISE\n1. lag." if "VERDICT" in req["system"] else "Approach 1."
            return verdict, req["model"], {"input": 10, "output": 5}

        with mock.patch.object(models, "call", fake_call):
            records, path = models.panel(["all"], "Check the draft.", root=self.dir, out_dir=out)
        self.assertEqual(len(records), 5)
        self.assertIn("429", next(r for r in records if r["name"] == "deep")["error"])
        text = models._read(path)
        self.assertIn("Verdicts: ACCEPT 0, REVISE 2", text)
        self.assertIn("| luna | supervisor | openrouter |", text)
        self.assertEqual(len([f for f in os.listdir(out) if not f.endswith("-panel.md")]), 4)   # one file per reply

    def test_chain_passes_earlier_replies_on(self):
        self._five_partners()
        seen = []

        def fake_call(req):
            seen.append(req["user"])
            return f"reply of {req['model']}", req["model"], None

        with mock.patch.object(models, "call", fake_call):
            records, path = models.chain(["hydrogen", "luna", "deep"], "Estimate it.", root=self.dir,
                                         out_dir=os.path.join(self.dir, "out"))
        self.assertNotIn("EARLIER REPLIES", seen[0])
        self.assertIn("reply of google/gemini-4-hydrogen", seen[1])
        self.assertIn("reply of openai/gpt-6-luna", seen[2])
        self.assertIn("REPLY FROM hydrogen (worker", seen[2])
        self.assertTrue(path.endswith("-chain.md"))

    def test_nothing_is_sent_unless_allowed_and_cli_dry_runs(self):
        self._five_partners(allowed=False)
        with mock.patch.object(models, "call", side_effect=AssertionError("sent")):
            records, _ = models.panel(["all"], "x", root=self.dir)
            self.assertTrue(all("external_models_allowed" in r["error"] for r in records))
            with self.assertRaises(SystemExit):
                models.chain(["luna"], "x", root=self.dir)
            records, path = models.panel(["supervisor"], "x", root=self.dir, dry_run=True)
            self.assertEqual((len(records), path), (2, None))

    def test_new_claude_versions_need_no_studio_update(self):
        cfg = models.config(self.dir)
        self.assertEqual(models.claude_id("opus", cfg), models.CLAUDE_IDS["opus"])
        self.assertEqual(models.claude_id("claude-opus-9", cfg), "claude-opus-9")       # a full id is used as given
        with open(os.path.join(self.dir, "studio-config.local.yaml"), "a", encoding="utf-8") as f:
            f.write('models:\n  claude_ids: {"opus": "claude-opus-9"}\n'
                    '  partners: {"second": {"provider": "anthropic", "model": "opus", "role": "reviewer"}}\n')
        rec = models._send("second", "Read it.", (), models.config(self.dir), self.dir, dry_run=True)
        self.assertEqual(rec["model"], "claude-opus-9")


if __name__ == "__main__":
    unittest.main(verbosity=2)
