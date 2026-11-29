# Open Problems Lab (OPL)

The Open Problems Lab is a set of agents, commands, rules and tools for research on open problems in economic
theory and game theory: auctions, matching markets, fair division, equilibrium computation, social choice,
information design and contracts, learning in games, and neighbouring fields. It does not solve problems by
itself. It gives a researcher, or an outside agent, a team that works the way careful research works: find the
problem and what is known, check that nobody has done it, pin the exact statement, compute with certificates,
have the result re-checked separately, read the manuscript as a referee, audit every number, and package the
result for the researcher to deposit.

## Contents
- [The agents](#the-agents)
- [The commands](#the-commands)
- [The order of work](#the-order-of-work)
- [The rules](#the-rules)
- [The tools](#the-tools)
- [Settings](#settings)
- [For outside agents](#for-outside-agents)
- [A worked example](#a-worked-example)
- [What the lab does not do](#what-the-lab-does-not-do)

## The agents

**Field specialists** (area: Games, Agents & Strategic Behavior), alongside the existing game-theory and
mechanism-design specialists:

| agent | field |
|---|---|
| `auction-theory-specialist` | optimal and multi-item auctions, BIC versus DSIC, bundling, revenue bounds by duality |
| `matching-markets-specialist` | stable matching, random markets, counting, three-sided models |
| `fair-division-specialist` | EFX, EF1, maximin share, Nash welfare, goods and chores |
| `algorithmic-game-theory-specialist` | equilibrium computation, pivoting algorithms, approximate Nash, PPAD |
| `social-choice-specialist` | voting rules, axioms, tournaments, computational social choice |
| `information-design-contracts-specialist` | Bayesian persuasion, information design, contracts |
| `learning-in-games-specialist` | no-regret learning, convergence of dynamics, stochastic games |

**Research process** (area: Open Problems & Proof):

| agent | job |
|---|---|
| `open-problem-scout` | open problems from a field or a paper, with exact quotations, status, bounds, reach and a first milestone |
| `priority-sweep-specialist` | literature and priority sweeps; what was searched and what was not |
| `statement-keeper` | the exact statement; each source sentence next to the program clause that implements it |
| `exact-computation-specialist` | enumeration, SAT, SMT, exact LP and MILP; known records rediscovered first |
| `certificate-checker` | certificates and short verifiers; proof logs; controls and tamper tests |
| `independent-verifier` | a second verifier from the definition only, in its own folder |
| `proof-writer` | proofs step by step; independent second derivations |
| `referee-reader` | whole-manuscript readings that end in "ready to show to a human expert" or numbered corrections |
| `lean-formalization-specialist` | Lean 4 statements and proofs (optional toolchain) |
| `numbers-consistency-auditor` | every number from one file, described the way the program defined it; README outputs from real runs |
| `research-package-builder` | a deposit folder ready for the researcher to upload |
| `correspondence-drafter` | drafts to authors, addresses from public sources only; never sent |
| `open-problems-orchestrator` | the whole sequence, a timestamped log, evidence milestones, the gate |

## The commands

| command | what it does |
|---|---|
| `/open-problem` | the whole sequence below, with checkpoints |
| `/scout-problems` | candidate problems with quotations, frontier tables and sub-targets |
| `/priority-sweep` | a sweep with SEARCHED and NOT SEARCHED tables |
| `/pin-statement` | the exact statement, the source-to-clause table and the claims ledger |
| `/run-experiment` | computations on a pinned statement |
| `/certify-result` | certificates, verifier, controls, tamper tests |
| `/second-verifier` | a separately written verifier |
| `/referee-read` | a referee reading of a manuscript |
| `/formalize-lean` | Lean 4 formalization |
| `/numbers-audit` | numbers, their descriptions and fresh runs |
| `/package-result` | the deposit folder and its checks |
| `/draft-letter` | correspondence drafts |

## The order of work
1. **State of the art and priority first.** Read the sources at their latest versions; write the frontier: what
   is proved, by whom, when, how (by hand, by computer certificate, in Lean), and the smallest open case. Sweep
   for earlier and competing work before any mathematics.
2. **One or two sub-targets** that are open by the sweep, small enough for exact computation or a short
   argument, and valuable if done. State the first evidence milestone and what useful result remains if the main
   target fails.
3. **Pin the statement.** Quote the source; put each program clause next to the sentence it implements; add
   controls that separate the intended notion from its neighbours.
4. **Compute.** Brute force first, then the fast method, validated against brute force; rediscover the known
   records; then search the open sizes. Floating point proposes, exact arithmetic certifies.
5. **Certify and re-verify.** Certificates and short verifiers; a second verifier written separately.
6. **Prove and read.** Paper proofs; an independent second derivation; a referee reading of the whole manuscript.
7. **Audit and package.** Every number from the numbers file and described as the program defined it; the
   sweep repeated; the package built and checked. The researcher decides what is deposited, posted or sent.

## The rules
- `.claude/rules/claims-and-status.md`: the four questions for every result (does the statement match the
  intended problem; does the proof or certificate check; is it new; has it been independently reviewed), the
  fixed status words, the domain of every computational claim, evidence milestones instead of percentages, and
  never "new", only "not found in a bounded search (what was searched)".
- `.claude/rules/certificates.md`: exact arithmetic, certificates and verifiers, controls in both directions,
  tamper tests, validation against brute force, known records first.
- `.claude/rules/public-texts.md`: status tables, "What is not established", the AI-use statement from the local
  settings, privacy, licences, `pdflatex --disable-installer`, drafts only, the person's yes before anything
  leaves the machine.

## The tools
All standard library; solvers and pdflatex are optional.

| tool | use |
|---|---|
| `tools/sweep.py` | `python tools/sweep.py <arXiv id> --phrase "..." --out sweep.md`: the paper and its versions (arXiv), cited-by lists (OpenAlex, Semantic Scholar), Crossref, GitHub code, issues and pull requests, and the proof repositories in the settings. A repository's full name is checked first (a renamed repository can answer searches with an empty list and success); an empty result counts only after a canary query has hit; refusals, throttling and missing tools are listed as NOT SEARCHED with the reason. No personal data is sent and no contact address is given. |
| `tools/claims.py` | `check`, `report` and `lint` for a claims ledger (`claims.json`) |
| `tools/certify.py` | `rup <formula.cnf> <proof.drat>`: refutations checked by unit propagation; `lp <certificate.json>`: exact rational LP bounds; controls and tamper helpers |
| `tools/solvers.py` | optional back ends: python-sat (CaDiCaL, Glucose, Minisat, Lingeling), z3, scipy |
| `tools/package.py` | `build <result> <out>`: paper, source, verification bundle, README, licences, `.zenodo.json`, checklist; `scrub`, `fresh` and `numbers` on their own |
| `tools/research.py` | the `opl.*` operations of the studio protocol |

**Numbers and their descriptions.** Programs write `numbers.json`: for each number its value, its kind (min, max,
lower or upper bound, count, value), the set it is taken over, as the text must say it, and the rounding. The
paper writes `\opl{key}`. The check fails when a number is typed by hand into the text, when a sentence describes
a minimum over a different set than the program used (for example "on [0,1)" when the program minimised over
[0, 1/2]), when a bound is not called a bound, or when it is rounded in the wrong direction.

## Settings
The `research:` block of `studio-config.yaml` holds the shared settings: licences, the default list of public
proof repositories, the status words, privacy patterns and the wording check. Personal details (the author's name,
ORCID, the AI-use statement, extra repositories) go in `studio-config.local.yaml`, which git ignores; keys there
replace the shared ones, and `extra_<key>` lists are appended.

## For outside agents
The operations are part of the studio protocol and of the MCP connection: `opl.sweep`, `opl.claims.check`,
`opl.claims.report`, `opl.lint`, `opl.certify.rup`, `opl.certify.lp`, `opl.numbers`, `opl.package.build`,
`opl.package.scrub`, `opl.package.fresh`, `opl.solvers` and `opl.gate`. Finding codes 801 to 811 explain what went
wrong. `opl.gate` answers whether a person has said yes to an item (code 811 if not); `opl.approve`, which records
that yes, is refused to agents (code 104) and runs only from a person's command line.

## A worked example
`opl/examples/toy-stable-matchings/` recomputes known values (the maximum number of stable matchings for sizes 1
to 3, and an instance of size 4 with 10 stable matchings) with two separately written programs, and builds a
complete package from them:

    python tools/package.py build opl/examples/toy-stable-matchings <output folder>

## What the lab does not do
- It does not decide that a result is new; it reports what was searched and what was not.
- It does not upload, post, push, release or send anything; the person does, after recording their yes.
- It cannot prove that a second verifier did not read the first: it separates them by folder and asks the
  second to state what it read.
- It does not install Lean or proof checkers such as drat-trim; when a toolchain is absent the agents say so.
