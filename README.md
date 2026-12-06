![Economic Modeling Studio: build, estimate, validate and evolve economic models from modular components](docs/images/header.png)

# Economic Modeling Studio

**Version 4.1.1**

A studio for building, estimating, validating and using economic models. **157 specialist agents** and **118 skills** (workflow commands such as `/build-dsge` or `/validate-model`) cover specification, building, estimation and independent validation for semi-structural projection and DSGE, input-output and CGE, trade and climate-economy models, deep learning, reinforcement learning, neural-network solvers, LLM-based tools, agent-based and game-theoretic models, and other econometric models, as well as the replication of published papers and research on open problems in economic theory and game theory. The studio also lets you work with every model as a **lego set**: a core model with plug-and-play components that can be added, swapped or removed, with explicit interfaces and the impact of every change checked first. It also **translates model code** between the languages and software economists use (Stata, R, Python, MATLAB, Dynare, EViews, SAS, GAMS, NetLogo, Vensim, Fortran, COBOL and more, 67 in all, including the new matrix language Cozy), and tests the translation against the original's outputs. It works with any coding agent that reads `AGENTS.md`: Claude Code, Codex, Cursor, Grok Build, Gemini CLI and others.

> The repository contains the studio (agents, commands, rules, templates and guardrails), not a library of finished models. Models are built in your own copy.

**From version 3.0 the studio and its agents can be used by outside agents as well as by people.** An outside agent can be any AI agent or system of agents, built on any model or framework and run by you or by others. It can use the studio's tools, run its skills, and call on its 157 specialist agents, taking on a specialist's instructions for a task:
- **Agents use their own language.** Agents do not need the prose and reports people read. They talk to the studio in short JSON messages, with numbered findings and ready-made fixes. One call teaches an agent the whole language, and any message can be turned back into plain language for a person.
- **Any MCP client, and hundreds of MCP servers.** People keep using the studio as before. They can also connect it, once, to any tool that speaks the Model Context Protocol (Claude Code, Cursor, VS Code with Copilot, Gemini CLI, Codex and others), so that agents in that tool can use it. A gateway connects one agent to hundreds of MCP servers at once.
- **Hundreds of agents in parallel.** Agents work on the same model at the same time in a shared workspace, and no agent's change is ever lost or silently overwritten. One command runs a swarm of 100 agents calibrating an economy.
- **Recursive self-improvement modeling (RSIM).** Agents improve models by themselves, round after round, each round starting from the best model so far. Agents propose changes, every proposal is scored in parallel, and a change is kept only if it also holds up on hidden cases the agents never see.
- **Agent Economy Lab (AEL).** A capability, not a fixed model, for building economies of agents: you choose the entities and the scale, and people or agents can replace, add or change any rule over time. For example, an economy of 10,000 households and 1,000 firms.
- **Open Problems Lab (OPL).** Agents for research on open problems in economic theory and game theory, such as auctions, matching markets, fair division, equilibrium computation, social choice, information design and learning in games. Field specialists work with agents that find problems, search the literature and public proof repositories for earlier work, pin the exact statement, run exact computations, check certificates with a second, separately written verifier, read manuscripts as a referee, audit every number and build a package ready to deposit. A result is never called new, only "not found in a bounded search", with what was searched and what was not, and nothing is posted or sent without a person's yes. See [docs/open-problems-lab.md](docs/open-problems-lab.md).
- **Paper Replication Lab (PRL).** Give the studio a paper or a working paper and find out to what extent its results hold and by how much. Agents list every claim with the value as printed, look for the authors' code and data, rerun the code in a clean environment, rewrite the analysis from the text alone, rebuild missing data from public sources, and vary reasonable choices (samples, estimators, controls, standard errors, newer data) with the variants fixed in advance. A separate agent then compares every attempt with the paper: reproduced exactly or within tolerance, same conclusion with a different size, a change in significance or sign, with the relative difference, the ratio of effects, the confidence and prediction intervals, "holds in k of n variants", and the most likely cause of every gap. See [docs/paper-replication-lab.md](docs/paper-replication-lab.md).

**From version 4 the studio can work with several AI models at once, each in the role you give it, in one session.** You decide which model does what. For example, Claude Fable 5.2 as supervisor, OpenAI's GPT-6.2 Astra as referee, and Google's Gemini 4 Neon, Claude Opus 5.5 and Qwen 4 as three workers:
- **Any model, any role.** Each model comes from its own company: OpenAI, Anthropic, Google, DeepSeek, Mistral, xAI, Qwen and others, through a model provider like OpenRouter, the API keys you provide, or a local model on your computer. The roles are supervisor, idea partner, referee and worker, and several models can share a role.
- **Together or in turn.** A panel gives the same task to all of them at once and puts the answers side by side with each verdict; a chain passes the work from one to the next, each reading what the others wrote. Disagreements are shown, and a majority is not taken as proof.
- **New models without waiting for the studio.** Model names live in your own settings, so a model released next month can join the team the day it comes out.
- **People stay in charge.** At any moment a person can read a plain-language report of what the agents did. They can leave notes or constraints the agents must read, freeze parts of a model, pause the work or undo a change. The economist's sign-off is never given by an agent.

See [For AI agents](#for-ai-agents) and [docs/agents.md](docs/agents.md).

## Contents
- [How it works](#how-it-works) · [Setup](#setup) · [Quick start](#quick-start) · [Updating](#updating-to-a-new-version) · [Demo videos](#demo-videos) · [Typical uses](#typical-uses) · [Works with your coding agent](#works-with-your-coding-agent) · [Several AI models](#several-ai-models) · [What it covers](#what-it-covers)
- [The agents](#the-agents) · [The skills](#the-skills) ([commands](#commands), [workflows](#typical-workflows)) · [For AI agents](#for-ai-agents) · [Models as lego sets](#models-as-lego-sets) · [Quality controls](#quality-controls) · [Repository layout](#repository-layout)
- [Intended use: public data only](#intended-use-public-data-only) · [Limitations](#limitations) · [Customizing](#customizing) · [Version history](#version-history) · [Acknowledgements](#acknowledgements) · [Disclaimer](#disclaimer)

## How it works
1. **You state a question or a task.** For example: "what would a 10% tariff on imports from X do to the economy of country Y?", "build a small open-economy DSGE", "run this quarter's forecast round".
2. **A command runs the workflow.** Each command (for example `/build-cge`) names a primary agent and the specialists who join it. They work in parallel where possible.
3. **You stay in control.** Agents ask clarifying questions, present two to four options with trade-offs and a simple benchmark, draft section by section, and ask before writing files.
4. **Gates check the work.** Each stage has written exit criteria, and independent validation is separate from building.

**Agents and skills.** An agent is an expert; a skill is a job that experts are called in to do.
- **Agent:** a file in `.claude/agents/` that describes one specialist: what they know, the checks they always run and the mistakes they watch for. For example, `statistical-code-translation-specialist` knows that Stata's robust standard errors are HC1 while R's `vcovHC` defaults to HC3, so a translation must set the type explicitly. An agent does nothing until a skill calls it in.
- **Skill:** a file in `.claude/skills/` that describes a workflow you start with a slash command: the steps, where it stops for your approval, which agents do the work, what it produces and how it is judged.

For example, `/translate-code my-stata-project r` is a skill that translates a folder of Stata do-files into R. It hands each step to an agent:
1. `source-code-analyst` reads the do-files and writes down what each one computes: samples, missing-value rules, estimators and standard errors.
2. `code-translation-architect` drafts the plan, and the skill stops for your approval.
3. `statistical-code-translation-specialist` translates the do-files into R scripts, with every default that differs between Stata and R set explicitly.
4. `translation-equivalence-auditor` runs both versions and compares their coefficients, standard errors and tables, then gives the verdict.

An agent can serve many skills. The same `matlab-dynare-engineer`, for instance, is called in by `/build-dsge`, `/translate-model` and `/adopt`.

The lifecycle has six stages: **Concept, Design, Build, Estimate, Validate, and Release / Operate**. Small models move through it quickly with light checks. Large ones add architecture decisions, staged integration and periodic revalidation.

## Setup
- **A coding agent:** Claude Code, Codex, Cursor, Grok Build, Gemini CLI or another that reads `AGENTS.md`.
- **Git**, to clone the repository and enable the commit guard.
- **Python 3.9 or later.** The hooks and tools use only the standard library, so nothing needs installing. The Claude Code and Cursor hooks call `python`, so that command must be on your PATH; on macOS and Linux, where it is often only `python3`, add an alias or install `python-is-python3`.
- **Your modeling software, as needed:** Dynare (with MATLAB or Octave), Julia, Python, R, GAMS, GEMPACK (for GTAP), Stata or EViews. List the ones you use under `toolchains` in `studio-config.yaml`; `/setup-environment` can guide the setup.
- **Check the install** from the studio folder: `python tools/validate_studio.py` (integrity) and `python tools/test_studio.py` (hooks and consistency).

The hooks find the project root on their own, so the agent can start in any subfolder, and a missing hook script does nothing rather than blocking your session.

## Quick start
New here? Watch the [18-minute getting-started video](https://www.youtube.com/watch?v=GGUUbXAXKcg) first (see [Demo videos](#demo-videos)).

1. Get your own copy with git, then move into the new folder (the git commands below only work inside it):
   ```bash
   git clone https://github.com/tatashbar/Economic-Modeling-Studio.git
   cd Economic-Modeling-Studio
   ```
   If you downloaded the ZIP instead, `cd` into the unzipped folder and run `git init` there first, since the ZIP has no `.git` folder. A clone needs no `git init`.
2. Start your coding agent **in** the studio folder, so that it is the session's working folder:
   - The right folder directly contains `.claude`, `AGENTS.md` and `README.md`. If unzipping created a nested `Economic-Modeling-Studio-main` folder inside another one, use the inner one.
   - **Claude desktop app:** start a new session and choose this folder in the folder picker next to the message box. Attaching the folder to a message is not enough, because commands load only from the working folder, when the session starts.
   - **Terminal:** `cd` into the folder (or any subfolder) and start your agent there.
3. In the studio folder, run `git config core.hooksPath .githooks` once to enable the commit guard, which blocks commits of restricted data, raw data and secrets.
4. Type `/` and check that `start` appears in the list. If it does not, the session is in the wrong folder: go back to step 2. Then type `/start` (`$start` in Codex) and describe what you want to do, for example `/start build a simple small open economy model for Austria`. Alternatives: `/help` for what exists, `/project-stage-detect` to see where a project stands, `/adopt <path>` to bring in an existing model.
5. Follow the suggested next command. A typical first step is `/scope-question`, then `/select-model-class`.

## Updating to a new version
New versions add agents, commands, languages and fixes; the [version history](#version-history) says what changed. To see which version you have, look at `version:` near the top of `studio-config.yaml`.

**If you cloned the studio with git**, open a terminal in the studio folder and run:
```bash
git pull
```
Your own models, data and results stay where they are. If git says that a local change would be overwritten (usually because you edited one of the studio's own files), keep your change aside, update, and put it back:
```bash
git stash
git pull
git stash pop
```

**If you downloaded the ZIP**, download the new ZIP from the GitHub page (**Code**, then **Download ZIP**) and unzip it into a new folder. Then copy your own work from the old folder into the new one: your models in `models/`, your data in `data/`, your results in `forecasts/`, `validation/` and `production/`, your translations in `translations/` and replications in `replication/`, and your settings in `studio-config.local.yaml` if you created one. Run `git init` in the new folder, as in step 1 of the Quick start.

**After updating**, in either case:
1. Start a new session of your coding agent in the studio folder. Agents and commands are loaded when a session starts, so a session that was already open still uses the old ones.
2. Run `git config core.hooksPath .githooks` once more if the folder is new.
3. Check the update: `python tools/validate_studio.py` should end with `OK`, and the agent and skill counts it prints should match the top of this README.

## Demo videos

Four videos show the studio at work: [building a model step by step](#getting-started-from-solow-to-a-validated-rbc-model-18-minutes) from a simple core to an independently validated model, [an advanced HANK model](#advanced-a-one-asset-hank-model-65-minutes) designed, tested and compared with a benchmark, [auditing econometric models](#auditing-econometric-models-roast-my-model-95-minutes) until their claims match what the data support, and [a full unedited run](#full-run-in-real-time-a-draft-oil-shock-model-73-minutes) from a question to a reviewed model and report. The first three are narrated walkthroughs in the Claude Code terminal (CLI), and the fourth is a full run in the Claude desktop app. Each one is a real session in a fresh copy of the studio. Only the prompts were planned; everything the studio says and produces is shown as it happened. The walkthroughs are replayed from the session log and sped up. The studio works the same way with any coding agent that reads `AGENTS.md`.

### Getting started: from Solow to a validated RBC model (18 minutes)

[![Getting started: from Solow to a validated RBC model, 18 minutes](https://img.youtube.com/vi/GGUUbXAXKcg/maxresdefault.jpg)](https://www.youtube.com/watch?v=GGUUbXAXKcg)

[Watch on YouTube](https://www.youtube.com/watch?v=GGUUbXAXKcg)

One model grows from a first-year PhD exercise into an independently validated lego set, in one project.

- [0:00](https://www.youtube.com/watch?v=GGUUbXAXKcg&t=0s) **Setup and the Solow model.** Cloning, enabling the commit guard, starting the agent in the studio folder (including the Claude desktop app's folder picker), `/start`, then `/quick-model` for Solow: steady state, the golden-rule saving rate and a rise in saving from 20% to 30%, with tests and a saved run labelled exploratory.
- [4:57](https://www.youtube.com/watch?v=GGUUbXAXKcg&t=297s) **Ramsey–Cass–Koopmans.** CRRA preferences, the saddle path, a permanent 10% rise in TFP against a Solow benchmark, and the modified golden rule. The model is set up as a lego set of baseplate, bricks, studs and stubs.
- [8:41](https://www.youtube.com/watch?v=GGUUbXAXKcg&t=521s) **Plugging in bricks: a basic RBC model.** `/lego-add` attaches a fiscal brick and swaps in stochastic TFP, with the change-impact report shown before anything changes; the old brick goes to the parts bin. Impulse responses to TFP and spending shocks are checked against the nonlinear solution.
- [12:25](https://www.youtube.com/watch?v=GGUUbXAXKcg&t=745s) **Independent validation.** `/validate-model` hands the model to `model-validation-specialist` and `replication-auditor`, which run in parallel and return "pass with conditions" with real findings. The findings are fixed, the guard hook blocks an `rm -rf`, and a recheck against the commit records all three bricks as validated, with the economist's sign-off still pending.

### Advanced: a one-asset HANK model (6.5 minutes)

[![Advanced: building a one-asset HANK model, 6.5 minutes](https://img.youtube.com/vi/4vfKXtBsdbg/maxresdefault.jpg)](https://www.youtube.com/watch?v=4vfKXtBsdbg)

[Watch on YouTube](https://www.youtube.com/watch?v=4vfKXtBsdbg)

`/build-hank` proposes a design and a calibration with a source for each value, and stops for approval before building. The household block (endogenous grid method, Rouwenhorst income process) is tested against permanent-income and representative-agent limits, and the sequence-space Jacobians against finite differences. The video then compares monetary-shock responses in HANK and a RANK benchmark, decomposes them into direct and indirect effects (the direct effect is 91% of the impact response in RANK and about 1% in HANK), and reports the distribution of marginal propensities to consume. A target that could not be checked is reported as "not assessed". The model is not independently validated in the video.

### Auditing econometric models: `/roast-my-model` (9.5 minutes)

[![Auditing econometric models with /roast-my-model, 9.5 minutes](https://img.youtube.com/vi/4RWN5SFozvc/maxresdefault.jpg)](https://www.youtube.com/watch?v=4RWN5SFozvc)

[Watch on YouTube](https://www.youtube.com/watch?v=4RWN5SFozvc)

Two real sessions show the audit on two kinds of model. Every audit runs the same checks: a blind rebuild by another agent, a multiverse over specifications, size and power by simulation, critical values computed for the sample, and fingerprints of the data and code.

- [0:36](https://www.youtube.com/watch?v=4RWN5SFozvc&t=36s) **What every audit checks, for any model.**
- [1:21](https://www.youtube.com/watch?v=4RWN5SFozvc&t=81s) **An inherited ARDL consumption function.** [1:49](https://www.youtube.com/watch?v=4RWN5SFozvc&t=109s) `/roast-my-model` starts the ledger, fingerprints the data and has the model rebuilt blind. [2:17](https://www.youtube.com/watch?v=4RWN5SFozvc&t=137s) The bounds test with critical values simulated for the sample, the lag grid and the power of the test (16%). [3:05](https://www.youtube.com/watch?v=4RWN5SFozvc&t=185s) Fragile: whether there is a long-run relation depends on the trend. [4:11](https://www.youtube.com/watch?v=4RWN5SFozvc&t=251s) Rejected by rule, and [4:29](https://www.youtube.com/watch?v=4RWN5SFozvc&t=269s) the roast.
- [5:19](https://www.youtube.com/watch?v=4RWN5SFozvc&t=319s) **A cross-section: does attending class raise exam scores?** [5:46](https://www.youtube.com/watch?v=4RWN5SFozvc&t=346s) `/audit-econometrics` with the multiverse and calibration. [6:28](https://www.youtube.com/watch?v=4RWN5SFozvc&t=388s) The result depends on the specification. [6:56](https://www.youtube.com/watch?v=4RWN5SFozvc&t=416s) With prior ability left out, the test finds an effect that is not there in 30% of simulated samples. [7:56](https://www.youtube.com/watch?v=4RWN5SFozvc&t=476s) Rejected, and [8:12](https://www.youtube.com/watch?v=4RWN5SFozvc&t=492s) what the claim can honestly say.
- [8:37](https://www.youtube.com/watch?v=4RWN5SFozvc&t=517s) **What the commands add.**

### Full run in real time: a draft oil-shock model (73 minutes)

*A real test run in the Claude desktop app, recorded in one take with no sound or narration: about 73 minutes from opening the repository to a saved, independently reviewed draft model and results report.*

[![Demo video: building a draft oil-shock model for Norway, 73 minutes in real time](docs/images/demo-norway-oil.png)](https://youtu.be/gminFSzWHCo)

[Watch on YouTube](https://youtu.be/gminFSzWHCo). To read the on-screen text, set the YouTube quality to 720p or 1080p (the ⚙ settings icon, then Quality).

**The question:** what happens to Norway's budget, inflation and krone if oil prices fall 30%?

```
/start what happens to Norway's budget, inflation and krone if oil prices fall 30%? Build a small open economy model with an oil sector and a fiscal rule.
```

**What happens in the video.** The user answers the studio's questions, mostly by accepting its recommendations, and the studio:

1. **Scopes the question:** the scenarios, how the fiscal rule should react, and what is in and out of scope.
2. **Chooses the model class:** it compares four options and recommends a small semi-structural gap model in Python, with an accounting benchmark. It writes a decision record and a model brief.
3. **Adapts the lego set to Norway:** seven bricks, including new ones for the sovereign wealth fund and its spending rule, oil investment, and an oil-sensitive currency premium. A core variant reports mainland GDP.
4. **Writes the model specification:** 20 equations and the closure, for approval.
5. **Builds a data pipeline from public sources** (Statistics Norway, Norges Bank, the Ministry of Finance and Norges Bank Investment Management), with offline tests. Some Ministry of Finance figures could not be fetched, so the user chose to calibrate without them.
6. **Calibrates from published gap-model coefficients,** with weak and strong ranges. It then checks the model against the 2014–16 oil price fall. The check is not fitted, and the mismatches are reported, not hidden.
7. **Runs the scenarios** (a lasting and a temporary 30% fall) against the accounting benchmark.
8. **Sends the model to an independent validator** with no access to the build conversation. The validator proposes *pass with conditions*: one high-severity finding is still open, and no brick is marked validated until the user reviews it.
9. **Redraws the lego picture** with studs colored by what each brick is made of.
10. **Saves the run to `forecasts/`** with full provenance (data vintage, parameter hash, code state, software versions), and combines the results into one HTML report with charts.

The result is a **draft**: a working, documented starting point, not a finished or validated model. Taking it further means reviewing the validation findings, filling the missing data, and committing the code.

## Typical uses

| Task | Commands | What you get |
|---|---|---|
| Specify and build a new model | `/scope-question`, `/model-spec`, then the build command for the family (e.g. `/build-semi-structural`, `/build-cge`) | A specification with a simple benchmark, then code, tests (steady state, identities, impulse-response signs) and the manifest |
| Work from a research note, plan or objective | `/research-plan` with the note (any form), a short description and any data files | The note turned into modeling tasks with a proposed approach for each, the data mapped, the tasks run with the studio's skills, and a Word report and a PowerPoint presentation that answer each question with its charts and tables, with all outputs collected in one folder and a zip |
| Translate code to another language | `/translate-code` with a folder (a path or an upload) and the target, for example Stata to Python or Dynare to Julia | A plan for your approval, the translated code with a one-command run, a log of every construct that did not translate one-to-one, and an independent equivalence test against the original's outputs |
| Bring in an existing model | `/adopt`, `/lego-map` | An inventory, reverse-documented equations and parameters, baseline outputs captured before any change, and a proposed decomposition into components for your approval |
| Extend or modify a model | `/lego-add`, `/lego-swap`, `/lego-detach` | A change-impact report first (example below), then the change, with neighbouring components flagged for revalidation |
| Review structure | `/lego-show`, `/lego-check` | 3D HTML view, text or Mermaid diagram; wiring, closure and identity checks |
| Work on an open problem | `/open-problem`, or step by step `/scout-problems`, `/priority-sweep`, `/pin-statement`, `/run-experiment`, `/certify-result`, `/second-verifier`, `/referee-read`, `/numbers-audit`, `/package-result` | Candidates with exact quotations, sweeps listing what was searched and what was not, a pinned statement, computations with certificates checked by two separately written programs, a referee report, and a package ready for you to deposit |
| Replicate a paper or working paper | `/replicate-paper` with the PDF, or step by step `/replicate-paper`, `/extract-claims`, `/find-replication-package`, `/reproduce-results`, `/reimplement-paper`, `/reanalyze-robustness`, `/assess-replication`, `/replication-report` | Every claim with the value as printed, the authors' package rerun and the analysis rewritten from the text, robustness variants, and a report of how far the results hold and by how much, with the cause of every gap |
| Validate and release | `/validate-model`, `/gate-check`, `/model-release` | Independent validation with a rating, gate verdicts with evidence, release package |

**Example: working from a research note.** Put the note and any data files in the studio folder (non-public files in `data/raw/<project>/`, which stays outside git), then give the paths and what you want back:
```
/research-plan data/raw/my-project/note.docx data/raw/my-project/data.xlsx "answer the questions in the note, with charts by region"
```
Without a file, type the objective instead: `/research-plan "how would a 20% rise in food prices affect inflation in East African economies? use public data"`. Either way the studio ends with a Word report and a PowerPoint presentation, one section and slide per question with the answer, charts and tables, and collects them with the code and every run's outputs in one folder and a zip (`<project>-all-results`).

**Example: translating code.** Point the studio at a folder, or upload one, and name the target:
```
/translate-code data/raw/old-model python
```
The source is never changed. The studio inventories it (languages, call graph, data in and out, risky constructs), proposes a plan, translates file by file with specialist agents, runs both codes and compares their outputs cell by cell (`python tools/translate.py compare`). Supported languages and the pitfalls of each pair are listed in the [code translation guide](docs/code-translation.md).

**Example: change-impact report.** Attaching a fiscal block with a debt-feedback rule to a small open-economy gap model (output of `python tools/lego.py attach`, before approval):

```
PLAN: attach fiscal-debt-rule
New joints:
  + core-gap-open --gdp_growth--> fiscal-debt-rule
  + core-gap-open --inflation_cpi--> fiscal-debt-rule
  + core-gap-open --output_gap--> fiscal-debt-rule
  + fiscal-debt-rule --fiscal_impulse--> core-gap-open
  + monetary-taylor --policy_rate--> fiscal-debt-rule
Stubs retired (these inputs become endogenous):
  + core-gap-open.fiscal_impulse  (was: zero fiscal impulse)
Stubs activated (these inputs become exogenous):
  ! fiscal-debt-rule.carbon_revenue  -> zero carbon revenue
  ! fiscal-debt-rule.resource_revenue  -> zero resource revenue
Neighbouring bricks to re-validate (marked stale if they were validated): core-gap-open, monetary-taylor

(dry run: nothing written. Re-run with --apply to make the change.)
```

**Scope of the structural checks.** The manifest checks verify consistency: units, timing, missing or duplicate providers, closures, identities and frequency bridges. Whether a component is economically sound remains a matter for calibration, estimation and independent validation, and the studio keeps those steps separate from building.

## Works with your coding agent

The studio is not tied to one assistant. Instructions, commands and rules are plain Markdown kept in one place, and each tool gets them in the form it reads natively.

| Tool | Project instructions | Workflow commands | Rules | Guardrails |
|---|---|---|---|---|
| Claude Code | `CLAUDE.md` (imports `AGENTS.md`) | `.claude/skills/`, invoked as `/start` etc.; specialists run as subagents | `.claude/rules/` | hooks in `.claude/settings.json`; git guard |
| Codex | `AGENTS.md` | `.agents/skills/`, invoked as `$start` etc. | rules table in `AGENTS.md` | git guard |
| Cursor | `AGENTS.md` | `.agents/skills/` (also reads `.claude/skills/`), invoked as `/start` etc. | `.cursor/rules/*.mdc` | hooks in `.cursor/hooks.json`; git guard |
| Grok Build | `AGENTS.md` | `.grok/skills/`, invoked as `/start` etc. | rules table in `AGENTS.md` | git guard |
| Gemini CLI / Antigravity | `GEMINI.md` (imports `AGENTS.md`) | `.agents/skills/` | rules table in `AGENTS.md` | git guard |
| Other agents (GitHub Copilot, Windsurf, Aider, ...) | `AGENTS.md` | `.agents/skills/` where Agent Skills are supported; otherwise the agent reads `.claude/skills/<name>/SKILL.md` | rules table in `AGENTS.md` | git guard |

- **One source.** Commands and rules are edited in `.claude/`. `python tools/sync_agents.py` writes the copies in `.agents/`, `.grok/` and `.cursor/rules/` and the rules table in `AGENTS.md`, removing the Claude-only placeholders. The integrity check fails if a copy is out of date.
- **Specialists everywhere.** Each command names the specialist agents it needs, and each specialist is a file in `.claude/agents/`. Tools with subagents run them as subagents; others read the file and apply it.
- **Guardrails everywhere.** The guard scripts (destructive commands, restricted data, secrets, immutable raw data) run as hooks in Claude Code and Cursor. For every tool, the git pre-commit guard stops restricted data, raw data and secrets from being committed: enable it with `git config core.hooksPath .githooks`.

Tool conventions change quickly. If a tool moves its folders, update `tools/sync_agents.py` and regenerate.

### Several AI models

By default every agent runs on the session's model. The studio can instead give each kind of work its own model and effort, and bring in a second model to check the first:

- **Groups.** Agents are grouped as hard (proofs, solving and validating models), standard (most work) and light (literature and priority searches). A profile gives each group a model and effort: `mixed` uses Fable at high effort for hard work, Fable at medium for most work and Opus for searching; `economy` uses Opus, Sonnet and Haiku. `python tools/models.py use mixed` applies it; `use single` goes back to one model.
- **Worker and supervisor.** A partner model from another provider (an OpenAI model, another Claude model, Gemini or a local model) proposes ideas before the work and reviews it after, while the session's model develops and drafts. It runs in the same session (`python tools/models.py ask`) or in a second coding agent opened on the same folder, for example Codex next to Claude Code.
- **Several models together.** Any number of partners, each from its own provider (OpenAI, Anthropic, OpenRouter, Gemini, DeepSeek, Mistral, xAI, Groq, Together, or a model on your own computer) and with its own key, each in the role you give it: supervisor, idea partner, referee or worker. A panel sends the same request to all of them at once and puts the replies side by side; a chain passes the work from one to the next, for example a cheap model drafts, a strong one reviews and a third company's model referees both.
- **Safeguards.** Nothing goes to a partner's provider until you allow it in your local settings; restricted, internal and raw data and secret files are never sent; API keys stay in environment variables.

Run `/model-team` to set it up. Details: [several AI models](docs/model-routing.md).

## What it covers

| Model family | Methods and models |
|---|---|
| **Macro projection and policy models** | Semi-structural gap models, FPAS, financial programming, revised minimum standard / three-gap models, stock-flow consistent models, large macroeconometric models |
| **Structural macro** | Small open-economy, multi-country, financial-friction, HANK and EMDE/LIC DSGE models; ZLB and occasionally binding constraints; perturbation, global and neural solution methods; Bayesian and simulation-based estimation; optimal policy and robust control |
| **Econometrics and time series** | VAR/SVAR/VECM, Bayesian VAR, local projections, dynamic factor models and nowcasting, state-space and unobserved-components models, time-varying parameters and regime switching, panel and causal inference, shock identification |
| **Input-output, SAM and CGE** | Input-output and supply-use tables, SAMs, multipliers and linkages, multi-regional and environmentally extended IO, static and recursive-dynamic CGE (single- and multi-region), regional and spatial models, production networks and supply-chain shocks |
| **Trade** | Gravity and structural gravity, quantitative trade general equilibrium, global value chains, tariff and non-tariff-measure counterfactuals, trade agreements, border adjustments |
| **Climate, energy and resources** | Climate-macro and integrated-assessment-style models, carbon pricing and border adjustment, transition and physical risk, energy systems, commodity markets, resource-rich economies, agriculture and food security |
| **Fiscal and public finance** | Debt sustainability, fiscal multipliers, tax-benefit microsimulation, revenue forecasting, public investment, fiscal risks |
| **Monetary and financial** | Policy rules, unconventional policy, inflation and expectations, yield curves, banks and credit, macroprudential policy, stress testing, capital flows, digital money |
| **External sector** | Balance of payments and international investment position, external assessments, global spillovers |
| **Open-economy policy mix** | Joint use of monetary policy, FX intervention, capital flow measures, macroprudential and fiscal policy by shock and friction; microfounded models with occasionally binding external constraints; application to low-income countries |
| **Growth, labor, distribution, development** | Growth and productivity, labor and demography, inequality and incidence, fragility and disasters, AI and the digital economy |
| **AI and machine learning** | Deep-learning and foundation-model forecasters, deep reinforcement learning for policy, neural solvers, simulation-based inference, causal ML, graph methods, generative scenarios, interpretability; LLM tools (extraction, retrieval, agents, modeling copilot) |
| **Games, agents, strategy** | Game theory, mechanism design, auction theory, matching markets, fair division, algorithmic game theory, social choice, information design and contracts, learning in games, policy-interaction and sovereign-crisis games, agent-based models, wargames |
| **Open problems** | Finding open problems, literature and priority sweeps, exact statements, exhaustive search, SAT, SMT and exact LP computations with certificates, independent verifiers, referee readings, Lean 4 formalization, number audits, deposit packages |
| **Paper replication** | Claims extraction from PDFs, replication-package search, clean-environment reproduction, independent reimplementation, data reconstruction, robustness reanalysis and specification curves, extensions to new data, assessment of how far and by how much results hold |
| **Code translation** | 67 languages and tools: Stata, R, Python, SAS, SPSS, EViews, RATS, gretl, Minitab, JMP, Statistica, MATLAB, Octave, Julia, Cozy, Dynare, IRIS, RISE, gEcon, Dolo, TROLL, GAMS, MPSGE, GEMPACK, AMPL, Pyomo, JuMP, MiniZinc, X-13ARIMA-SEATS, JDemetra+, Stan/JAGS, PyMC, NetLogo, Mesa, Vensim, Stella, Modelica, Fortran, C/C++, COBOL, GAUSS, Excel/VBA, FAME/AREMOS, SQL and others, with equivalence tests against the original |
| **Cross-cutting support** | Data and statistics (national accounts, surveys, high-frequency data, quality), computation (Dynare/MATLAB, Python, Julia, GAMS, HPC/GPU, MLOps, symbolic derivation), validation, risk and ethics, and communication |

Models are classed **small, medium or large**, and effort scales with class (see [model classes](.claude/docs/model-classes.md)). A decision table there maps common questions to the right model family.

## The agents
157 agents, grouped by area of expertise. They are peers: none manages another. Each lists the specialists it works most closely with, and five cross-cutting functions (economic reasoning, methodology, model-risk governance, policy relevance, project planning) are available for consultation by all. See [coordination rules](.claude/docs/coordination-rules.md) and the full [roster](docs/agent-roster.md).

| Area of expertise | Agents | Examples |
|---|---|---|
| Framing, methods and governance | 6 | economic reasoning, modeling methodology, model-risk governance, research notes and plans |
| Macro models: small, medium, traditional | 6 | semi-structural gap, FPAS, financial programming, three-gap, SFC, macroeconometric |
| Structural macro | 10 | open-economy DSGE, multi-country, financial frictions, HANK, perturbation and global solution, Bayesian estimation, ZLB, optimal policy |
| Econometrics and time series | 8 | VAR/VECM, BVAR, DFM nowcasting, local projections, state space, panel and causal inference |
| Forecasting and scenarios | 3 | forecast evaluation, forecast combination, scenario and risk analysis |
| Input-output, CGE, trade and sectoral | 7 | input-output and SAM, CGE, trade policy simulation, trade and GVC, production networks, regional and spatial, agriculture and food |
| Climate, energy and natural resources | 6 | climate-macro, carbon pricing, physical climate risk, energy transition, commodities, resource-rich economies |
| Fiscal and public finance | 6 | debt sustainability, multipliers, tax-benefit microsimulation, revenue and tax policy, public investment, fiscal risk |
| Monetary and financial | 9 | policy rules, unconventional policy, inflation, expectations, yield curve, banks and credit, macroprudential, stress testing, digital money |
| External sector and global linkages | 4 | balance of payments, external assessment, capital flows, spillovers |
| Open-economy policy mix | 4 | policy mix by shock and friction, external frictions and FX intervention, microfounded policy-mix model, low-income countries |
| Growth, labor, distribution, development | 5 | growth and productivity, labor and demography, inequality, fragility and disasters, AI and the digital economy |
| AI and machine learning | 16 | deep learning, time-series deep learning, deep RL, neural solvers, simulation-based inference, LLM analysis and agents, RAG, causal ML, graph ML, interpretability |
| Games, agents and strategic behavior | 13 | game theory, mechanism design, auctions, matching markets, fair division, algorithmic game theory, social choice, information design and contracts, learning in games, agent-based models, policy-interaction and sovereign-crisis games, wargames |
| Open problems and proof | 13 | problem scouting, priority sweeps, statements, exact computation, certificates, independent verification, proofs, referee reading, Lean, number audits, packages, correspondence, orchestration |
| Data and statistics | 7 | data pipelines, national accounts, cross-country indicators, survey microdata, high-frequency data, data quality, governance |
| Computation and engineering | 7 | Dynare/MATLAB, Python/Julia, HPC/GPU, MLOps, numerical methods, reproducibility, symbolic derivation |
| Code translation | 6 | translation planning, source-code analysis, statistical, model and legacy code translation, equivalence audit |
| Paper replication and robustness | 10 | claims extraction, package search, data reconstruction, reproduction, reimplementation, robustness reanalysis, theory and model results, assessment, reports, orchestration |
| Validation, risk and ethics | 6 | model validation, backtesting, sensitivity, replication audit, AI ethics, LLM red-teaming |
| Communication and capacity building | 5 | policy briefs, technical documentation, visualization, stakeholder liaison, training design |

## The skills
118 skills, each a packaged workflow that you run as a slash command (`$name` in Codex). They are listed by stage below; the [skill catalog](docs/skill-catalog.md) gives each one's primary agent and purpose.

Skills follow a common template, so each command behaves predictably:
- **Purpose and prerequisites:** what the skill produces and what must exist first, such as a scope note, a model spec or data.
- **Agents:** a primary agent that owns the work and the specialists it brings in.
- **Design decisions:** where a skill involves modeling choices, the ones that matter, presented as two to four options with trade-offs for you to choose from.
- **Workflow and checkpoints:** the steps, with stops for your approval before files are written.
- **Common pitfalls:** the modeling mistakes the skill checks for.
- **Output and gate:** the files it writes, where they go, and the verdict that decides whether the work can move to the next stage.
- **Next steps:** the commands that usually follow.

### Commands

| Stage | Commands |
|---|---|
| Onboarding | `/start` `/help` `/project-stage-detect` `/setup-environment` `/adopt` `/settings` `/model-team` |
| Scoping and design | `/research-plan` `/scope-question` `/select-model-class` `/model-brief` `/literature-review` `/model-spec` `/calibration-plan` `/data-requirements` `/quick-model` |
| Build: macro and structural | `/build-semi-structural` `/build-fpas` `/build-financial-programming` `/build-dsge` `/build-hank` `/build-multicountry` `/build-sfc` |
| Build: sectoral, trade, climate | `/build-io-sam` `/build-cge` `/build-trade-model` `/build-climate-macro` |
| Build: strategic and agent-based | `/build-game-model` `/build-abm` |
| Build: AI | `/build-deep-forecaster` `/build-drl-policy` `/build-neural-solver` `/build-llm-pipeline` `/build-llm-agents` `/build-rag-kb` `/build-causal-ml` |
| Estimation | `/estimate-var` `/estimate-bvar` `/estimate-dsge` `/calibrate-model` `/nowcast` `/local-projections` `/identify-shocks` |
| Analysis | `/forecast-round` `/scenario-analysis` `/policy-simulation` `/fan-chart` `/debt-sustainability` `/stress-test` `/spillover-analysis` `/external-assessment` `/distributional-analysis` |
| Analysis: cross-country | `/debt-decomposition` `/vulnerability-dashboard` `/country-typology` |
| Analysis: sectoral, trade, climate | `/trade-policy-analysis` `/supply-chain-shock` `/carbon-pricing-analysis` `/climate-scenario` |
| Paper replication | `/replicate-paper` `/extract-claims` `/find-replication-package` `/reproduce-results` `/reimplement-paper` `/reanalyze-robustness` `/assess-replication` `/replication-report` |
| Validation and QA | `/validate-model` `/backtest` `/sensitivity-analysis` `/robustness-check` `/audit-econometrics` `/roast-my-model` `/explain-results` `/replicate` `/code-review` `/ai-audit` `/model-risk-review` |
| Documentation | `/model-card` `/technical-note` `/policy-brief` `/chart-pack` |
| Governance | `/gate-check` `/milestone-review` `/retrospective` `/model-release` |
| Open problems | `/open-problem` `/scout-problems` `/priority-sweep` `/pin-statement` `/run-experiment` `/certify-result` `/second-verifier` `/referee-read` `/formalize-lean` `/numbers-audit` `/package-result` `/draft-letter` |
| Multi-agent teams | `/team-dsge` `/team-forecast` `/team-stress-test` `/team-ai-model` `/team-fiscal` `/team-country-analysis` |
| Code translation | `/code-inventory` `/translation-plan` `/translate-code` `/translate-model` `/equivalence-test` |
| Modular (lego) models | `/lego-map` `/lego-show` `/lego-add` `/lego-detach` `/lego-swap` `/lego-check` `/lego-brick` |
| Capacity building | `/design-training` `/create-exercise` |

### Typical workflows
Commands are listed in the order they are run.

- **From a research note, plan or objective:** `/research-plan` (reads the note and any data, proposes tasks and approaches), then the skills it routes to, for example `/select-model-class`, `/scenario-analysis`, `/debt-decomposition`, `/vulnerability-dashboard`, `/policy-brief`
- **Quick, small model:** `/scope-question`, `/quick-model`, `/validate-model`, `/model-card`
- **Structural model:** `/select-model-class`, `/model-brief`, `/model-spec`, `/data-requirements`, `/calibration-plan`, `/team-dsge`, `/estimate-dsge`, `/validate-model`, `/model-release`
- **Sectoral or trade analysis:** `/build-io-sam`, `/build-cge` (or `/build-trade-model`), `/trade-policy-analysis` or `/carbon-pricing-analysis`, `/robustness-check`, `/policy-brief`
- **Forecast round:** `/nowcast`, `/team-forecast`, `/fan-chart`, `/policy-brief`, `/retrospective`
- **Climate-economy analysis:** `/build-climate-macro`, `/climate-scenario`, `/carbon-pricing-analysis`, `/distributional-analysis`
- **AI model:** `/select-model-class`, `/team-ai-model` (benchmark first), `/ai-audit`, `/model-risk-review`, `/model-release`
- **Translate code:** `/code-inventory`, `/translation-plan`, `/translate-code` (or `/translate-model` for a model definition), `/equivalence-test`, `/validate-model`
- **Existing model:** `/adopt <path>`, `/lego-map`, `/validate-model`, `/model-card`
- **Check an estimated econometric model:** `/audit-econometrics` (or `/roast-my-model` for the same verdict with humor), `/explain-results`, `/robustness-check` ([demo video](#auditing-econometric-models-roast-my-model-95-minutes))
- **Replicate a paper:** `/extract-claims`, `/find-replication-package`, `/reproduce-results` or `/reimplement-paper`, `/reanalyze-robustness`, `/assess-replication`, `/replication-report` (or `/replicate-paper` for all of it)
- **Open problem:** `/scout-problems`, `/priority-sweep`, `/pin-statement`, `/run-experiment`, `/certify-result`, `/second-verifier`, `/referee-read`, `/numbers-audit`, `/priority-sweep` again, `/package-result` (or `/open-problem` for all of it)
- **Modular model:** `/lego-map`, `/lego-show`, `/lego-add` (for example the missing trade sector), neutral-attachment test, `/lego-check`, `/validate-model`

## For AI agents
Everything above is built for people: commands, plans in prose and readable reports. The studio also has a machine side, for AI agents that use it directly to build, check and improve models. These can be outside agents: any AI agent or system of agents, built on any model or framework. They use the studio and its agents: the tools, the skills, and the 157 specialists, whose instructions an outside agent can take on for a task (`agents.list`, `agents.get`, `agents.brief`). Many agents can do so at once, with people looking in and steering whenever they want. The full guide is [docs/agents.md](docs/agents.md).

**A language of their own.** `tools/studio_api.py` speaks a compact protocol: JSON messages, single or in batches; findings as stable numbered codes (`[211, "fiscal-debt-rule", "output_gap", "Q", "A"]`: a variable crosses from quarterly to annual without a conversion method); and ready-made fixes the agent sends back unchanged. Changes are planned in memory before anything is written, and writes are refused if the model changed since the agent read it. The first call, `hello`, teaches an agent the whole language. `say` turns any message back into plain language for a person.

```
python tools/studio_api.py hello
python tools/studio_api.py call '{"op":"lego.check","a":{"m":"lego/examples/small-open-economy.lego.json"}}'
python tools/studio_api.py serve        # JSON lines on standard input and output, for programs
```

**MCP, for any client.** The studio can also be connected to any MCP client, so that agents in that client can use it. `tools/mcp_server.py` is the connection, set up once in the client: every operation becomes a tool, the 118 skills are prompts, and the protocol, registries and guides are resources. Setup files are included for Claude Code (`.mcp.json`), Cursor (`.cursor/mcp.json`), VS Code (`.vscode/mcp.json`) and Gemini CLI (`.gemini/settings.json`); Codex, Claude Desktop, Windsurf and other clients take the same command (see [docs/agents.md](docs/agents.md#connecting-mcp-clients)). **Hundreds of MCP servers:** `tools/mcp_gateway.py` puts many MCP servers (the studio, data sources, other tools) behind one. It starts them in parallel and lets the agent search all their tools by keyword. It also runs many calls in parallel in one request and keeps working when a server fails. In a test, it connected one agent to 100 servers at once.

**Many agents, one model.** `tools/workspace.py` is a shared workspace where agents work on tracks of a model. Each track is a line of work that can be forked and merged. Every write is checked against the version the agent read, so with 100 agents writing at once no write is lost. Agents divide work with leases, leave each other notes and ask people questions. Everything is logged.

**People in charge.** At any moment a person can read what happened in plain language, and steer:

```
python tools/workspace.py report main                             # where the work stands and who did what
python tools/workspace.py constraint "keep the debt rule annual" --to track:main
python tools/workspace.py freeze main monetary-taylor             # no agent may change it
python tools/workspace.py pause main                              # stop all writes; resume main to go on
python tools/workspace.py veto main 42                            # undo event 42
```

Agents must read a person's messages before they can write again. They cannot pause, freeze or veto, and the economist's sign-off is refused to them.

**Agents that improve models: recursive self-improvement modeling (RSIM).** `tools/evolve.py` runs an improvement loop in which each round builds on the best model of the last. A study sets targets for a model's results, what may change and a budget. Agents propose changes with a reason, the loop adds its own variations, and all candidates are scored in parallel. A better candidate becomes the champion only if it also holds up on hidden cases the agents never see.

**Agent Economy Lab (AEL).** `tools/economy.py` is a capability, not a fixed model: it builds and runs economies of agents with the entities and at the scale you set. Every economy has households (each with its own productivity, job, income and savings), firms (which plan, hire, set prices and wages, and can default), a bank, a government and a monetary authority. **Other entities** can be added to any economy: built-in kinds such as a foreign sector, pension funds and a charity, or new kinds defined in the configuration by their parameters and three formulas (what they collect from households, what they pay them and what they buy from firms), with no code. Extensions can add kinds in code. **Every behaviour is a rule**, a formula that people or agents can replace: how households spend, how firms plan output, form expectations, set prices and wages, pay dividends and default, how the government buys, taxes and pays benefits, how reservation wages fall and how the policy rate responds. **New rules can be added:** parameter rules set any parameter, or define a new quantity, from the state of the economy each period (for example, a tax surcharge while debt is above a threshold), and checks state conditions that should hold every period. **Changes over time:** from any period, new rules, parameters and parameter rules take over, and entities join or leave. A period is a quarter, a month or a year. For example, you choose how many households, firms and other entities, and all of the above. Known-answer tests check the engine, and each run reports a bookkeeping check: money that appears or vanishes without a recorded flow points to a mistake in a rule or in the engine. It is a check, not a limit on what a model can do: an entity can create or destroy money on purpose, and the check can be turned off. For example, 1,000 households and 50 firms, or 10,000 households and 1,000 firms. Many runs go in parallel.

**Paper Replication Lab (PRL).** `tools/replication.py` gives outside agents `prl.scan` (draft claims from a paper), `prl.check`, `prl.assess` (how far and by how much the results hold) and `prl.lint`. See [docs/paper-replication-lab.md](docs/paper-replication-lab.md).

**Open Problems Lab (OPL).** `tools/research.py` gives outside agents the lab's operations: `opl.sweep` (a literature and priority sweep that lists what was searched and what was not), `opl.claims.check`, `opl.certify.rup` and `opl.certify.lp` (certificate checks), `opl.numbers`, `opl.package.build` and `opl.gate`. Recording a person's yes for an upload, a post or a message (`opl.approve`) is refused to agents. See [docs/open-problems-lab.md](docs/open-problems-lab.md).

**A swarm in one command.** `tools/swarm.py` runs 100 built-in agents (explorers, critics, validators and a runner) that calibrate the economy together through the protocol and the workspace. Language-model agents join the same tracks over MCP. With `--person-at`, a person steps in partway through: they read the report, leave a constraint and freeze a parameter. In a test, 100 agents exchanged about 28,000 messages, and the loop roughly halved the distance to the targets in four rounds.

```
python tools/swarm.py --agents 100 --households 1000 --rounds 6 --person-at 3 "keep the tax rate as it is"
```

New operations, finding codes and places a model can live are added as extensions in `extensions/`, and every part above picks them up.

## Models as lego sets
Any model can be represented as a set of bricks, so you can see what it is made of and change it without rebuilding it.

- The **baseplate** is the core model (for example a gap model or a DSGE).
- A **brick** is a component: a trade sector, a fiscal block, a financial accelerator, a carbon-pricing block, a CGE, a household microsimulation, a fan-chart tool.
- **Studs** are the variables a brick provides and needs, each with a unit and a timing (same period or lagged).
- **Inside each brick** are its elements: variables, equations, parameters, shocks, data series and constraints. They color the brick's studs, so the brick color tells you *which part of the economy* it is and the stud colors tell you *what it is made of*.
- A needed variable that nothing provides is an **open stud**. The model keeps running on a documented **stub** (for example "exports follow an exogenous baseline path"), so a model without a trade sector still works.

| You want to | Command |
|---|---|
| Turn a new or existing model into a lego set | `/lego-map` |
| See the set (3D picture, text or diagram), its open studs and suggested bricks | `/lego-show` |
| Add a brick that is missing, for example trade | `/lego-add` |
| Take a brick off (it goes to a parts bin, and its stub takes over) | `/lego-detach` |
| Swap a brick for an alternative, for example one monetary rule for another | `/lego-swap` |
| Check that everything fits | `/lego-check` |
| Build the picture as a stepped pyramid (positions only, never wiring) | `python tools/lego.py arrange` |
| Test the bridges of bricks on another frequency (sum, average, last, split, ...) on known answers | `python tools/lego.py bridge-test` |
| Record a brick's validation result (with the report as evidence) | `python tools/lego.py validate` |
| Record the economist's sign-off, separately from wiring and numbers | `python tools/lego.py approve` |
| Declare what a brick is made of (counted from a Dynare `.mod` file, or set by hand) | `python tools/lego.py elements` |
| Create a brick that is not in the catalog | `/lego-brick` |

Every change is shown as a **plan first**: new joints, inputs that become endogenous or exogenous, new simultaneous blocks, frequency mismatches, conflicts, and which neighbouring bricks must be re-validated. Nothing is written until you approve. The tool checks the wiring (units, timing, duplicate providers, accounting identities, bridges between frequencies); whether a brick is *economically* right stays with calibration and validation, including a neutral-attachment test (a new brick set to neutral values must reproduce the old baseline).

See the [guide](docs/lego.md) and two worked examples (open the HTML files in a browser): [a six-brick set with one brick in the parts bin](lego/examples/small-open-economy.html) and [the full twelve-brick set](lego/examples/small-open-economy-full.html). The engine is `python tools/lego.py` (standard library only).

**Building up.** Bricks stack vertically with no limit on the number of levels: a brick stands on the bricks whose outputs it reads, so a causal chain in which world prices feed an oil sector that feeds the fiscal rule builds up three levels. Bricks that read each other stand side by side. In the default grid the stacks stand side by side; `python tools/lego.py arrange <manifest> --apply` builds the whole set into a stepped pyramid. Positions are stored in the manifest, so any brick can be moved by hand, and they never change the wiring.

**The full set.** The full example as drawn by `/lego-show`. The baseplate is the core model, bricks are components colored by type, and studs are colored by what each brick is made of. Dashed sockets are inputs running on stubs, dashed bricks are catalog components that would supply them, and badges show validation status.

![Lego view of a small open-economy model built as a stepped pyramid: the core baseplate as the ground, foundation components on the bottom step, and on the steps above them the policy rules, sectors, satellites and outputs that read their outputs; a dashed catalog brick in the front yard would fill an open input](docs/images/lego-full-set-v2.png)

**A starter set.** The core with five bricks, built as a small three-step pyramid. Dashed yellow sockets on the baseplate and on bricks are open studs running on stubs; the dashed ghost bricks in the front yard are catalog bricks that would fill them (trade, carbon pricing, physical climate damage, resource revenue). A detached brick waits in the parts bin and says which open stud it would fill.

![A starter lego set: a baseplate with five bricks in a three-step pyramid, four dashed ghost bricks suggested for open studs, and a detached financial-accelerator brick in the parts bin that would fill credit_spread](docs/images/lego-starter-set-v2.png)

**Inside the bricks.** Each brick can declare its elements, each with its own color and symbol:

| Element | Symbol | Color | Status shown |
|---|---|---|---|
| Variables | x | yellow | endogenous, exogenous |
| Equations | = | blue | count checked against the endogenous variables |
| Parameters | θ | red | estimated, calibrated, or an assumption without a source |
| Shocks | ε | orange | count |
| Data series | D | green | count and vintage |
| Constraints | ≤ | purple | verified in a run, or not yet verified |

The studs on each brick are shared among its elements in proportion to their counts, so a heavily parameterized block or a data-rich satellite stands out at a glance; a switch under the picture turns the studs back to the component color. The **Inside the bricks** panel lists every brick with a proportional bar, the counts with their status, and findings that matter for the model: a brick whose equations do not match its endogenous variables, parameters that are assumptions without a source (to be shown in sensitivity runs), and constraints not yet verified in a run (a warning if the brick is marked validated). These findings are warnings and notes, never errors. Elements are optional: a brick that does not declare them keeps plain studs. `python tools/lego.py elements <manifest> <brick> --from-mod model.mod` counts them from a Dynare file (estimated parameters come from `estimated_params`, shocks from `varexo`, data from `varobs`), and `--set parameters.assumed=3 data.vintage=2026Q2` adds what the code cannot tell. Symbols as well as colors identify each element, so the picture also reads in grayscale and for color-blind readers.

![The Inside the bricks panel of the full example: for each brick a bar split by element and the counts by status, with flags for a non-square labor block, unsourced parameters and unverified constraints](docs/images/lego-inside-bricks.png)

**Hover to see the wiring.** Hovering a brick fades everything it is not connected to. Here the fiscal rule is highlighted together with the core it feeds, the monetary rule it reads and the carbon-pricing block whose revenue it receives. The hover text also lists the brick's elements and findings.

![Hovering the fiscal-debt-rule brick: it and the bricks it connects to stay lit while the rest fade](docs/images/lego-hover-v2.png)

## Quality controls
- **You decide.** Agents advise; nothing is written without your approval.
- **Known answers first.** Before trusting a model's numbers, the validator reproduces small synthetic cases with an exact answer (`tools/known_answer.py`): a quarterly flow that must sum to 10 while the same numbers as a stock give 4, a year with a duplicated quarter that must be refused, an AR(1) estimate, the impulse responses of a known VAR, a Solow and a debt steady state.
- **Independent validation.** The agents or people who build a model do not validate it. Validation covers conceptual soundness, independent re-implementation of core outputs, benchmarks, sensitivity and stress cases, with a rating of PASS, PASS WITH CONDITIONS, FAIL or NOT ASSESSED.
- **No fabrication.** Missing data, code or results yield `NOT ASSESSED — NO DATA` rather than invented numbers, citations or durations.
- **Benchmark first.** Complex and AI models are compared with a simple transparent benchmark on the same data and split.
- **Uncertainty is part of the result.** Forecasts, scenarios and estimates carry ranges and stated assumptions. Elasticities, closures and damage functions are varied, not assumed.
- **Model-specific checks.** Accounting identities and steady-state residuals for DSGE and macro models; balance and benchmark-replication tests for IO, SAM and CGE models; determinacy and accuracy diagnostics for solutions; look-ahead and leakage checks for forecasting and AI.
- **Reproducibility.** Seeds, software versions, data vintages and a one-command replication path for released results.
- **Modular integrity.** For lego models: every exchanged variable is declared with a unit and timing, every input has a source or a documented stub, bricks on a different frequency need a bridge with a declared method for each variable, tested on known answers, and a brick changed since validation is marked stale until it is re-validated. Each brick keeps three separate records: wiring, numbers and the economist's sign-off, and a sign-off is withdrawn when the brick changes.
- **Data protection.** Data classification levels, protected folders, command guards and a ban on restricted data in prompts.

## Repository layout
```
AGENTS.md                  project instructions for every coding agent (CLAUDE.md and GEMINI.md import it)
studio-config.yaml         rigor by model class, data classes, approved toolchains, AI governance
.claude/agents/            157 agent definitions
.claude/skills/            118 commands (one SKILL.md each)
.claude/rules/             path-scoped standards (models, DSGE, sectoral/trade/climate, econometrics, R, Stata, EViews, GEMPACK, lego manifests, code translation, AI/ML, RL, LLM, data, forecasts, validation, ...)
.claude/hooks/             Python guard scripts: session context, command guard, protected paths, document checks, audit log
.agents/ .grok/ .cursor/   generated copies of commands and rules for other coding agents; Cursor hooks
.githooks/                 git pre-commit guard (any tool)
.claude/docs/              collaboration protocol, coordination, phase gates, risk levels, model classes, confidentiality and AI use
docs/                      templates (23), lego guide, guide for AI agents (docs/agents.md), screenshots (docs/images), agent roster, command catalog, code translation guide with the language list and idioms (docs/translation), what each estimator needs (docs/audit); briefs, models, notes, references, training
.mcp.json                  registers the studio's MCP server for Claude Code (.cursor/mcp.json, .vscode/mcp.json and .gemini/settings.json for Cursor, VS Code and Gemini CLI)
mcp/servers.json           the MCP servers behind the gateway
extensions/                operations, codes and model stores added to the studio protocol (register(api))
lego/                      brick catalog (20 reusable bricks), shared port definitions, two worked examples, a bridge exercise
models/                    model code by family: semi-structural, fpas, financial-programming, dsge, multicountry,
                           io-sam, cge, trade, climate, sfc, abm, games, ai, llm, econometrics
                           (each model with its code, its model.lego.json and an output/ folder with one subfolder per run;
                           estimation-only econometric models need no manifest)
translations/              code translation workspaces (uploaded source code goes to translations/incoming/, outside git)
data/ forecasts/ validation/ production/ tests/ notebooks/ scripts/    working folders
tools/lego.py              lego engine: catalog, new, show, check, attach, detach, swap, arrange, bridge-test, validate, approve, elements
tools/bridge.py            frequency bridges: conversion with a declared method, completeness checks, known-answer tests
tools/known_answer.py      known-answer exercises for validators and teaching (bridges, AR(1), VAR impulse responses, steady states)
tools/studio_api.py        the studio protocol for agents and programs: handshake, operations, finding codes and fixes, safe writes, extensions
tools/mcp_server.py        connects the studio to MCP clients: operations as tools, skills as prompts, guides and registries as resources
tools/mcp_gateway.py       one MCP server in front of many: parallel start, tool search, parallel calls, allow and deny lists
tools/workspace.py         shared workspace for many agents: tracks, safe concurrent writes, log, inbox, leases, plain-language reports, people's notes, constraints, freezes, pauses and vetoes
tools/economy.py           Agent Economy Lab: agent-based economies of households, firms, a bank, a government, a monetary authority and any other entities you add; every rule a formula; bookkeeping check; known-answer tests
tools/evolve.py            the improvement loop: studies with targets, agents' proposals and the loop's own, parallel scoring, hidden cases against overfitting
tools/swarm.py             a swarm of agents calibrating the economy through the protocol and the workspace, with a person stepping in
tools/sweep.py             Open Problems Lab: literature and priority sweep (arXiv, OpenAlex, Semantic Scholar, Crossref, GitHub, proof repositories), searched and not searched
tools/claims.py            Open Problems Lab: claims ledger with the four questions, fixed status words and a wording check
tools/certify.py           Open Problems Lab: checker of SAT refutations (DRAT/RUP), exact rational LP certificates, controls and tamper tests
tools/solvers.py           Open Problems Lab: optional SAT (python-sat), SMT (z3) and LP (scipy) back ends
tools/package.py           Open Problems Lab: deposit package, privacy scrub, fresh-copy run, numbers and their descriptions
tools/research.py          Open Problems Lab operations for the protocol (opl.*), with a gate that only a person can open
opl/                       Open Problems Lab: results (one folder each) and a worked example
tools/replication.py       Paper Replication Lab: replication ledger, draft claims from a PDF, comparison, status words, robustness counts, report (prl.*)
replication/               Paper Replication Lab: one folder per replicated paper and a worked example
tools/lego_view.py         isometric 3D picture of a lego set (self-contained HTML)
tools/intake.py            reads research notes (numbered paragraphs), inventories data workbooks and shows the formulas behind them, for /research-plan
tools/report.py            writes a Word report and a PowerPoint presentation from a Markdown results report, and collects all results in one folder and zip (standard library only)
tools/translate.py         code translation: languages, idioms, inventory of a code folder, translation workspace and plan, output comparison, source check
tools/econ_audit.py        econometric audit: what each estimator needs, residual tests, every specification (multiverse), size and power on simulated data, data fingerprints, verdict by rule, wording check
tools/ardl_checks.py       ARDL and the bounds test: critical values simulated for the sample, specification grid, power
tools/models.py            which AI model and effort each group of agents uses (profiles), and requests to one or several partner models from other providers (ask, panel, chain)
tools/validate_studio.py   integrity check (counts, references, hooks, settings, lego catalog and examples)
tools/test_studio.py       tests for hooks, guards, lego engine, agent adapters and documentation consistency
tools/test_agents.py       tests for the machine side: protocol, and the parts built on it (run with test_studio.py)
tools/sync_agents.py       regenerates the copies for other coding agents from .claude/
tools/precommit_guard.py   git pre-commit guard for restricted data, raw data and secrets
```

## Intended use: public data only
This studio is a **template**, not an official product of any institution. It is intended for work with **public data** (published statistics, open datasets, published literature) and for development, learning and prototyping.

**Internal, restricted or confidential data.** If you want to use the studio with non-public data, you **MUST** first comply with your organization's IT policies and data-governance guidelines. That includes:
- **Where it may run:** only on approved machines, networks and environments, whether a managed workstation, a secure server or an approved cloud tenant.
- **How it may be run:** only with approved tools, AI services and models, and with the access controls, logging and retention rules your organization requires.
- **What may leave the environment:** nothing sensitive goes to external services, prompts or logs unless your organization explicitly authorizes it.
- **Review and sign-off:** involve your IT security, data-governance and model-risk functions before you start.

Adapt `studio-config.yaml` and `.claude/docs/confidentiality-and-ai-use.md` to those rules before adding any non-public data. The hooks and permissions here are safeguards against mistakes, not a substitute for policy, and they do not make a non-compliant setup compliant. When in doubt, use public or synthetic data only.

## Limitations
- The agents are expert instructions for an AI assistant. Their outputs (equations, code, parameter sources, literature, numbers) are claims to be checked, and the studio's process is built around checking them.
- The agent descriptions of competencies and quality gates summarize standard practice. Have practitioners in your field review them before relying on them.
- Generated models are only as good as the data, specification and validation behind them. The studio does not replace subject-matter judgment or country knowledge.
- Commands that use several specialists work best in tools that run subagents. Elsewhere the agent applies each specialist's instructions in turn, which is slower. In Claude Code they use the `Task` tool; if your version names it differently (for example `Agent`), adjust the `allowed-tools` line in `.claude/skills/*/SKILL.md`.
- Automatic hooks run in Claude Code and Cursor only. In other tools the rules still apply and the git guard still blocks risky commits, but commands are not checked before they run. The hooks call `python`; where only `python3` exists (common on macOS), add a `python` alias or the hooks do nothing.
- Cursor reads commands from both `.agents/skills/` and `.claude/skills/`, so it may list each command twice. The two copies have the same instructions.

## Customizing
Agents and skills are Markdown files with YAML frontmatter; edit them freely. After changes run `python tools/validate_studio.py`. To add an agent, create `.claude/agents/<name>.md` and list it as a peer in the related agents. To add a command, create `.claude/skills/<name>/SKILL.md`. Path-scoped standards live in `.claude/rules/`. After changing commands or rules, run `python tools/sync_agents.py` to update the copies for other coding agents.

## Version history
- **4.1.1** — New model versions need no studio update: partner model names live only in your settings, and `claude_ids` in the settings points the short Claude names (`opus`, `sonnet`) to a new version.
- **4.1.0** — Several AI models working together. Any number of partner models can be named, each from its own provider and with its own key, and each in the role the user chooses: supervisor, idea partner, referee, or the new worker role, in which an outside model does the task itself and marks every number it could not compute. Providers are built in for OpenAI, Anthropic, OpenRouter, Gemini, DeepSeek, Mistral, xAI, Groq, Together, Ollama and LM Studio, and any other OpenAI-compatible service can be added. `python tools/models.py panel` sends one request to several partners at once and saves the replies side by side with each verdict and the tokens used; `chain` runs them in order, each reading the earlier replies; `partners` shows who is set up and whether each key is present; `test` checks every connection.
- **3.10.1** — Fix: `python tools/econ_audit.py multiverse` and `calibrate` printed nothing and exited as if they had passed, because their `--cmd` option overwrote the name of the command. Every command is now tested from the command line, and an unhandled command stops with an error.
- **3.10.0** — The econometric audit now does what a review from memory cannot, for any model. `multiverse` reruns the user's estimation script over every combination of reasonable choices (controls, lags, fixed effects, clustering, samples, trends) and flags a result whose sign, size or significance depends on them. `calibrate` reruns the estimation on data simulated from the fitted model with a known effect, to measure the real false-positive rate and the power of the test behind each claim, so "significant" and "no effect" are both checked. An independent agent rebuilds the model blind, from the data and the question only, and the two are compared. The data and code are fingerprinted, so evidence goes stale when they change. Critical values must be computed, never quoted from memory; for ARDL models the bounds-test critical values are simulated for the actual sample (`tools/ardl_checks.py`, matching the published tables and statsmodels), with a ready-made specification grid and power check. Any estimator can be audited (`other` starts from the common conditions).
- **3.9.0** — Econometric audit. `/audit-econometrics` lists everything an estimator needs (OLS, ARDL and the bounds test, VAR, VECM, IV, panel fixed effects, difference-in-differences, local projections, logit and probit), checks each condition with a test whose output is saved, has an independent agent try to break the result, and gives the verdict by rule: a required condition that fails rejects the model, and one nobody tested blocks acceptance. Each claim of the write-up is supported, not supported or unverified. `tools/econ_audit.py` runs the residual tests itself (Ljung-Box, Breusch-Godfrey, Durbin-Watson, ARCH LM, Jarque-Bera; they match statsmodels), so "the residuals look fine" always has numbers behind it. `/explain-results` explains results in plain language from a fixed template (what was estimated, what it rests on, how large in real units, how sure, what would change it) and flags wording the evidence does not support: causal verbs for associations, "significant" without a size, "no effect" from an insignificant estimate, p-values read as probabilities of hypotheses. `/roast-my-model` runs the same audit and gives the final results with some humor, about the model and never its author, without softening the verdict. Thanks to samclemmens on Reddit for the idea.
- **3.8.0** — Several AI models in one studio. Agents fall into three groups (hard, standard, light), and a profile gives each group a model and an effort level, for example Fable at high effort for proofs and validation, Fable at medium for most work and Opus for literature and priority searches (`python tools/models.py use mixed`). A partner model from another provider (OpenAI, Anthropic, or any OpenAI-compatible service such as Gemini or a local model) can propose ideas and supervise the work, in the same session or in a second coding agent on the same folder. Nothing is sent to a partner until the user allows it, and restricted, internal and raw data are never sent. New command `/model-team` and guide `docs/model-routing.md`.
- **3.7.0** — Code translation ends with an idiom pass: after the comparison passes, the translator looks in the target's manual and packages for functions that replace hand-written math (least squares, derivatives, sums of squares, tables built row by row), changes one construct at a time and reruns the comparison. Language catalog entries can list these native functions, and the plan shows them. The Python-to-Cozy example now includes a review by Cozy's author and his idiomatic revision, which writes byte-identical outputs.
- **3.6.0** — Code translation covers 67 languages and tools, up from 32. New: agent-based and system-dynamics tools (NetLogo, Mesa, Repast, MASON, AnyLogic, Vensim, Stella, Powersim, Modelica), model languages (MPSGE, gEcon, Dolo, the Macroeconomic Model Data Base, MATLAB DSGE toolkits), optimization languages (Pyomo, JuMP, MathProg, OPL, Mosel, AIMMS, LINGO, MiniZinc), seasonal adjustment and time series (X-13ARIMA-SEATS, JDemetra+, PcGive, Microfit, JMulTi, SHAZAM), Bayesian tools (PyMC, NumPyro, Turing.jl), Minitab, JMP and Statistica, each with its pitfalls, and Cozy, a new matrix language for econometrics. Files are recognized by content where languages share an extension. A Python program was translated to Cozy from its manual alone and matched the original's outputs.
- **3.5.0** — Paper Replication Lab (PRL): give the studio a paper or a working paper and find out to what extent its results hold and by how much. Ten agents (orchestration, claims extraction, replication-package search, data reconstruction, computational reproduction, independent reimplementation, robustness reanalysis, theory and model results, assessment, reports), eight commands (`/replicate-paper` and the steps it runs) and a rule that keeps four levels apart (reproduction, reimplementation, reanalysis, extension). New tool `tools/replication.py`: a replication ledger, draft claims from a PDF, fixed status words, relative differences, ratios, confidence and prediction intervals, "holds in k of n variants", a root cause for every gap, a report and a wording check; protocol operations `prl.*`. A worked example in `replication/examples/` replicates a made-up paper with deliberate slips. Thanks to Gon Huertas for the idea.
- **3.4.0** — Open Problems Lab (OPL): agents for research on open problems in economic theory and game theory. Seven field specialists that the studio did not have (auction theory, matching markets, fair division, algorithmic game theory, social choice, information design and contracts, learning in games) and thirteen agents for the research process: finding problems, priority sweeps, exact statements, exact computation, certificates, independent verification, proofs, referee reading, Lean 4, number audits, packages, correspondence and orchestration. Twelve new commands (`/open-problem` and the steps it runs) and three rules (claims and status, certificates, public texts). New tools: a sweep that lists what was searched and what was not, and notices a renamed repository or a search that returned nothing for the wrong reason; a claims ledger; a checker of SAT refutations and exact LP certificates; a package builder with a privacy scrub, a run from a fresh copy and a check that each number is described the way the program defined it. Protocol operations `opl.*` for outside agents, with `opl.approve` reserved to people. Personal details go in an untracked local settings file. A worked example in `opl/examples/` recomputes known values.
- **3.3.0** — Money can be created or destroyed on purpose in the Agent Economy Lab (AEL). An entity's new `issue` formula creates money in its own account (or destroys it, if negative), and a built-in `money_issuer` creates money and spends it on goods. The bookkeeping check stays, as a check and not a limit: it counts money created on purpose and flags only money that appears or vanishes without a recorded flow, a sign of a mistake. `"money_check": false` turns it off. The top of the README describes the lab in two sentences.
- **3.2.1** — Outside agents can use the studio's own agents, not only its tools. New operations list the 127 specialist agents and the skills, return a specialist's full instructions, and write a ready-to-use brief (a specialist's instructions plus the outside agent's task) to give to the outside agent's own model or subagent: `agents.list`, `agents.get`, `agents.brief`, `skills.list`, `skills.get`, over MCP and the protocol alike. Each specialist is also an MCP resource (`studio://agents/<name>`).
- **3.2.0** — Every rule in the Agent Economy Lab (AEL) can be changed or added. All behaviour is now a rule that people or agents can replace with a formula: spending, planned output, expectations, prices, wages, dividends, defaults, government purchases, taxes, benefits, reservation wages and the policy rate. Parameter rules set any parameter, or add a new quantity, from the state of the economy each period, so a rule can switch when a condition is met. Scheduled changes bring in new rules, parameters and entities from a given period, or remove entities. Checks state conditions people or agents want to hold, and each run reports which held. The period can be a quarter, a month or a year. Money is still checked every period, and a new known-answer test confirms that a scheduled change and a parameter rule take effect exactly when they should. The README also makes clear that the studio's users can be AI agents from outside the studio.
- **3.1.0** — The Agent Economy Lab (AEL) takes other entities, not only households and firms. Any economy can now add entities such as a foreign sector (exports and imports), pension funds or a charity, as many of each as needed. New kinds can be defined by people or agents in the configuration, with their own parameters and three formulas (what they collect from households, what they pay them and what they buy from firms), and no code; extensions can add kinds in code. Money is still checked every quarter, entities included, and a new known-answer test checks that an entity collects exactly what its formula says. `python tools/economy.py entities` lists the kinds, and `--entity foreign --entity pension_fund:3` adds them to a run.
- **3.0.0** — The studio's users can be AI agents as well as people, at scale. Versions 2.5 to 2.9 come together, including recursive self-improvement modeling (RSIM): agents talk to the studio in their own compact language, through MCP from any client or directly; one agent reaches hundreds of MCP servers through the gateway; hundreds of agents work on the same models in a shared workspace; an improvement loop with hidden cases lets them improve models over many rounds; and the Agent Economy Lab (AEL) lets them build economies of thousands of agents to work on. People stay in charge throughout, with plain-language reports, notes, constraints, freezes, pauses, vetoes and the economist's sign-off. New: `tools/swarm.py` runs 100 agents calibrating the economy with a person stepping in partway, a summary of all this at the top of this README, and a version history that says who each version is for.
- **2.9.0** — Recursive self-improvement modeling (RSIM): agents that improve models by themselves, round after round, each round building on the best result of the last, with people in charge. An improvement loop (`tools/evolve.py`): a study sets targets for a model's results (for example unemployment and inflation), what may change and a budget. Agents propose changes with a reason, the loop adds its own variations of the best so far, and every candidate is scored in parallel. A better candidate is accepted only if it also holds up on hidden cases that no agent can see, so agents cannot win by fitting the cases they were shown. People can freeze parameters, pause, stop, and read in the report who proposed what and what was refused.
- **2.8.0** — Agent Economy Lab (AEL), for agents and people to build on. `tools/economy.py` is a capability for building agent-based economies at the scale you choose, not a fixed model. For example, an economy of 10,000 households and 1,000 firms. It adds a bank, a government and a monetary authority, and each household has its own productivity, job, income and savings. Every payment moves money between accounts, so money is never created or lost by mistake: each run checks this every quarter. Behaviour rules (how households spend, how firms set prices and wages, how the policy rate responds) are short formulas that a person or an agent can replace without writing code, checked against a list of allowed names before they run. Known-answer tests, many runs in parallel, and the same operations for agents through the protocol, MCP and the shared workspace. Setup files for Cursor, VS Code and Gemini CLI join the one for Claude Code, so the studio's MCP server works in each of them out of the box.
- **2.7.0** — For many AI agents working at the same time, with people in charge. Until now the studio assumed one user at a time. A shared workspace (`tools/workspace.py`) lets many agents work on the same model at once, tested with 100, without any agent overwriting another's change. Everything they do is logged. At any moment a person can ask for a plain-language report of where the work stands and what each agent did, and steer the agents: leave notes, set constraints the agents must read before they change anything else, freeze parts of the model, pause the work, undo a change, or answer an agent's question.
- **2.6.0** — For any AI tool that speaks MCP (Model Context Protocol), the open standard for connecting AI tools to other software. It is supported by Claude Code, Claude Desktop, Cursor, VS Code with GitHub Copilot, Gemini CLI, Codex, Windsurf and others; nothing here is specific to one of them. The studio can be connected to these tools through MCP (`tools/mcp_server.py`, set up once in the tool), so their agents can call its operations directly, run its 94 skills as prompts and read its registries and guides. A gateway (`tools/mcp_gateway.py`) connects one agent to many MCP servers at once (tested with 100): it starts them in parallel, lets the agent search all their tools by keyword, and runs many calls in parallel in one request.
- **2.5.0** — For AI agents as the users of the studio. Until 2.4 the studio was built for people: commands, readable reports and plans in prose. From 2.5 an AI agent can use the studio directly, to build and check models on its own, in a compact language of its own instead of prose: short JSON messages, numbered findings, ready-made fixes the agent sends back unchanged, and safe writes. One call (`hello`) teaches an agent the whole language. A person can turn any of the agent's messages back into plain language at any time, and the economist's sign-off stays with people. See `tools/studio_api.py` and `docs/agents.md`.
- **2.4.0** — For people: tested conversions between data frequencies. When part of a model runs on annual data and the rest on quarterly data, the model must now say how each variable converts: summed (flows such as GDP), last value (stocks such as debt) or averaged (rates such as the policy rate). Before, a note was enough. The method is now tested on cases with a known answer (the quarters 1, 2, 3, 4 give 10, 4 or 2.5), and a year with a missing or duplicated quarter is refused. Each part of a model keeps three separate records: is it wired correctly, have its numbers been validated independently, and has an economist signed it off; a sign-off is withdrawn when the part changes. New known-answer exercises for validators (`tools/known_answer.py`). Thanks to the QuantEcon community for the suggestion.
- **2.2.1** — No invented durations: model classes, the planner, `/model-brief` and `/select-model-class` no longer give fixed timelines such as "days to 2 weeks". Plans name what sets the calendar (data access, reviews, validation, sign-off), and dates come only from the user's deadlines, fixed dates or records of earlier projects.
- **2.2.0** — Code translation between the languages and software used for economic models: 32 languages and tools listed with their pitfalls (Stata, R, Python, SAS, SPSS, EViews, RATS, gretl, MATLAB, Octave, Julia, Dynare, IRIS, RISE, TROLL, GAMS, GEMPACK, AMPL, Stan/JAGS, Fortran, C/C++, COBOL, GAUSS, Excel/VBA, FAME/AREMOS, SQL and others). Six agents (architect, source-code analyst, statistical, model and legacy translators, independent equivalence auditor), five commands (`/code-inventory`, `/translation-plan`, `/translate-code`, `/translate-model`, `/equivalence-test`), a rule for translation workspaces, a side-by-side idiom table, and `tools/translate.py` for inventories, plans, output comparison and source checks.
- **2.1.1** — Every chart and table in a report comes from saved code: a model run, or a chart script saved next to the chart and listed in the report's annex.
- **2.1.0** — PowerPoint presentations: `/research-plan` also ends with a deck built from the results report, with a questions-and-answers slide and, for each question or objective, the answer next to its chart, followed by its tables (`python tools/report.py pptx`). All results in one place: the deliverables, charts, code and every run folder a report names are collected in one folder and a zip with an index by question (`python tools/report.py bundle`). Policy briefs can be turned into slides too.
- **1.10.0** — Word reports: `/research-plan` ends with a Word file that answers each question or objective with its charts and tables, from a new results template and `tools/report.py`. Policy briefs, technical notes and chart packs can be exported to Word too.
- **1.9.0** — Research notes, plans and objectives as input: `/research-plan` turns a note in any form, with or without data, into modeling tasks and results. New cross-country skills (`/debt-decomposition`, `/vulnerability-dashboard`, `/country-typology`), probability-weighted scenarios, two new agents, and `tools/intake.py` for reading notes and data files.
- **1.8.3** — GTAP and GEMPACK support: GEMPACK is an approved toolchain, with rules for TABLO and command files (one `.cmf` per experiment with closure and shocks, multi-step solutions with accuracy reported, zero-shock benchmark check, aggregation mapping and database version kept, welfare decomposition and subtotals, results exported to `output/<run-id>/`). The GTAP database is treated as licensed data and never committed or shared. `/build-cge` offers the GEMPACK or GAMS route for GTAP models and `/setup-environment` checks GEMPACK.
- **1.8.2** — EViews support: EViews is an approved toolchain, with rules for programs (a master `run.prg`, workfiles rebuilt by the program and never edited by hand, model objects and scenarios written in code, logged seed, outputs saved to `output/<run-id>/`, batch runs) and an EViews check in `/setup-environment`.
- **1.8.1** — R rules on the same pattern as Stata: a master `run.R` run with `Rscript`, packages pinned with `renv`, relative paths, logged seed, outputs and session details saved to `output/<run-id>/`, and `testthat` tests. `/setup-environment` checks R and sets up `renv`.
- **1.8.0** — Saved results and Stata support. Model code always lives in files in the model folder, and every run saves its results (tables, charts, simulated paths, forecasts) to `output/<run-id>/` with a run log, including results first shown in a chat. Stata is an approved toolchain, with rules for do-files (master `run.do`, pinned version, logged seed, text logs, batch mode) and a Stata check in `/setup-environment`.
- **1.7.1** — README demo: an unedited, real-time recording of the studio building a draft oil-shock model for Norway, from `/start` to an independently reviewed model and results report.
- **1.7.0** — Lego stacking follows the model's causal chains: a brick now stands on any brick whose outputs it reads, also within a layer, so a chain in which world prices feed an oil sector that feeds the fiscal rule builds three levels on its own. Bricks that read each other stand side by side, and pyramid steps are sized to the bricks that belong on them. Example sets re-arranged and README lego images regenerated.
- **1.6.2** — Fixes from an end-to-end test on a Dynare model: element counts ignore names repeated inside blocks such as `shocks`, follow `@#if` macro branches, and keep the modeler's judgments (assumed parameters, verified constraints, data vintage) on a recount; marking parameters as assumed no longer changes the parameter total.
- **1.5.0** — Inside the bricks: bricks can declare their elements (variables, equations, parameters, shocks, data, constraints) with their status. Studs are colored by element, a new panel shows each brick's makeup, `check` flags non-square blocks, unsourced parameters and unverified constraints, and `lego.py elements` counts elements from Dynare files. README header and lego images updated.
- **1.4.2** — Improved agents and skills: fuller, more professional guidance written from a modeler's perspective, with lego engine workflows unchanged.
- **1.4.1** — Completes 1.4.0: `check` warns when hand-placed bricks overlap or float; a naming fix for the capital-flows specialist; `lego.py arrange` documented in `/lego-show` and the lego rule.
- **1.4.0** — Open-economy policy mix: four agents (framework, external frictions, microfounded model, low-income countries) and three bricks (FX intervention, capital flow measures, macroprudential policy). Lego view: vertical stacking with no limit on levels; `lego.py arrange` builds a set into a stepped pyramid with positions stored in the manifest; `lego.py validate` records validation results with evidence; identities come with their bricks; parts-bin suggestions; clearer change plans. Cursor guards answer in JSON; git guard finds a working Python. New README pictures.
- **1.3.0** — Works with any coding agent: `AGENTS.md` as the shared instructions (imported by `CLAUDE.md` and `GEMINI.md`); command and rule copies for Codex, Cursor, Grok Build and Gemini generated from `.claude/` by `tools/sync_agents.py`; Cursor hooks; a git pre-commit guard for every tool. Raw data protected from shell edits as well as file edits. `models/econometrics/` with its own rules. README rewritten for practitioners.
- **1.2.0** — Models as lego sets: `/lego-map`, `/lego-show`, `/lego-add`, `/lego-detach`, `/lego-swap`, `/lego-check`, `/lego-brick`; `tools/lego.py` engine (plans before changes, stubs, slots, simultaneity and solve order, identities, frequency bridges, stale-brick tracking, isometric 3D picture); catalog of 16 bricks and shared port definitions; every `/build-*` command now registers a lego manifest.
- **1.1.0** — Agents reorganized by area of expertise (no hierarchy); added input-output/SAM, CGE, quantitative trade, production-network, regional/spatial, agriculture, carbon-pricing, physical-climate-risk, resource-economy, optimal-policy, banking, expectations, tax-revenue, survey-microdata and symbolic-derivation specialists; added build-io-sam, build-cge, build-trade-model, build-climate-macro, carbon-pricing-analysis, trade-policy-analysis and supply-chain-shock commands; README rewritten.
- **1.0.0** — Initial release: 115 agents, 72 commands, hooks, rules and templates.

## Acknowledgements
Thanks to Dimitris Drakopoulos for ideas and strong support, to Gon Huertas for the idea of the Paper Replication Lab, to loveconomics on Reddit for ideas for the demo videos, to samclemmens on Reddit for the idea of the econometric audit (`/roast-my-model`), and to Mico Mrkaic for suggesting Cozy and the translation test.

## Disclaimer
By using the studio, you agree to the following.

- **Independent project.** The studio is an independent, open-source project. It is not affiliated with, endorsed by or produced for any employer, institution, government or company, and nothing in it states the views or policies of any of them.
- **No professional advice.** The studio, its outputs and its examples are for research, teaching and prototyping. They are not investment, financial, legal, tax, accounting or policy advice, and must not be relied on as such.
- **AI outputs can be wrong.** The agents run on third-party AI models, which can make mistakes, including in equations, code, data, numbers, citations and summaries of papers. Users are responsible for checking every output and for every decision based on it. Labels such as "validated" mean that a model passed the studio's own checks; they are not a certification or a guarantee of correctness.
- **No warranty, no liability.** The software and its documentation are provided "as is", without warranty of any kind, under the MIT License. To the fullest extent permitted by law, the authors and contributors are not liable for any loss or damage arising from the use of the studio or its outputs.
- **Third-party services, data and software.** The studio runs inside coding agents and AI services chosen by the user (for example Claude Code, Codex, Cursor or Gemini CLI). Their terms of use, privacy policies and costs apply, and prompts and files shared in a session go to the service the user chose. The studio itself collects no data about its users; its tools contact outside websites only when the user runs a command that fetches public data or searches the literature. Users are responsible for respecting the licenses and terms of the data, papers, software (such as Stata or MATLAB) and MCP servers they use with it.
- **Replication reports.** A replication report describes how far a paper's results could be reproduced with the data, code and choices recorded in it. A difference is not, by itself, evidence of an error or of misconduct by the authors.
- **Confidential data.** See [Intended use: public data only](#intended-use-public-data-only). Users are responsible for following their organization's rules before using the studio with any non-public data.
- **Trademarks.** Claude and Claude Code are trademarks of Anthropic; ChatGPT and Codex of OpenAI; Gemini of Google; Grok of xAI; Cursor of Anysphere; Stata of StataCorp; MATLAB of The MathWorks; EViews of S&P Global. These and all other product names belong to their owners and are used only to describe compatibility. Their use does not imply any affiliation or endorsement.

## License
MIT. See [LICENSE](LICENSE).
