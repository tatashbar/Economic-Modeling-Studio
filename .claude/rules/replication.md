---
paths:
  - "replication/**"
---
# Rules: Replication of papers (Paper Replication Lab)

- Four levels, never merged: **reproduction** (the authors' code and data, rerun in a clean environment), **reimplementation** (new code written from the paper's text only, without reading the authors' code), **reanalysis** (the same data with other reasonable choices) and **extension** (new data: other years, units or vintages). Each attempt in `replication.json` names its level
- Every claim has a location (table, column, row, page), the value as printed and its precision; headline claims (abstract, introduction, conclusion) are marked and checked first
- Status uses the fixed words of `tools/replication.py`: "reproduced exactly", "reproduced within tolerance", "same direction and significance" (for sentences), "same sign and significance, different size", "same sign, different significance", "opposite sign", "not reproduced", "not tested" (with the reason). The tolerance and significance level are set in the ledger before attempts are compared
- Extent and size are reported together: how many claims hold (headline and all, "k of n"), and by how much the numbers differ (relative differences, ratios, the original confidence interval and the replication's prediction interval). A change in significance with a small change in the estimate is reported as such, not as a failure
- Every gap has a root cause from the fixed list (data vintage, data not available, sample definition, undocumented step, ambiguous description, error in the original code, typo in the paper, software or version, randomness or seed, error in our attempt, unknown)
- What was not tested is listed with the reason; the replication package search lists what was searched and what was not
- Reanalysis variants are written down, with reasons, before any is run, and all are reported
- Numbers in a replication report come from `python tools/replication.py assess`, never typed by hand; reports pass `python tools/replication.py lint` (no judgment of intent, no overstatement: a gap is a difference between two computations, not a verdict on the authors)
- Those who run an attempt do not assess it; a reimplementation is independent only if the authors' code was not read
- Data licenses are respected; restricted data never go into prompts or outside services; nothing is downloaded without the person's yes
- Letters to authors are drafts; nothing is sent or published without the person's explicit yes
