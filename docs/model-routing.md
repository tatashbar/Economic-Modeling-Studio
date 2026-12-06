# Several AI models in one studio

By default every agent runs on the model of the session. The studio can instead give each kind of work its own model and effort level, and bring in a second model, from the same or another provider, to propose ideas and supervise the work. The command `/model-team` guides the setup; `tools/models.py` does it.

## Three arrangements

| Arrangement | How it works | Typical use |
|---|---|---|
| **Groups in one session** | Each agent belongs to a group: hard, standard or light. A profile gives each group a model and an effort level, written into the agent files. | Fable at high effort for proofs and validation, Fable at medium for most work, Opus for literature and priority searches |
| **Worker and supervisor in one session** | The session's model does the work. A partner model from another provider proposes ideas before and reviews the work after, through `python tools/models.py ask`. | Claude as the developer and drafter, an OpenAI model for ideas and supervision |
| **Worker and supervisor in two sessions** | Two coding agents open the same studio folder and exchange drafts and reviews as files in `production/model-team/handoff/`. | Claude Code as the worker and Codex as the supervisor, each steered by the user |

The arrangements can be combined: groups for the worker's own agents, plus a partner for supervision.

## Groups and profiles

The groups are listed in [`models/routing.json`](models/routing.json):

- **hard** (28 agents): solving and checking models, identification, proofs and certificates, validation and equivalence verdicts, planning a whole project
- **light** (8 agents): literature and priority searches, locating papers and packages, extracting claims, cataloguing
- **standard** (all the others): building, estimating, translating, analysing data and writing

| Profile | Hard | Standard | Light |
|---|---|---|---|
| `single` (default) | the session's model | the session's model | the session's model |
| `mixed` | Fable, high effort | Fable, medium effort | Opus, medium effort |
| `economy` | Opus, high effort | Sonnet, medium effort | Haiku, low effort |
| `worker-supervisor` | as `mixed`, plus a partner model as supervisor | | |

```
python tools/models.py profiles
python tools/models.py use mixed
python tools/models.py show
```

`use` writes `model:` and `effort:` into each file in `.claude/agents/` and records the choice in your untracked `studio-config.local.yaml`. Claude Code reads these lines when it runs an agent as a subagent; start a new session after a change. To move one agent to another group, edit `routing.json` and run `python tools/models.py apply`. To return to one model for everything, `python tools/models.py use single`.

The agent files are tracked by git, so a profile other than `single` shows as changes to them. Before `git pull`, run `git stash` and afterwards `git stash pop`, or run `python tools/models.py use single`, pull, and choose the profile again.

Other coding agents (Codex, Cursor, Gemini CLI and others) choose models in their own settings; the groups apply to Claude Code's subagents. The partner model works from any of them.

## Partner models from other providers

A partner has a role: `supervisor` (reviews the work against the brief and starts with `VERDICT: ACCEPT` or `VERDICT: REVISE`), `ideation` (proposes approaches, each with what it would show, how to test it, its risk and cost), `reviewer` (a referee report) or `worker` (does the task itself, marking what it could not compute, so the session's model can review it). The user decides which model takes which role; two partner models can take two roles, for example a strong model as supervisor and a cheaper one as worker. A role with another name gets the referee instructions, or its own text in `instructions`. Set the roles in `studio-config.local.yaml`:

```yaml
models:
  profile: "worker-supervisor"
  external_models_allowed: true
  roles: {"supervisor": {"provider": "openai", "model": "<model name>", "effort": "high"}, "ideation": {"provider": "openai", "model": "<model name>", "effort": "medium"}}
```

| Provider | Needs | Key |
|---|---|---|
| `openai` | `pip install openai` | `OPENAI_API_KEY` |
| `anthropic` (another Claude model, for example when the studio runs in Codex) | `pip install anthropic` | `ANTHROPIC_API_KEY` |
| `openrouter` (one key for models from many companies) | `pip install openai` | `OPENROUTER_API_KEY` |
| `gemini`, `deepseek`, `mistral`, `xai`, `groq`, `together` | `pip install openai` | `GEMINI_API_KEY`, `DEEPSEEK_API_KEY`, `MISTRAL_API_KEY`, `XAI_API_KEY`, `GROQ_API_KEY`, `TOGETHER_API_KEY` |
| `ollama`, `lmstudio` (a model on your own computer) | `pip install openai` and the local server running | none |
| `openai-compatible` (any other service with an OpenAI-compatible address) | `pip install openai`; `base_url` and `key_env` in the partner | the variable named in `key_env` |

The addresses of the named providers are built in (`PROVIDERS` in `tools/models.py`); a partner's own `base_url` or `key_env` replaces them if a provider changes its address.

Use the model name exactly as the provider lists it. Model names live only in your settings, so a new model from any company needs no new version of the studio: change the name in `partners:` and run `python tools/models.py test`. OpenRouter also offers names that always point to the newest model of a family (for example `~openai/gpt-luna-latest`); they save the update, but results can change when the model behind them changes, so each saved reply records the model that actually answered. For Claude, `fable`, `opus`, `sonnet` and `haiku` stand for the current models; when a new Claude version comes out before the studio is updated, point the short name to it in your settings with `claude_ids: {"opus": "<new model id>"}` under `models:`, or give the full model id.

```
python tools/models.py ask --role ideation --prompt-file brief.md
python tools/models.py ask --role supervisor --prompt-file brief.md --file models/x/model-spec.md --file models/x/results.md
python tools/models.py ask --role supervisor --prompt "Reply OK" --dry-run
```

Each reply is saved in `production/model-team/`, with the provider, the model, the effort, the tokens used and fingerprints of the files sent.

## Several partners working together

Any number of partners, from different providers and each with its own key, can work on the same task. Name each one under `partners:` with a provider, a model and a role; several may share a role, for example three supervisors from three companies:

```yaml
models:
  external_models_allowed: true
  max_parallel: 5
  partners: {"luna": {"provider": "openrouter", "model": "openai/gpt-6-luna", "role": "supervisor"}, "carbon": {"provider": "gemini", "model": "<Gemini model name>", "role": "supervisor"}, "hydrogen": {"provider": "openrouter", "model": "google/gemini-4-hydrogen", "role": "worker"}, "deep": {"provider": "deepseek", "model": "<DeepSeek model name>", "role": "reviewer"}, "local": {"provider": "ollama", "model": "<local model>", "role": "ideation"}}
```

The `partners` line must stay on one line. Then:

```
python tools/models.py partners
python tools/models.py test
python tools/models.py panel --to supervisor --prompt-file brief.md --file draft.md
python tools/models.py panel --to all --prompt-file brief.md
python tools/models.py chain --steps hydrogen,luna,deep --prompt-file brief.md
```

- `partners` lists each partner, its role, provider and model, and whether its key is set (never the key itself).
- `test` sends a short connection test to each partner and shows its answer or its error.
- `panel` sends the same request to several partners at once (by name, by role, or `all`), each answering in its own role. One failure (no credit, an unknown model) does not stop the others. All replies are saved side by side in `<time>-panel.md`, with each partner's verdict and tokens, and a count of the supervisors' verdicts. A majority is not proof: check every point that claims an error.
- `chain` runs partners one after another; each reads the task and every earlier reply. For example a cheap worker drafts, a strong supervisor reviews, a reviewer from a third company reads both. It stops at the first failure and saves the whole exchange in `<time>-chain.md`.

The `roles` setting still works: it gives one model to each role, and `ask --role supervisor` uses it. `ask --role <name>` also accepts a partner's name. The worker answers every point, fixing it or showing with evidence why it is wrong; a supervisor's verdict is a second opinion, not proof.

## Safeguards

- Nothing is sent until `external_models_allowed: true` is set in `studio-config.local.yaml`. Only the user sets it, once the data policy allows sending the work to that provider.
- Files under `data/restricted`, `data/raw` and `data/processed`, secret files and `studio-config.local.yaml` are never sent; only `data/external` data may go out. Large files are refused (`max_file_kb`, 400 KB by default); send an extract or a summary.
- API keys stay in environment variables and are never written to a file.
- `--dry-run` shows what would be sent, and to whom, without sending it.
- `production/model-team/` is not tracked by git.

## Two sessions

1. The worker session writes `production/model-team/handoff/<task>-draft-<n>.md` and `<task>-request-<n>.md` (what to check).
2. The user opens a second coding agent (for example Codex) in the same folder and asks it to read the request and the draft and write `<task>-review-<n>.md`, starting with `VERDICT: ACCEPT` or `VERDICT: REVISE`.
3. The worker reads the review, answers each point and writes the next draft, until the verdict is ACCEPT or the user stops.
