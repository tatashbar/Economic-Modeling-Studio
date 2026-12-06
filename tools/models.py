#!/usr/bin/env python3
"""Which AI model does which work in the studio.

Agents are grouped in three groups (hard, standard, light; docs/models/routing.json). A profile gives each group a
Claude model and an effort level, written into the `model:` and `effort:` lines of each agent in .claude/agents/,
which Claude Code reads when it runs the agent as a subagent. A profile can also name a partner model from another
provider (OpenAI, Anthropic, OpenRouter, Gemini, DeepSeek, Mistral, xAI, Groq, Together, a local model, or any
OpenAI-compatible service); several can work together, each in its own role, through `ask`, `panel` and `chain`.

Usage:
  python tools/models.py profiles                 list the profiles
  python tools/models.py show                     the profile in use, each group's model and effort, and partner roles
  python tools/models.py use <profile>            choose a profile (saved in studio-config.local.yaml) and apply it
  python tools/models.py apply                    write the chosen profile into the agent files again
  python tools/models.py check                    exit 1 if an agent file does not match the chosen profile
  python tools/models.py partners                 the partner models, their roles, and whether each key is set
  python tools/models.py test [--to all]          a short connection test to each partner
  python tools/models.py ask --role supervisor --prompt-file brief.md --file draft.md [--dry-run]
                                                  send a request to one partner (a name or a role) and save the reply
  python tools/models.py panel --to luna,carbon,deepseek --prompt-file brief.md --file draft.md
                                                  the same request to several partners at once, replies side by side
  python tools/models.py chain --steps hydrogen,luna,carbon --prompt-file brief.md
                                                  partners one after another, each reading the earlier replies

Several partners can work together, each from its own provider and with its own key: name them under `partners:`
in studio-config.local.yaml, each with a provider, a model and a role (supervisor, ideation, reviewer, worker).

`ask` sends text to an outside service. It runs only when `external_models_allowed` is true (set it in
studio-config.local.yaml), and it refuses restricted, internal or raw data and secret files.
"""
import argparse
import datetime
import hashlib
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import opl_config  # noqa: E402

ROUTING = os.path.join("docs", "models", "routing.json")
AGENTS = os.path.join(".claude", "agents")
LOG_DIR = os.path.join("production", "model-team")
CLAUDE_IDS = {"fable": "claude-fable-5-2", "opus": "claude-opus-5-5", "sonnet": "claude-sonnet-5-5", "haiku": "claude-haiku-5-5"}
FALLBACK_MODELS = ("claude-fable-5-2", "claude-fable-5-1", "claude-opus-5-5", "claude-opus-5", "claude-sonnet-5-5")
BLOCKED_PATHS = [
    (r"(^|/)data/(restricted|confidential)(/|$)", "restricted or confidential data"),
    (r"(^|/)data/(raw|processed)(/|$)", "raw or internal data (only data/external may go to an outside service)"),
    (r"(^|/)\.env(\.|$)|(^|/)credentials|\.pem$|\.key$|id_rsa|studio-config\.local\.yaml$", "a secret or personal settings file"),
]
SYSTEM = {
    "supervisor": (
        "You are the supervisor of an economic modelling team. Another AI model did the work below. Review it against "
        "the brief: correctness of the economics, the mathematics and the code, whether the evidence supports each claim, "
        "and what is missing. Be specific and cite the place in the work. Do not rewrite the work. Start with one line "
        "'VERDICT: ACCEPT' or 'VERDICT: REVISE', then numbered points, most important first."),
    "ideation": (
        "You are an idea partner for an economic modelling team. Propose distinct approaches to the problem below, "
        "each with what it would show, how to test it, its main risk and a rough cost. Say which you would try first and why. "
        "Number the approaches."),
    "reviewer": (
        "You are an independent referee. Read the work below as a careful referee of an economics journal would: "
        "what is right, what is wrong, what is unclear, what is missing. Number the points, most important first."),
    "worker": (
        "You are a member of an economic modelling team and do the task below yourself: the full work (derivations, "
        "specification, code, results), with the evidence for each claim. You cannot run code here: mark every number "
        "you did not compute, and say plainly what you could not do or check. Another model will review your work."),
}

# Providers: the address and the key variable. Any other OpenAI-compatible service: provider "openai-compatible"
# with base_url and key_env. A partner's own base_url or key_env replaces these (addresses can change; check the provider).
PROVIDERS = {
    "openai": {"key_env": "OPENAI_API_KEY"},
    "anthropic": {"key_env": "ANTHROPIC_API_KEY"},
    "openai-compatible": {},
    "openrouter": {"base_url": "https://openrouter.ai/api/v1", "key_env": "OPENROUTER_API_KEY"},
    "gemini": {"base_url": "https://generativelanguage.googleapis.com/v1beta/openai/", "key_env": "GEMINI_API_KEY"},
    "deepseek": {"base_url": "https://api.deepseek.com", "key_env": "DEEPSEEK_API_KEY"},
    "mistral": {"base_url": "https://api.mistral.ai/v1", "key_env": "MISTRAL_API_KEY"},
    "xai": {"base_url": "https://api.x.ai/v1", "key_env": "XAI_API_KEY"},
    "groq": {"base_url": "https://api.groq.com/openai/v1", "key_env": "GROQ_API_KEY"},
    "together": {"base_url": "https://api.together.xyz/v1", "key_env": "TOGETHER_API_KEY"},
    "ollama": {"base_url": "http://localhost:11434/v1"},
    "lmstudio": {"base_url": "http://localhost:1234/v1"},
}


def _read(path):
    with open(path, encoding="utf-8-sig") as f:
        return f.read()


def _sha(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def routing(root=ROOT):
    return json.loads(_read(os.path.join(root, ROUTING)))


def config(root=ROOT):
    cfg = {"profile": "single", "external_models_allowed": False, "roles": {}, "max_file_kb": 400}
    for name in opl_config.FILES:
        for k, v in opl_config._block(os.path.join(root, name), "models").items():
            if isinstance(v, dict) and isinstance(cfg.get(k), dict):
                cfg[k] = {**cfg[k], **v}
            else:
                cfg[k] = v
    return cfg


def agent_names(root=ROOT):
    return sorted(f[:-3] for f in os.listdir(os.path.join(root, AGENTS)) if f.endswith(".md"))


def group_of(agent, r):
    for group in ("hard", "light"):
        if agent in r["agents"][group]:
            return group
    return "standard"


def assignment(profile, root=ROOT):
    """{agent: {"model": ..., "effort": ...}} for a profile."""
    r = routing(root)
    if profile not in r["profiles"]:
        raise SystemExit(f"unknown profile '{profile}'. Profiles: {', '.join(r['profiles'])}")
    groups = r["profiles"][profile]["groups"]
    return {a: groups[group_of(a, r)] for a in agent_names(root)}


def _set_frontmatter(text, model, effort):
    m = re.match(r"---\r?\n(.*?)\r?\n---", text, re.S)
    if not m:
        raise ValueError("no frontmatter")
    nl = "\r\n" if "\r\n" in m.group(0) else "\n"
    lines = [l for l in m.group(1).splitlines() if not l.startswith("effort:")]
    out = []
    for l in lines:
        if l.startswith("model:"):
            out.append(f"model: {model}")
            if effort:
                out.append(f"effort: {effort}")
        else:
            out.append(l)
    return f"---{nl}" + nl.join(out) + f"{nl}---" + text[m.end():]


def apply(profile, root=ROOT):
    changed = []
    for agent, spec in assignment(profile, root).items():
        p = os.path.join(root, AGENTS, agent + ".md")
        with open(p, encoding="utf-8", newline="") as f:
            text = f.read()
        new = _set_frontmatter(text, spec["model"], spec.get("effort") if spec["model"] != "inherit" else None)
        if new != text:
            with open(p, "w", encoding="utf-8", newline="") as f:
                f.write(new)
            changed.append(agent)
    return changed


def mismatches(profile, root=ROOT):
    bad = []
    for agent, spec in assignment(profile, root).items():
        text = _read(os.path.join(root, AGENTS, agent + ".md"))
        fm = re.match(r"---\r?\n(.*?)\r?\n---", text, re.S).group(1)
        model = re.search(r"^model:\s*(\S+)", fm, re.M)
        effort = re.search(r"^effort:\s*(\S+)", fm, re.M)
        want_effort = spec.get("effort") if spec["model"] != "inherit" else None
        if (model.group(1) if model else None) != spec["model"] or (effort.group(1) if effort else None) != want_effort:
            bad.append(agent)
    return bad


def save_profile(profile, root=ROOT):
    """Record the profile in the untracked studio-config.local.yaml."""
    p = os.path.join(root, "studio-config.local.yaml")
    text = _read(p) if os.path.exists(p) else "# Local settings. Not tracked by git (.gitignore). Values are JSON.\n"
    line = f'  profile: "{profile}"'
    m = re.search(r"^models:[ \t]*\r?\n((?:[ \t]+.*\r?\n?|[ \t]*\r?\n)*)", text, re.M)
    if not m:
        text = text.rstrip("\n") + f"\nmodels:\n{line}\n"
    elif re.search(r"^  profile:.*$", m.group(1), re.M):
        block = re.sub(r"^  profile:.*$", line, m.group(1), count=1, flags=re.M)
        text = text[:m.start(1)] + block + text[m.end(1):]
    else:
        text = text[:m.start(1)] + line + "\n" + text[m.start(1):]
    with open(p, "w", encoding="utf-8") as f:
        f.write(text)


# ---------- partner models from other providers ----------

def check_files(files, cfg, root=ROOT):
    """Return the list of problems; empty when every file may be sent."""
    problems = []
    for f in files:
        rel = os.path.relpath(os.path.abspath(f), root).replace("\\", "/").lower()
        for pat, what in BLOCKED_PATHS:
            if re.search(pat, rel):
                problems.append(f"{f}: {what} may not be sent to an outside service")
        if os.path.exists(f) and os.path.getsize(f) > cfg.get("max_file_kb", 400) * 1024:
            problems.append(f"{f}: larger than max_file_kb ({cfg.get('max_file_kb', 400)} KB); send a summary or an extract")
        if not os.path.exists(f):
            problems.append(f"{f}: not found")
    return problems


def build_request(role, prompt, files, spec):
    system = spec.get("instructions") or SYSTEM.get(role, SYSTEM["reviewer"])
    parts = [prompt.strip()]
    for f in files:
        parts.append(f"\n----- FILE: {os.path.basename(f)} -----\n{_read(f)}\n----- END OF FILE -----")
    return {"provider": spec.get("provider", "openai"), "model": spec.get("model", ""), "effort": spec.get("effort"),
            "base_url": spec.get("base_url"), "key_env": spec.get("key_env"), "system": system, "user": "\n".join(parts)}


def resolve(target, cfg):
    """Find a partner by name, or by role. Returns (name, role, spec) with the provider's address and key filled in.

    Partners are named under `partners` (several may share a role); `roles` maps a role to one model, as before."""
    partners, roles = cfg.get("partners") or {}, cfg.get("roles") or {}
    if target in partners:
        name, spec = target, dict(partners[target])
        role = spec.get("role", "reviewer")
    elif target in roles:
        name, role, spec = target, target, dict(roles[target])
    else:
        named = [n for n, s in partners.items() if s.get("role") == target]
        if not named:
            raise SystemExit(f"no partner or role called '{target}': add it under partners: or roles: in "
                             "studio-config.local.yaml (python tools/models.py partners lists them)")
        name, spec = named[0], dict(partners[named[0]])
        role = target
    preset = PROVIDERS.get(spec.get("provider", "openai"))
    if preset is None:
        raise SystemExit(f"unknown provider '{spec.get('provider')}' for '{name}': use one of {', '.join(PROVIDERS)}")
    for k in ("base_url", "key_env"):
        if not spec.get(k) and preset.get(k):
            spec[k] = preset[k]
    return name, role, spec


def _usage(resp):
    u = getattr(resp, "usage", None)
    if u is None:
        return None
    tin = getattr(u, "input_tokens", None) or getattr(u, "prompt_tokens", None)
    tout = getattr(u, "output_tokens", None) or getattr(u, "completion_tokens", None)
    return {"input": tin, "output": tout} if tin is not None or tout is not None else None


def call(req):
    """Send one request. Returns (reply text, model that served it, token usage or None)."""
    provider, model = req["provider"], req["model"]
    if not model:
        raise SystemExit("no model set for this partner: set its model in studio-config.local.yaml")
    if provider == "anthropic":
        try:
            import anthropic
        except ImportError:
            raise SystemExit("the Anthropic SDK is not installed: pip install anthropic")
        kw = dict(model=model, max_tokens=16000, system=req["system"], messages=[{"role": "user", "content": req["user"]}])
        if req.get("effort"):
            kw["output_config"] = {"effort": req["effort"]}
        client = anthropic.Anthropic(api_key=os.environ.get(req.get("key_env") or "ANTHROPIC_API_KEY"))
        if model in FALLBACK_MODELS:  # on a policy decline the request is re-run on a fallback model
            resp = client.beta.messages.create(betas=["server-side-fallback-2026-07-01"], fallbacks="default", **kw)
        else:
            resp = client.messages.create(**kw)
        if resp.stop_reason == "refusal":
            raise SystemExit("the model declined the request")
        return "".join(b.text for b in resp.content if b.type == "text"), resp.model, _usage(resp)
    try:
        from openai import OpenAI
    except ImportError:
        raise SystemExit("the OpenAI SDK is not installed: pip install openai")
    if provider == "openai" and not req.get("base_url"):
        client = OpenAI(api_key=os.environ.get(req.get("key_env") or "OPENAI_API_KEY"))
        kw = dict(model=model, instructions=req["system"], input=req["user"])
        if req.get("effort"):
            kw["reasoning"] = {"effort": req["effort"]}
        resp = client.responses.create(**kw)
        return resp.output_text, model, _usage(resp)
    if not req.get("base_url"):
        raise SystemExit(f"provider '{provider}' needs base_url: set it for this partner in studio-config.local.yaml")
    key_env = req.get("key_env")
    client = OpenAI(base_url=req["base_url"], api_key=(os.environ.get(key_env) if key_env else None) or "none")
    resp = client.chat.completions.create(model=model, messages=[
        {"role": "system", "content": req["system"]}, {"role": "user", "content": req["user"]}])
    return resp.choices[0].message.content, model, _usage(resp)


def claude_id(name, cfg):
    """The exact Claude model for a short name (fable, opus, sonnet, haiku). `claude_ids` in the settings replaces the
    built-in list, so a new Claude version can be used before the studio is updated; a full model id is used as given."""
    return {**CLAUDE_IDS, **(cfg.get("claude_ids") or {})}.get(name, name)


def _verdict(reply):
    m = re.search(r"VERDICT:\s*(ACCEPT|REVISE)", reply or "")
    return m.group(1) if m else ""


def _send(target, prompt, files, cfg, root, dry_run=False, overrides=None, out_dir=None, instructions=None):
    """Send one request to one partner and save the reply. Returns a record of what was sent and received."""
    name, role, spec = resolve(target, cfg)
    spec.update({k: v for k, v in (overrides or {}).items() if v})
    if instructions:
        spec["instructions"] = instructions
    problems = check_files(list(files), cfg, root)
    if problems:
        raise SystemExit("not sent:\n- " + "\n- ".join(problems))
    req = build_request(role, prompt, list(files), spec)
    if req["provider"] == "anthropic":
        req["model"] = claude_id(req["model"], cfg)
    rec = {"name": name, "role": role, "provider": req["provider"], "model": req["model"], "req": req,
           "reply": None, "served": None, "usage": None, "path": None}
    if dry_run:
        return rec
    if cfg.get("external_models_allowed") is not True:
        raise SystemExit("not sent: external_models_allowed is false. Set it to true under models: in "
                         "studio-config.local.yaml once your data policy allows sending this work to the provider.")
    reply, served, usage = call(req)
    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    out_dir = out_dir or os.path.join(root, LOG_DIR)
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, f"{stamp}-{name}.md")
    sent = "".join(f"\n- `{os.path.basename(f)}` sha256 {_sha(f)[:16]}" for f in files)
    tokens = f"{usage.get('input')} in, {usage.get('output')} out" if usage else "not reported"
    with open(path, "w", encoding="utf-8") as f:
        f.write(f"# {name} reply ({role})\n\n- Provider: {req['provider']}\n- Model: {served}\n"
                f"- Effort: {req.get('effort') or 'default'}\n- Tokens: {tokens}\n- Time: {stamp}\n"
                f"- Files sent:{sent or ' none'}\n\n## Request\n\n{prompt.strip()}\n\n## Reply\n\n{reply}\n")
    rec.update(reply=reply, served=served, usage=usage, path=path)
    return rec


def ask(role, prompt, files=(), root=ROOT, dry_run=False, overrides=None, out_dir=None):
    """Send a request to one partner (a partner name or a role). Returns (request, path of the saved reply or None)."""
    rec = _send(role, prompt, files, config(root), root, dry_run, overrides, out_dir)
    return rec["req"], rec["path"]


def partner_names(cfg):
    """Every partner that can be called: the named partners, then roles not already covered by a name."""
    return list(cfg.get("partners") or {}) + [r for r, s in (cfg.get("roles") or {}).items() if s.get("model")]


def _expand(targets, cfg):
    """Turn a list of names, roles or 'all' into partner names; a role stands for every partner with that role."""
    out = []
    for t in targets:
        if t == "all":
            out += partner_names(cfg)
            continue
        partners = cfg.get("partners") or {}
        named = [n for n, s in partners.items() if s.get("role") == t] if t not in partners else []
        out += named or [t]
    return list(dict.fromkeys(out))


def _report(kind, prompt, records, root, out_dir=None):
    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    out_dir = out_dir or os.path.join(root, LOG_DIR)
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, f"{stamp}-{kind}.md")
    lines = [f"# {kind.capitalize()}: {len(records)} partner models\n", "| Partner | Role | Provider | Model | Result | Tokens (in/out) |",
             "|---|---|---|---|---|---|"]
    for r in records:
        result = r.get("error") or _verdict(r.get("reply")) or ("replied" if r.get("reply") else "dry run")
        tok = f"{r['usage'].get('input')}/{r['usage'].get('output')}" if r.get("usage") else ""
        lines.append(f"| {r['name']} | {r['role']} | {r['provider']} | {r.get('served') or r['model']} | {result} | {tok} |")
    verdicts = [_verdict(r.get("reply")) for r in records if _verdict(r.get("reply"))]
    if verdicts:
        lines.append(f"\nVerdicts: ACCEPT {verdicts.count('ACCEPT')}, REVISE {verdicts.count('REVISE')}. "
                     "A majority is not proof: check each point that claims an error.")
    lines.append(f"\n## Request\n\n{prompt.strip()}\n")
    for r in records:
        lines.append(f"\n## {r['name']} ({r['role']}, {r['provider']} {r.get('served') or r['model']})\n\n"
                     f"{r.get('reply') or r.get('error') or '(dry run: nothing sent)'}\n")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    return path


def panel(targets, prompt, files=(), root=ROOT, dry_run=False, out_dir=None):
    """Send the same request to several partners at once; each answers in its own role. One failure does not stop the others."""
    from concurrent.futures import ThreadPoolExecutor
    cfg = config(root)
    names = _expand(targets, cfg)
    if not names:
        raise SystemExit("no partners to ask: name them with --to, or add partners in studio-config.local.yaml")
    problems = check_files(list(files), cfg, root)
    if problems:
        raise SystemExit("not sent:\n- " + "\n- ".join(problems))

    def one(n):
        try:
            return _send(n, prompt, files, cfg, root, dry_run, out_dir=out_dir)
        except SystemExit as e:
            name, role, spec = n, "?", {}
            try:
                name, role, spec = resolve(n, cfg)
            except SystemExit:
                pass
            return {"name": name, "role": role, "provider": spec.get("provider", "?"), "model": spec.get("model", "?"),
                    "error": f"FAILED: {e}"}
        except Exception as e:  # a provider error (rate limit, unknown model) is reported, not raised
            name, role, spec = resolve(n, cfg)
            return {"name": name, "role": role, "provider": spec.get("provider", "?"), "model": spec.get("model", "?"),
                    "error": f"FAILED: {type(e).__name__}: {str(e)[:300]}"}

    with ThreadPoolExecutor(max_workers=max(1, int(cfg.get("max_parallel", 5)))) as ex:
        records = list(ex.map(one, names))
    path = None if dry_run else _report("panel", prompt, records, root, out_dir)
    return records, path


def chain(steps, prompt, files=(), root=ROOT, dry_run=False, out_dir=None):
    """Run partners one after another: each gets the task, the files and every earlier reply.
    For example a worker drafts, a supervisor reviews, a reviewer reads both. Stops at the first failure."""
    cfg = config(root)
    records, history = [], ""
    for n in steps:
        text = prompt.strip() + (f"\n\n===== EARLIER REPLIES IN THIS CHAIN =====\n{history}" if history else "")
        rec = _send(n, text, files, cfg, root, dry_run, out_dir=out_dir)
        records.append(rec)
        reply = rec["reply"] if not dry_run else f"(reply of {rec['name']} would appear here)"
        history += f"\n----- REPLY FROM {rec['name']} ({rec['role']}, {rec['model']}) -----\n{reply}\n----- END OF REPLY -----\n"
    path = None if dry_run else _report("chain", prompt, records, root, out_dir)
    return records, path


def partners_table(root=ROOT):
    cfg = config(root)
    rows = []
    for n in partner_names(cfg):
        name, role, spec = resolve(n, cfg)
        key = spec.get("key_env")
        state = "no key needed" if not key else ("key set" if os.environ.get(key) else "key NOT set")
        rows.append(f"  {name:<14} {role:<11} {spec.get('provider', 'openai'):<12} {spec.get('model') or '(model not set)':<34} {key or '-'} ({state})")
    return rows


TEST_INSTRUCTIONS = "This is a connection test. Reply in two lines: first 'OK', then the exact name of the model you are."


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("profiles")
    sub.add_parser("show")
    u = sub.add_parser("use")
    u.add_argument("profile")
    sub.add_parser("apply")
    sub.add_parser("check")
    sub.add_parser("partners")
    t = sub.add_parser("test")
    t.add_argument("--to", default="all")
    t.add_argument("--dry-run", action="store_true")

    def request_args(p):
        g = p.add_mutually_exclusive_group(required=True)
        g.add_argument("--prompt")
        g.add_argument("--prompt-file")
        p.add_argument("--file", action="append", default=[])
        p.add_argument("--dry-run", action="store_true")

    a = sub.add_parser("ask")
    a.add_argument("--role", default="supervisor", help="a partner name or a role")
    request_args(a)
    a.add_argument("--provider")
    a.add_argument("--model")
    a.add_argument("--effort")
    pn = sub.add_parser("panel")
    pn.add_argument("--to", required=True, help="partner names or roles, comma separated, or all")
    request_args(pn)
    ch = sub.add_parser("chain")
    ch.add_argument("--steps", required=True, help="partner names or roles in order, comma separated")
    request_args(ch)
    args = ap.parse_args(argv)
    r, cfg = routing(), config()

    if args.cmd == "profiles":
        for name, p in r["profiles"].items():
            print(f"{name:<18} {p['description']}")
    elif args.cmd == "show":
        prof = r["profiles"].get(cfg["profile"], {})
        print(f"profile: {cfg['profile']}  ({prof.get('description', 'unknown profile')})")
        counts = {t_: 0 for t_ in r["groups"]}
        for a_ in agent_names():
            counts[group_of(a_, r)] += 1
        for t_, spec in prof.get("groups", {}).items():
            print(f"  {t_:<9} {counts[t_]:>3} agents  model {spec['model']}" + (f", effort {spec['effort']}" if spec.get("effort") and spec["model"] != "inherit" else ""))
        print(f"external models allowed: {cfg['external_models_allowed']}")
        rows = partners_table()
        print("partner models:" if rows else "partner models: none set")
        for row in rows:
            print(row)
        bad = mismatches(cfg["profile"]) if cfg["profile"] in r["profiles"] else []
        if bad:
            print(f"{len(bad)} agent files do not match the profile: run python tools/models.py apply")
    elif args.cmd == "use":
        changed = apply(args.profile)
        save_profile(args.profile)
        print(f"profile {args.profile} saved in studio-config.local.yaml; {len(changed)} agent files updated. "
              "Start a new session so the agents are loaded again.")
    elif args.cmd == "apply":
        print(f"{len(apply(cfg['profile']))} agent files updated to profile {cfg['profile']}")
    elif args.cmd == "check":
        bad = mismatches(cfg["profile"])
        print("ok" if not bad else f"{len(bad)} agent files differ from profile {cfg['profile']}: {', '.join(bad[:10])}")
        return 1 if bad else 0
    elif args.cmd == "partners":
        rows = partners_table()
        print("\n".join(rows) if rows else "no partner models: add them under partners: in studio-config.local.yaml")
    elif args.cmd == "test":
        failed = 0
        for n in _expand(args.to.split(","), cfg):
            try:
                rec = _send(n, "Connection test.", (), cfg, ROOT, args.dry_run, instructions=TEST_INSTRUCTIONS)
                if args.dry_run:
                    print(f"{rec['name']:<14} would send to {rec['provider']} {rec['model']}. Nothing was sent.")
                else:
                    print(f"{rec['name']:<14} {rec['provider']} {rec['model']}: " + " / ".join((rec["reply"] or "").strip().splitlines()[:2]))
            except Exception as e:
                failed += 1
                print(f"{n:<14} FAILED: {str(e).strip().splitlines()[-1][:300] if str(e).strip() else type(e).__name__}")
            except SystemExit as e:
                failed += 1
                print(f"{n:<14} FAILED: {e}")
        return 1 if failed else 0
    elif args.cmd in ("ask", "panel", "chain"):
        prompt = args.prompt if args.prompt is not None else _read(args.prompt_file)
        if args.cmd == "ask":
            rec = _send(args.role, prompt, args.file, cfg, ROOT, args.dry_run,
                        overrides={"provider": args.provider, "model": args.model, "effort": args.effort})
            if args.dry_run:
                req = rec["req"]
                print(f"would send to {req['provider']} {req['model'] or '(model not set)'}, effort {req.get('effort') or 'default'}, "
                      f"{len(req['system']) + len(req['user'])} characters. Nothing was sent.")
            else:
                print(f"reply saved: {os.path.relpath(rec['path'], ROOT)}")
            return 0
        records, path = (panel(args.to.split(","), prompt, args.file, dry_run=args.dry_run) if args.cmd == "panel"
                         else chain(args.steps.split(","), prompt, args.file, dry_run=args.dry_run))
        for rec in records:
            status = rec.get("error") or ("would send" if args.dry_run else _verdict(rec.get("reply")) or "replied")
            print(f"  {rec['name']:<14} {rec['role']:<11} {rec['provider']} {rec['model']}: {status}")
        if path:
            print(f"all replies side by side: {os.path.relpath(path, ROOT)}")
        elif args.dry_run:
            print("Nothing was sent.")
        return 1 if any(rec.get("error") for rec in records) else 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
