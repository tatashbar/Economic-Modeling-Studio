#!/usr/bin/env python3
"""Literature and priority sweep for the Open Problems Lab (OPL). Standard library, plus the `gh` command
for GitHub (optional).

A sweep looks for earlier or competing work on a result: the paper itself and its versions (arXiv), the works
that cite it (OpenAlex, Semantic Scholar), the published record (Crossref), and code, issues and pull requests
on GitHub, globally and in a configurable list of public proof repositories.

Its output always has two tables: what was SEARCHED (query, number of hits, the first links) and what was NOT
SEARCHED (with the reason). A search that returns nothing counts as searched only after two checks:
  - the target is the one requested: a GitHub repository that has been renamed or moved still answers some
    requests under its old name (a redirect) but returns an empty list, with success, for searches. The
    sweep asks for the repository's full name first, flags a mismatch, and searches under the new name;
  - a canary query that must hit (for a repository: its latest issue or pull request; for an API: the paper
    itself) does hit.
Otherwise the source goes to NOT SEARCHED. A sweep never says that a result is new; the most it supports is
"not found in a bounded search", followed by the two tables.

No personal data is sent: only the arXiv number and the phrases given. Requests carry a generic client name
and no contact address; a source that refuses or throttles such requests is listed as NOT SEARCHED.

  python tools/sweep.py <arXiv id> [--phrase "..."]... [--repo owner/name]... [--out report.md] [--json out.json]
"""
import argparse
import datetime as dt
import json
import os
import re
import shutil
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import opl_config  # noqa: E402

UA = "OPL-sweep/1.0 (generic research client)"
TIMEOUT = 30
NOT_COVERED = [
    ("Google Scholar", "no public interface; not searched by this tool"),
    ("publisher full texts and conference proceedings not indexed by OpenAlex or Crossref", "not reachable by this tool"),
    ("code hosts other than GitHub (GitLab, Codeberg, personal pages)", "not covered by this tool"),
    ("private repositories, unpublished work, talks and slides", "not searchable"),
    ("full texts of citing papers", "only titles and identifiers are read, not the texts"),
    ("GitHub branches other than the default, forks, and files GitHub does not index", "GitHub code search covers "
     "default branches only; work on a side branch is invisible to it"),
]


def now():
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")


def http_get(url, accept="application/json"):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": accept})
    with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
        return r.status, r.read().decode("utf-8", "replace")


def norm_arxiv(x):
    x = x.strip()
    x = re.sub(r"^(arxiv:|https?://arxiv\.org/(abs|pdf)/)", "", x, flags=re.I)
    return re.sub(r"v\d+$", "", x.replace(".pdf", ""))


def find_gh(name="gh", cfg=None):
    """The gh command: OPL_GH, then the `gh_command` setting, then PATH, then the usual Windows location."""
    for c in (os.environ.get("OPL_GH"), (cfg or {}).get("gh_command"), name,
              os.path.join(os.environ.get("ProgramFiles", r"C:\Program Files"), "GitHub CLI", "gh.exe")):
        if c and (shutil.which(c) or (os.path.isfile(c) and c.lower().endswith(".exe"))):
            return shutil.which(c) or c
    return None


class Sweep:
    def __init__(self, arxiv, phrases=(), repos=None, gh="gh", http=http_get, run=None):
        self.arxiv = norm_arxiv(arxiv)
        self.phrases = [p for p in phrases if p]
        cfg = opl_config.load()
        self.repos = list(repos if repos is not None else cfg.get("proof_repositories", []))
        self.gh = find_gh(gh, cfg)
        self.http = http
        self.run_cmd = run or self._run
        self.searched, self.not_searched, self.flags = [], [], []
        self.paper = {}

    # ------------------------------------------------------------ helpers
    def _run(self, args):
        p = subprocess.run(args, capture_output=True, text=True, encoding="utf-8", timeout=120)
        return p.returncode, p.stdout, p.stderr

    def hit(self, source, query, items, note=""):
        self.searched.append({"source": source, "query": query, "hits": len(items), "first": items[:5], "note": note})

    def miss(self, source, query, reason):
        self.not_searched.append({"source": source, "query": query, "reason": reason})

    def get_json(self, source, url, query):
        try:
            status, body = self.http(url)
            return json.loads(body)
        except urllib.error.HTTPError as x:
            reason = f"HTTP {x.code}" + (" (throttled or refused)" if x.code in (403, 429) else "")
        except Exception as x:  # network down, timeout, bad JSON
            reason = f"{type(x).__name__}: {x}"[:160]
        self.miss(source, query, reason)
        return None

    # ------------------------------------------------------------ arXiv
    def arxiv_paper(self):
        q = f"id_list={self.arxiv}"
        try:
            _, body = self.http(f"http://export.arxiv.org/api/query?{q}", accept="application/atom+xml")
        except Exception as x:
            self.miss("arXiv", q, f"{type(x).__name__}: {x}"[:160])
            return False
        ns = {"a": "http://www.w3.org/2005/Atom"}
        root = ET.fromstring(body)
        ent = [e for e in root.findall("a:entry", ns) if e.find("a:title", ns) is not None]
        if not ent:
            self.miss("arXiv", q, "canary failed: the paper itself was not returned")
            return False
        e = ent[0]
        self.paper = {"title": " ".join(e.find("a:title", ns).text.split()),
                      "authors": [a.find("a:name", ns).text for a in e.findall("a:author", ns)],
                      "id": e.find("a:id", ns).text, "updated": e.find("a:updated", ns).text[:10],
                      "published": e.find("a:published", ns).text[:10]}
        self.hit("arXiv", q, [self.paper["id"]], f"latest version {self.paper['id'].rsplit('/', 1)[-1]}, "
                 f"updated {self.paper['updated']}")
        return True

    def arxiv_phrases(self):
        ns = {"a": "http://www.w3.org/2005/Atom"}
        for ph in self.phrases:
            q = "search_query=" + urllib.parse.quote(f'all:"{ph}"') + "&max_results=20&sortBy=submittedDate"
            try:
                _, body = self.http(f"http://export.arxiv.org/api/query?{q}", accept="application/atom+xml")
                ids = [e.find("a:id", ns).text for e in ET.fromstring(body).findall("a:entry", ns)]
                self.hit("arXiv phrase search", f'all:"{ph}" (20 newest)', ids)
            except Exception as x:
                self.miss("arXiv phrase search", ph, f"{type(x).__name__}: {x}"[:160])

    # ------------------------------------------------------------ citations
    def openalex(self):
        doi = f"10.48550/arXiv.{self.arxiv}"
        q = f"works/doi:{doi}"
        w = self.get_json("OpenAlex", f"https://api.openalex.org/{q}", q)
        if not w:
            return
        if not w.get("id"):
            self.miss("OpenAlex", q, "canary failed: the paper itself was not found")
            return
        wid = w["id"].rsplit("/", 1)[-1]
        q2 = f"works?filter=cites:{wid}&per-page=50"
        c = self.get_json("OpenAlex cited-by", f"https://api.openalex.org/{q2}", q2)
        if c is not None:
            items = [f"{r.get('publication_year')} {r.get('display_name', '')[:90]} {r.get('doi') or r.get('id')}"
                     for r in c.get("results", [])]
            self.hit("OpenAlex cited-by", q2, items, f"{c.get('meta', {}).get('count', len(items))} citing works "
                     f"(paper found: {w.get('display_name', '')[:60]})")

    def semantic_scholar(self):
        q = f"paper/arXiv:{self.arxiv}/citations?fields=title,year,externalIds&limit=100"
        base = "https://api.semanticscholar.org/graph/v1/"
        p = self.get_json("Semantic Scholar", base + f"paper/arXiv:{self.arxiv}?fields=title,citationCount",
                          f"paper/arXiv:{self.arxiv}")
        if not p:
            return
        if not p.get("title"):
            self.miss("Semantic Scholar", q, "canary failed: the paper itself was not found")
            return
        c = self.get_json("Semantic Scholar cited-by", base + q, q)
        if c is not None:
            items = [f"{(d.get('citingPaper') or {}).get('year')} {((d.get('citingPaper') or {}).get('title') or '')[:90]}"
                     for d in c.get("data", [])]
            self.hit("Semantic Scholar cited-by", q, items, f"citationCount {p.get('citationCount')}")

    def crossref(self):
        terms = [self.paper.get("title")] + self.phrases if self.paper.get("title") else self.phrases
        for t in terms:
            q = "works?rows=20&query.bibliographic=" + urllib.parse.quote(t)
            r = self.get_json("Crossref", "https://api.crossref.org/" + q, f"query.bibliographic={t[:60]}")
            if r is not None:
                items = [f"{(i.get('title') or [''])[0][:90]} {i.get('DOI')}" for i in r.get("message", {}).get("items", [])]
                self.hit("Crossref", f"query.bibliographic={t[:60]} (20 best)", items)

    # ------------------------------------------------------------ GitHub
    def gh_json(self, args):
        code, out, err = self.run_cmd([self.gh] + args)
        if code != 0:
            raise RuntimeError((err or out).strip()[:160] or f"exit {code}")
        return json.loads(out) if out.strip() else None

    def github_global(self):
        if not self.gh:
            for kind in ("code", "issues", "prs"):
                self.miss(f"GitHub {kind} search", self.arxiv, "the gh command is not installed or not on PATH")
            return
        try:   # canary: the search back end answers and the login works
            canary = self.gh_json(["search", "repos", "stable matching", "--limit", "1", "--json", "fullName"])
            if not canary:
                raise RuntimeError("canary search returned nothing")
        except Exception as x:
            for kind in ("code", "issues", "prs"):
                self.miss(f"GitHub {kind} search", self.arxiv, f"canary failed: {x}")
            return
        for term in [self.arxiv] + self.phrases:
            for kind, fields in (("code", "repository,path,url"), ("issues", "repository,title,url"),
                                 ("prs", "repository,title,url")):
                try:
                    r = self.gh_json(["search", kind, f'"{term}"', "--limit", "30", "--json", fields]) or []
                    items = [f"{(i.get('repository') or {}).get('nameWithOwner') or (i.get('repository') or {}).get('fullName', '')} "
                             f"{i.get('path') or i.get('title', '')[:70]} {i.get('url')}" for i in r]
                    self.hit(f"GitHub {kind} search", f'"{term}"', items)
                except Exception as x:
                    self.miss(f"GitHub {kind} search", term, str(x))

    def github_repo(self, name):
        if not self.gh:
            self.miss(f"repository {name}", self.arxiv, "the gh command is not installed or not on PATH")
            return
        try:
            full = self.gh_json(["api", f"repos/{name}", "--jq", "{full_name: .full_name, has_issues: .has_issues}"])
        except Exception as x:
            self.miss(f"repository {name}", self.arxiv, f"the repository could not be read ({x}); wrong name?")
            return
        actual = full["full_name"]
        target = name
        if actual.lower() != name.lower():
            self.flags.append(f"{name} has been renamed or moved to {actual}: searched under {actual}. Searches "
                              f"under the old name can return an empty list with success.")
            target = actual
        try:   # canary: the latest issue or pull request must be listed
            latest = self.gh_json(["api", f"repos/{target}/issues?state=all&per_page=1", "--jq", "[.[].html_url]"]) or []
        except Exception as x:
            latest, err = [], str(x)
        else:
            err = ""
        terms = [self.arxiv] + self.phrases
        for term in terms:
            try:
                code_hits = self.gh_json(["search", "code", f'"{term}"', "--repo", target, "--limit", "30",
                                          "--json", "path,url"]) or []
                self.hit(f"repository {target}: code", f'"{term}"', [f"{i['path']} {i['url']}" for i in code_hits])
            except Exception as x:
                self.miss(f"repository {target}: code", term, str(x))
            if not latest:
                self.miss(f"repository {target}: issues and pull requests", term,
                          "canary failed: the repository lists no issue or pull request" + (f" ({err})" if err else ""))
                continue
            try:
                iss = self.gh_json(["search", "issues", f'"{term}"', "--repo", target, "--include-prs", "--limit", "30",
                                    "--json", "title,url"]) or []
                self.hit(f"repository {target}: issues and pull requests", f'"{term}"',
                         [f"{i['title'][:70]} {i['url']}" for i in iss], f"canary hit: {latest[0]}")
            except Exception as x:
                self.miss(f"repository {target}: issues and pull requests", term, str(x))

    # ------------------------------------------------------------ run and report
    def run(self, online=True):
        if not online:
            for s in ("arXiv", "OpenAlex", "Semantic Scholar", "Crossref", "GitHub"):
                self.miss(s, self.arxiv, "offline run")
        else:
            self.arxiv_paper()
            self.arxiv_phrases()
            self.openalex()
            self.semantic_scholar()
            self.crossref()
            self.github_global()
            for r in self.repos:
                self.github_repo(r)
        for s, why in NOT_COVERED:
            self.miss(s, "-", why)
        return self.report()

    def report(self):
        return {"arxiv": self.arxiv, "when": now(), "paper": self.paper, "phrases": self.phrases,
                "searched": self.searched, "not_searched": self.not_searched, "flags": self.flags,
                "verdict": "Not found in a bounded search does not establish novelty. This sweep supports at most: "
                           "'not found in a bounded search (what was searched: the SEARCHED table below)'."}


def markdown(r):
    L = [f"# Priority sweep: arXiv {r['arxiv']}", "", f"Run: {r['when']}."]
    if r["paper"]:
        p = r["paper"]
        L.append(f"Paper: {p['title']}; {', '.join(p['authors'])}; first version {p['published']}, latest {p['updated']}.")
    if r["phrases"]:
        L.append("Phrases: " + "; ".join(f'"{x}"' for x in r["phrases"]) + ".")
    L += ["", r["verdict"], ""]
    if r["flags"]:
        L += ["## Flags", ""] + [f"- {f}" for f in r["flags"]] + [""]
    L += ["## Searched", "", "| source | query | hits | first hits / note |", "|---|---|---|---|"]
    for s in r["searched"]:
        first = "; ".join(x.replace("|", "/") for x in s["first"][:3])
        L.append(f"| {s['source']} | `{s['query']}` | {s['hits']} | {(s['note'] + ' ' if s['note'] else '') + first} |")
    L += ["", "## Not searched", "", "| source | query | reason |", "|---|---|---|"]
    for s in r["not_searched"]:
        L.append(f"| {s['source']} | `{s['query']}` | {s['reason'].replace('|', '/')} |")
    L += ["", "Repeat the sweep before any claim; a sweep is dated and goes stale."]
    return "\n".join(L) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description="literature and priority sweep")
    ap.add_argument("arxiv")
    ap.add_argument("--phrase", action="append", default=[])
    ap.add_argument("--repo", action="append", help="proof repository owner/name (default: the configured list)")
    ap.add_argument("--offline", action="store_true")
    ap.add_argument("--out")
    ap.add_argument("--json")
    a = ap.parse_args(argv)
    r = Sweep(a.arxiv, a.phrase, a.repo).run(online=not a.offline)
    md = markdown(r)
    if a.out:
        with open(a.out, "w", encoding="utf-8", newline="\n") as f:
            f.write(md)
    if a.json:
        with open(a.json, "w", encoding="utf-8", newline="\n") as f:
            json.dump(r, f, indent=1)
    if not a.out:
        sys.stdout.reconfigure(encoding="utf-8")
        print(md)
    return 0


if __name__ == "__main__":
    sys.exit(main())
