#!/usr/bin/env python3
"""Settings of the Open Problems Lab (OPL): the `research:` block of studio-config.yaml, overlaid by an
untracked studio-config.local.yaml (personal details such as the author's name and ORCID belong there).

Each setting is one line `  key: <value>` under `research:`, where the value is written in JSON (which YAML
also reads): a string in double quotes, a number, true/false, or a list or object in JSON form.
"""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FILES = ("studio-config.yaml", "studio-config.local.yaml")


def _block(path, name="research"):
    out = {}
    if not os.path.exists(path):
        return out
    inside = False
    with open(path, encoding="utf-8-sig") as f:  # a file saved by Windows PowerShell starts with a BOM
        for line in f:
            if not line.strip() or line.lstrip().startswith("#"):
                continue
            if not line.startswith(" "):
                inside = line.split(":", 1)[0].strip() == name
                continue
            if inside and line.startswith("  ") and not line.startswith("   "):
                key, _, val = line.strip().partition(":")
                val = val.split(" #", 1)[0].strip() if not val.strip().startswith(("\"", "[", "{")) else val.strip()
                try:
                    out[key.strip()] = json.loads(val)
                except json.JSONDecodeError:
                    out[key.strip()] = val.strip().strip('"')
    return out


def load(root=ROOT):
    cfg = {}
    for name in FILES:
        for k, v in _block(os.path.join(root, name)).items():
            if isinstance(v, dict) and isinstance(cfg.get(k), dict):
                cfg[k] = {**cfg[k], **v}
            elif isinstance(v, list) and k.startswith("extra_"):
                base = k[len("extra_"):]
                cfg[base] = list(cfg.get(base, [])) + v
            else:
                cfg[k] = v
    return cfg


if __name__ == "__main__":
    print(json.dumps(load(), indent=1))
