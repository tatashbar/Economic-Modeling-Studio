---
paths:
  - "opl/**"
---
# Rules: Claims and status (Open Problems Lab)

- Every claimed result answers four questions, each explicitly: (1) does the exact statement match the intended problem; (2) does the proof or certificate check, and by what; (3) is it new (never answered "yes": a failed search does not establish novelty; write "not found in a bounded search" and name what was searched and what was not); (4) has it had independent review, and by whom
- Status uses the fixed words in `studio-config.yaml` (`research.status_words`), for example "machine-checked in Lean 4", "certified by exact rational arithmetic and re-verified by an independently written program", "checked by independent AI-assisted readings", "computed, solver answers, no independent certificate"; different statuses are never merged into one
- Every computational claim states its domain: a finite grid searched, existence for all inputs at fixed sizes, and a theorem for all sizes are three different achievements
- Claims are labelled theorem, computation, sketch or conjecture, and kept in `claims.json` (`tools/claims.py`); "What is not established" is kept current
- Progress is reported as evidence milestones, never as percentages: has the method reproduced a known result; is there an exact candidate or only a numerical estimate; is the obstacle a lemma, an implementation issue or a missing idea; can a separate checker verify the output; what useful result remains if the main target fails
- A priority sweep (`tools/sweep.py`) is run before work starts and repeated before any claim; an empty search counts only after the target has been confirmed and a canary query has hit
- Other people's work is cited with its author, version and date; public activity of others is context in one line, not an argument
- Finders do not certify or referee their own results
