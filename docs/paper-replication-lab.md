# Paper Replication Lab (PRL)

Give the studio a paper or a working paper, usually a PDF, and find out **to what extent its results hold** and **by how much** the replicated numbers differ from the published ones.

The lab has ten agents in the area *Paper Replication & Robustness*, eight commands, one rule (`.claude/rules/replication.md`) and one tool (`tools/replication.py`). It complements `/replicate`, which reruns the studio's own models from their replication packages: the lab is for other people's papers.

## Quick start

```
/replicate-paper path/to/paper.pdf
```

The orchestrator reads the paper, agrees the scope with you (which claims, which levels, what tolerance), and then runs the steps below. Each step can also be run on its own.

| Step | Command | Primary agent | Output |
|---|---|---|---|
| 1. List the claims | `/extract-claims` | `paper-claims-extractor` | `replication.json` with every claim, its location, the value as printed and its precision; headline claims marked |
| 2. Find code and data | `/find-replication-package` | `replication-package-locator` | what was found, licenses and access, what was searched and what was not |
| 3a. Rerun the authors' code | `/reproduce-results` | `computational-reproduction-specialist` | `reproduction` attempts with environment and every manual step |
| 3b. Rewrite from the text | `/reimplement-paper` | `independent-reimplementation-specialist` | `reimplementation` attempts and a list of what the text left ambiguous |
| 4. Vary reasonable choices | `/reanalyze-robustness` | `robustness-reanalysis-specialist` | `reanalysis` and `extension` attempts, variants fixed before any is run |
| 5. Judge | `/assess-replication` | `replication-assessment-specialist` | status of every claim, extent and size, from the ledger alone |
| 6. Report | `/replication-report` | `replication-report-writer` | `report.md`, and on request a neutral draft letter to the authors |

`data-reconstruction-specialist` rebuilds the data from public sources when the authors' data are missing, and `theory-and-model-results-checker` handles results that rest on a model (DSGE, CGE, game-theoretic) or on a derivation.

## Four levels

| Level | Data | Code | Question it answers |
|---|---|---|---|
| reproduction | the authors' | the authors' | does the package produce the paper's numbers? |
| reimplementation | the authors' or the same sources | new, written from the text only | does the description suffice? |
| reanalysis | the same | new or the authors' | do the results survive other reasonable choices? |
| extension | new (years, units, vintages) | the same as the baseline | do the results hold outside the original sample? |

The levels are never merged: a reimplementation is not reported as a reproduction, and a reimplementation is independent only if the authors' code was not read.

## How far, and by how much

`tools/replication.py assess` compares every attempt with the value the paper prints and gives it one of fixed status words:

| Status | Meaning |
|---|---|
| reproduced exactly | equal at the precision the paper prints |
| reproduced within tolerance | relative difference within the ledger's tolerance (5% by default) |
| same direction and significance | a sentence ("positive and significant in all specifications") holds |
| same sign and significance, different size | outside the tolerance, same conclusion |
| same sign, different significance | significant in one and not in the other (weak evidence of a difference in itself) |
| opposite sign | |
| not reproduced | a count, share or statistic outside the tolerance |
| not tested | with the reason |

For each claim it also reports the relative difference, the ratio of effects, sign and significance agreement, whether the replicated estimate falls in the original confidence interval and in the prediction interval an independent replication would be expected to fall in (Patil, Peng and Leek 2016), and for reanalysis and extension variants "holds in k of n variants" with the median and range of ratios. The summary gives the extent (claims reproduced, headline and all) and the size (median and largest differences). Every gap has a root cause from a fixed list (data vintage, sample definition, undocumented step, ambiguous description, error in the original code, typo in the paper, software or version, randomness, error in our attempt, unknown).

## The tool

```
python tools/replication.py init replication/<short>/replication.json
python tools/replication.py scan paper.pdf --out draft.json      # draft claims: coefficients with stars and standard errors
python tools/replication.py check replication/<short>/replication.json
python tools/replication.py assess replication/<short>/replication.json --out report.md --json assessment.json
python tools/replication.py lint report.md                       # wording that judges intent or overstates
```

`scan` reads PDF text with `pdftotext` if installed, otherwise `pypdf` or PyMuPDF, and finds coefficients with standard errors in the two usual layouts (on the same line, or on the line below). Its output is a draft: every number is confirmed against the page before it enters the ledger.

Outside agents use the same functions through the protocol: `prl.scan`, `prl.check`, `prl.assess` and `prl.lint`.

## The ledger

```json
{
 "paper": {"title": "...", "authors": "...", "source": "...", "version": "...", "read": "...", "type": "empirical"},
 "package": {"status": "found", "where": "...", "searched": ["..."], "not_searched": ["..."], "date": "..."},
 "settings": {"rel_tol": 0.05, "alpha": 0.05},
 "claims": [
  {"id": "T2.c3.debt", "kind": "coefficient", "location": "Table 2, column (3), row debt", "headline": true,
   "original": {"value": -0.034, "se": 0.015, "decimals": 3, "stars": "**"},
   "attempts": [
    {"level": "reproduction", "label": "authors' code", "value": -0.0338, "se": 0.0151, "environment": "Stata 18, Windows 11"},
    {"level": "reanalysis", "label": "clustered by country", "value": -0.031, "se": 0.019}
   ]},
  {"id": "S.abstract", "kind": "text", "location": "Abstract", "headline": true,
   "quote": "Higher debt lowers growth.", "original": {"sign": "-", "significant": true}, "attempts": []}
 ]
}
```

Kinds: `coefficient`, `statistic`, `share`, `count`, `text`. Claims without attempts carry `not_tested_reason`.

## Worked example

`replication/examples/toy-ols/` is a made-up paper with synthetic data and deliberate slips in its printed table: a number reproduced exactly, a transposed digit, a column the code cannot produce, a count and a headline sentence. One command runs the reproduction, a reimplementation from the text, four reanalysis variants fixed in advance, and the assessment:

```
python replication/examples/toy-ols/run_example.py
```

## Rules in short

- Headline claims first; what was not tested is listed with the reason.
- Variants are written down before any is run, and all are reported.
- Those who run an attempt do not assess it.
- Numbers in the report come from the tool, never typed by hand.
- A gap is a difference between two computations, not a verdict on the authors.
- Data licenses are respected; nothing is downloaded, sent or published without the person's yes.

## References

- Clemens (2017, *Journal of Economic Surveys*) — the meaning of failed replications: a review and proposal
- Patil, Peng and Leek (2016, *Perspectives on Psychological Science*) — what should researchers expect when they replicate studies?
- Gelman and Stern (2006, *American Statistician*) — the difference between "significant" and "not significant" is not itself statistically significant
- Simonsohn, Simmons and Nelson (2020, *Nature Human Behaviour*) — specification curve analysis
- Chang and Li (2022, *Critical Finance Review*) — is economics research replicable?
- Brodeur, Mikola, Cook et al. (2024, *Nature*) — mass reproducibility and replicability: a new hope
- Vilhuber (2020, *Harvard Data Science Review*) — reproducibility and replicability in economics
