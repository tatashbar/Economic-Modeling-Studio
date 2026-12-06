#!/usr/bin/env python3
"""Which AI model does which work in the studio.

Agents are grouped in three groups (hard, standard, light; docs/models/routing.json). A profile gives each group a
Claude model and an effort level, written into the `model:` and `effort:` lines of each agent in .claude/agents/,
which Claude Code reads when it runs the agent as a subagent. A profile can also name a partner model from another
provider (OpenAI, Anthropic, or any OpenAI-compatible service) that reviews work or proposes ideas through `ask`.

Usage:
  python tools/models.py profiles                 list the profiles
  python tools/models.py show                     the profile in use, each group's model and effort, and partner roles
  python tools/models.py use <profile>            choose a profile (saved in studio-config.local.yaml) and apply it
  python tools/models.py apply                    write the chosen profile into the agent files again
  python tools/models.py check                    exit 1 if an agent file does not match the chosen profile
  python tools/models.py ask --role supervisor --prompt-file brief.md --file draft.md [--dry-run]
                                                  send a request to a partner model and save the reply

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


def _read(path):
    with open(path, encoding="utf-8") as f:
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
            "base_url": spec.get("base_url"), "system": system, "user": "\n".join(parts)}


def call(req):
    provider, model = req["provider"], req["model"]
    if not model:
        raise SystemExit("no model set for this role: set roles.<role>.model in studio-config.local.yaml")
    if provider == "anthropic":
        try:
            import anthropic
        except ImportError:
            raise SystemExit("the Anthropic SDK is not installed: pip install anthropic")
        model = CLAUDE_IDS.get(model, model)
        kw = dict(model=model, max_tokens=16000, system=req["system"], messages=[{"role": "user", "content": req["user"]}])
        if req.get("effort"):
            kw["output_config"] = {"effort": req["effort"]}
        client = anthropic.Anthropic()
        if model in FALLBACK_MODELS:  # on a policy decline the request is re-run on a fallback model
            resp = client.beta.messages.create(betas=["server-side-fallback-2026-07-01"], fallbacks="default", **kw)
        else:
            resp = client.messages.create(**kw)
        if resp.stop_reason == "refusal":
            raise SystemExit("the model declined the request")
        return "".join(b.text for b in resp.content if b.type == "text"), resp.model
    if provider in ("openai", "openai-compatible"):
        try:
            from openai import OpenAI
        except ImportError:
            raise SystemExit("the OpenAI SDK is not installed: pip install openai")
        if provider == "openai":
            client = OpenAI()
            kw = dict(model=model, instructions=req["system"], input=req["user"])
            if req.get("effort"):
                kw["reasoning"] = {"effort": req["effort"]}
            resp = client.responses.create(**kw)
            return resp.output_text, model
        key_env = req.get("key_env") or "OPENAI_API_KEY"
        client = OpenAI(base_url=req["base_url"], api_key=os.environ.get(key_env, "none"))
        resp = client.chat.completions.create(model=model, messages=[
            {"role": "system", "content": req["system"]}, {"role": "user", "content": req["user"]}])
        return resp.choices[0].message.content, model
    raise SystemExit(f"unknown provider '{provider}': use openai, anthropic or openai-compatible")


def ask(role, prompt, files=(), root=ROOT, dry_run=False, overrides=None, out_dir=None):
    cfg = config(root)
    spec = {**cfg.get("roles", {}).get(role, {}), **{k: v for k, v in (overrides or {}).items() if v}}
    problems = check_files(list(files), cfg, root)
    if problems:
        raise SystemExit("not sent:\n- " + "\n- ".join(problems))
    req = build_request(role, prompt, list(files), spec)
    req["key_env"] = spec.get("key_env")
    if dry_run:
        return req, None
    if cfg.get("external_models_allowed") is not True:
        raise SystemExit("not sent: external_models_allowed is false. Set it to true under models: in "
                         "studio-config.local.yaml once your data policy allows sending this work to the provider.")
    reply, served = call(req)
    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    out_dir = out_dir or os.path.join(root, LOG_DIR)
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, f"{stamp}-{role}.md")
    sent = "".join(f"\n- `{os.path.basename(f)}` sha256 {hashlib.sha256(open(f, 'rb').read()).hexdigest()[:16]}" for f in files)
    with open(path, "w", encoding="utf-8") as f:
        f.write(f"# {role} reply\n\n- Provider: {req['provider']}\n- Model: {served}\n- Effort: {req.get('effort') or 'default'}\n"
                f"- Time: {stamp}\n- Files sent:{sent or ' none'}\n\n## Request\n\n{prompt.strip()}\n\n## Reply\n\n{reply}\n")
    return req, path


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("profiles")
    sub.add_parser("show")
    u = sub.add_parser("use")
    u.add_argument("profile")
    sub.add_parser("apply")
    sub.add_parser("check")
    a = sub.add_parser("ask")
    a.add_argument("--role", default="supervisor")
    g = a.add_mutually_exclusive_group(required=True)
    g.add_argument("--prompt")
    g.add_argument("--prompt-file")
    a.add_argument("--file", action="append", default=[])
    a.add_argument("--provider")
    a.add_argument("--model")
    a.add_argument("--effort")
    a.add_argument("--dry-run", action="store_true")
    args = ap.parse_args(argv)
    r, cfg = routing(), config()

    if args.cmd == "profiles":
        for name, p in r["profiles"].items():
            print(f"{name:<18} {p['description']}")
    elif args.cmd == "show":
        prof = r["profiles"].get(cfg["profile"], {})
        print(f"profile: {cfg['profile']}  ({prof.get('description', 'unknown profile')})")
        counts = {t: 0 for t in r["groups"]}
        for a_ in agent_names():
            counts[group_of(a_, r)] += 1
        for t, spec in prof.get("groups", {}).items():
            print(f"  {t:<9} {counts[t]:>3} agents  model {spec['model']}" + (f", effort {spec['effort']}" if spec.get("effort") and spec["model"] != "inherit" else ""))
        print(f"external models allowed: {cfg['external_models_allowed']}")
        for role, spec in cfg.get("roles", {}).items():
            print(f"  {role:<11} {spec.get('provider', '?')} {spec.get('model') or '(model not set)'}" + (f", effort {spec['effort']}" if spec.get("effort") else ""))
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
    elif args.cmd == "ask":
        prompt = args.prompt if args.prompt is not None else _read(args.prompt_file)
        req, path = ask(args.role, prompt, args.file, dry_run=args.dry_run,
                        overrides={"provider": args.provider, "model": args.model, "effort": args.effort})
        if args.dry_run:
            print(f"would send to {req['provider']} {req['model'] or '(model not set)'}, effort {req.get('effort') or 'default'}, "
                  f"{len(req['system']) + len(req['user'])} characters. Nothing was sent.")
        else:
            print(f"reply saved: {os.path.relpath(path, ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
