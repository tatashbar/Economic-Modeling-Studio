# Replication report: A toy paper for the Paper Replication Lab

- Paper: Fictitious authors, replication/examples/toy-ols/paper/paper.tex (version: Version 1)
- Read: whole paper
- Replication package: found (authors_code/ and data/ in this folder)
- Tolerance: relative difference up to 5.0%; significance level 0.05
- Assessed: 2026-11-29

## Extent: how far the results hold

**Headline claims.** 3 of 3 tested claims reproduced (exactly or within tolerance); 0 not tested. Variants: the claim holds in 8 of 8 reanalysis and extension variants.

**All claims.** 5 of 6 tested claims reproduced (exactly or within tolerance); 0 not tested. Variants: the claim holds in 8 of 8 reanalysis and extension variants.

| Status | Headline | All |
|---|---:|---:|
| reproduced exactly | 1 | 3 |
| reproduced within tolerance | 1 | 1 |
| same direction and significance | 1 | 1 |
| same sign and significance, different size | 0 | 1 |
| same sign, different significance | 0 | 0 |
| opposite sign | 0 | 0 |
| not reproduced | 0 | 0 |
| not tested | 0 | 0 |

## Size: by how much

Median absolute relative difference (reproduction or reimplementation): 0.3%; largest: 10.1%.

Relative difference is (replicated - original) / |original|: for a negative coefficient a negative difference means a larger effect in absolute value; the ratio replicated / original is above 1 when the effect is larger.

| Claim | Location | Original | Replicated | Rel. diff. | Ratio | Same sign | Sig. orig./repl. | In orig. CI | Status | Cause |
|---|---|---:|---:|---:|---:|:-:|:-:|:-:|---|---|
| T1.c1.x ★ | Table 1, column (1), row x | 0.620 | 0.620 | 0.0% | 1.000 | yes | yes/yes | yes | reproduced exactly |  |
| T1.c2.x ★ | Table 1, column (2), row x | 0.557 | 0.575 | 3.2% | 1.032 | yes | yes/yes | yes | reproduced within tolerance | typo in the paper |
| T1.c2.z | Table 1, column (2), row z | 0.084 | 0.084 | -0.3% | 0.997 | yes | no/no | yes | reproduced exactly |  |
| T1.c3.x | Table 1, column (3), row x | 0.681 | 0.612 | -10.1% | 0.899 | yes | yes/yes | yes | same sign and significance, different size | unknown |
| T1.c3.N | Table 1, column (3), row N | 225 | 225 | 0.0% | 1.000 | — | — | — | reproduced exactly |  |
| S.conclusion ★ | Abstract and Conclusion | + | 0.575 | — | — | yes | yes/yes | — | same direction and significance |  |

## Robustness: reanalysis and extension

| Claim | Level | Result | Median ratio | Range of ratios |
|---|---|---|---:|---|
| T1.c2.x | reanalysis | holds in all 4 variants | 0.982 | 0.799 to 1.032 |
| S.conclusion | reanalysis | holds in all 4 variants | — | — |

Variants:

- T1.c2.x (reanalysis) HC1 robust standard errors: 0.575 — holds
- T1.c2.x (reanalysis) observations with residuals beyond 3 s.d. dropped: 0.520 — holds
- T1.c2.x (reanalysis) linear year trend added: 0.574 — holds
- T1.c2.x (reanalysis) years 2010 to 2019 only: 0.445 — holds
- S.conclusion (reanalysis) HC1 robust standard errors: 0.575 — holds
- S.conclusion (reanalysis) observations with residuals beyond 3 s.d. dropped: 0.520 — holds
- S.conclusion (reanalysis) linear year trend added: 0.574 — holds
- S.conclusion (reanalysis) years 2010 to 2019 only: 0.445 — holds

## What was not tested

- Every listed claim was tested.

## Replication package: searched and not searched

- Searched: the example folder
- Not searched: outside sources (the paper is fictitious)

## Reading this report

Status words: *reproduced exactly* (equal at the precision the paper reports), *reproduced within tolerance*, *same direction and significance* (for sentences), *same sign and significance, different size*, *same sign, different significance*, *opposite sign*, *not reproduced* (for counts, shares and statistics) and *not tested* (with the reason). A gap is a difference between two computations, with its most likely cause; it is not a judgment of the authors. Claims marked ★ are the paper's headline results.
