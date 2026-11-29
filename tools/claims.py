#!/usr/bin/env python3
"""Claims ledger of the Open Problems Lab (OPL): what is established and what is not. Standard library only.

A result folder keeps one claims.json:

  {"result": "<short name>", "claims": [<claim>...], "log": [{"when": "...", "what": "..."}]}

and each claim:

  id          short name
  text        the claim in one sentence
  kind        theorem | computation | sketch | conjecture
  domain      what exactly it covers ("sizes 2 to 4, all instances", "n = 14, this instance", "all n")
  source      {"ref": ..., "page": ..., "quote": ...}: the sentence of the source that defines the notion
  implements  [{"file": ..., "clause": ...}]: the clauses of the programs that implement it
  status      one of the fixed status words (studio-config.yaml, research.status_words)
  questions   the four questions, each {"answer": "yes" | "no" | "open", "evidence": "..."}:
                statement  does the exact statement match the intended problem?
                checks     does the proof or certificate check, and by what?
                new        never "yes": "open" with the sweep that was run (what was searched and what not)
                reviewed   has it had independent review, and by whom?
  certificates [{"file": ..., "checked_by": [...]}]   for computations
  sweep       {"file": ..., "when": "YYYY-MM-DD"}       the last priority sweep
  milestones  [{"when": "...", "what": "..."}]           evidence milestones, never percentages

  python tools/claims.py check <claims.json>     findings (exit 1 if any is an error)
  python tools/claims.py report <claims.json>    the status table as Markdown
  python tools/claims.py lint <file>...          wording a public text must not use
"""
import datetime as dt
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import opl_config  # noqa: E402

KINDS = ("theorem", "computation", "sketch", "conjecture")
QUESTIONS = (("statement", "Does the exact statement match the intended problem?"),
             ("checks", "Does the proof or certificate check?"),
             ("new", "Is it new? (a failed search does not establish novelty)"),
             ("reviewed", "Has it had independent review, and by whom?"))
STALE_DAYS = 7


def now():
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def save(path, ledger):
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(ledger, f, indent=1, ensure_ascii=False)
        f.write("\n")


def milestone(ledger, claim_id, what):
    """Evidence milestones carry real timestamps."""
    for c in ledger["claims"]:
        if c["id"] == claim_id:
            c.setdefault("milestones", []).append({"when": now(), "what": what})
            ledger.setdefault("log", []).append({"when": now(), "what": f"{claim_id}: {what}"})
            return c
    raise KeyError(claim_id)


def check(ledger, cfg=None, today=None):
    """Findings: [{'level': 'error'|'warning', 'claim': id, 'text': ...}]."""
    cfg = cfg if cfg is not None else opl_config.load()
    words = cfg.get("status_words", [])
    today = today or dt.date.today()
    out = []

    def f(level, cid, text):
        out.append({"level": level, "claim": cid, "text": text})

    for c in ledger.get("claims", []):
        cid = c.get("id", "?")
        for key in ("text", "kind", "domain", "status", "questions"):
            if not c.get(key):
                f("error", cid, f"missing '{key}'")
        if c.get("kind") and c["kind"] not in KINDS:
            f("error", cid, f"kind must be one of {', '.join(KINDS)}")
        if c.get("status") and words and c["status"] not in words:
            f("error", cid, f"status '{c['status']}' is not one of the fixed status words")
        q = c.get("questions") or {}
        for key, _ in QUESTIONS:
            if key not in q:
                f("error", cid, f"question '{key}' is not answered")
        if (q.get("new") or {}).get("answer") == "yes":
            f("error", cid, "novelty is never 'yes': write 'open' and name what was searched and what was not")
        if q.get("new") and not c.get("sweep"):
            f("error", cid, "no priority sweep is recorded for the novelty question")
        sw = c.get("sweep") or {}
        if sw.get("when"):
            try:
                age = (today - dt.date.fromisoformat(sw["when"][:10])).days
                if age > STALE_DAYS:
                    f("warning", cid, f"the last sweep is {age} days old: repeat it before any claim")
            except ValueError:
                f("error", cid, "sweep date is not YYYY-MM-DD")
        if c.get("kind") == "computation":
            certs = c.get("certificates") or []
            if not certs:
                f("error", cid, "a computation needs a certificate file and its checkers")
            for ce in certs:
                if len(ce.get("checked_by", [])) < 2 and "independently" in c.get("status", ""):
                    f("error", cid, f"{ce.get('file')}: the status says 'independently re-verified' but fewer than "
                                    "two checkers are listed")
        if c.get("kind") in ("theorem", "computation") and not c.get("source"):
            f("warning", cid, "no source sentence is recorded for the definition")
        if c.get("source") and not c.get("implements"):
            f("warning", cid, "the source sentence is not paired with the program clause that implements it")
        for m in c.get("milestones", []):
            if re.search(r"\d+(\.\d+)?\s?%", m.get("what", "")):
                f("error", cid, f"milestone uses a percentage: {m['what'][:60]}")
    return out


def lint(text, cfg=None):
    """Wording a public text must not use (novelty claims, percentages as odds, 'generated by AI')."""
    cfg = cfg if cfg is not None else opl_config.load()
    out = []
    for lineno, line in enumerate(text.splitlines(), 1):
        if re.search(r"not found in a bounded", line, re.I):
            continue
        for pat in cfg.get("claim_lint", []):
            m = re.search(pat, line, re.I)
            if m:
                out.append({"line": lineno, "pattern": pat, "text": line.strip()[:120]})
    return out


def report(ledger):
    L = [f"# Status of claims: {ledger.get('result', '')}", "",
         "| claim | kind | domain | status |", "|---|---|---|---|"]
    for c in ledger["claims"]:
        L.append(f"| {c['id']}: {c['text']} | {c['kind']} | {c['domain']} | {c['status']} |")
    for c in ledger["claims"]:
        L += ["", f"## {c['id']}", ""]
        for key, question in QUESTIONS:
            a = (c.get("questions") or {}).get(key, {})
            L.append(f"- **{question}** {a.get('answer', 'open')}. {a.get('evidence', '')}")
        if c.get("milestones"):
            L += ["", "Evidence milestones:"] + [f"- {m['when']}: {m['what']}" for m in c["milestones"]]
    nots = [n for n in ledger.get("not_established", [])]
    L += ["", "## What is not established", ""] + ([f"- {n}" for n in nots] or ["- (nothing recorded: fill this in)"])
    return "\n".join(L) + "\n"


def main(argv):
    if len(argv) >= 2 and argv[0] == "check":
        fs = check(load(argv[1]))
        for x in fs:
            print(f"{x['level'].upper()}: {x['claim']}: {x['text']}")
        print(f"{len(fs)} findings")
        return 1 if any(x["level"] == "error" for x in fs) else 0
    if len(argv) >= 2 and argv[0] == "report":
        sys.stdout.reconfigure(encoding="utf-8")
        print(report(load(argv[1])))
        return 0
    if len(argv) >= 2 and argv[0] == "lint":
        n = 0
        for p in argv[1:]:
            with open(p, encoding="utf-8") as fh:
                for x in lint(fh.read()):
                    n += 1
                    print(f"{p}:{x['line']}: {x['text']}  [{x['pattern']}]")
        return 1 if n else 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
