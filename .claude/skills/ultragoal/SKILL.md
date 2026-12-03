---
name: ultragoal
description: >
  Run a large, multi-session goal (e.g. shipping a whole side product) through the full V-model
  closed loop, one phase at a time, with cross-session state and a final
  north-star acceptance gate. Ultragoals never downgrade the lane: every
  phase runs CP-1→CP-6 with adversarial verification. Opt-in: invoke with
  /ultragoal or by calling something a long-running goal. Ordinary work does not
  run this.
roles: [all]
integrations: []
---

# Ultragoal — the closed loop for goals too big to ship in one run

An **ultragoal** is the term for a north-star that spans many sessions: fork the repos, combine the strong parts, ship one product. A `/closed-loop` run is one task through the loop. An ultragoal is a *chain of phases*, each of which is its own full closed-loop run, tracked so any cold session can resume.

**Core rule (from dwarves-kit, adopted fully): the worker never grades its own homework, and wrongness compounds across sessions — so verify every phase, not just the end.**

## When to use

- `/ultragoal <name>` — resume or advance an existing ultragoal
- `/ultragoal new "<north-star>"` — charter a new one
- `/ultragoal status`: report all ultragoals from the registry. If the registry does not exist yet, report that no ultragoals are registered. Do not create a file
- Trigger phrases: "make this an ultragoal", "this is a long-running goal", "combine these into one product over time"

Do **not** use for single-run work (that is `/closed-loop`), and do not start one on a request that never asked for one. Rule of thumb: if it needs a phase decomposition and won't finish today, it is an ultragoal.

## Files (one goal = one folder)

| File | Role |
|---|---|
| `04-projects/harness/ultragoals.md` | Mutable user registry. Created on the first `/ultragoal new`; never overwrite an existing registry |
| `04-projects/<goal>/spec.md` | Contract: north-star + `AC-n` acceptance criteria + phases `P0…Pn` + traceability matrix |
| `04-projects/<goal>/STATUS.md` | Living ledger: phase state, current phase, open `AC-n`, next action (resume from here) |
| `04-projects/<goal>/evidence/P<n>/` | Per-phase evidence bundle (ledger.md + CP-* files) |

Code, if any, lives outside the vault (e.g. `~/code/<goal>/`) — the spec/status/evidence stay in the vault.

## Registry bootstrap contract

The registry is user state, not a framework file. Do not add it to `cog-update.sh` `FRAMEWORK_FILES` and never replace an existing copy.

- **`/ultragoal status`:** if `04-projects/harness/ultragoals.md` is absent, return `No registered ultragoals.` and stop. This command stays read-only.
- **`/ultragoal new`:** before the first registry write, create `04-projects/harness/` if needed. If the registry is absent, create it exactly once with this starter shape, then append the new goal row. If it exists, preserve all existing rows.

```markdown
# Ultragoal Registry

| Goal | Overall status | Current phase | Updated | Goal folder |
|---|---|---|---|---|
```

Registry rows point to each goal's `STATUS.md`; `STATUS.md` remains the detailed source of truth.

## Phase 0 — Charter (`/ultragoal new`)

1. Interview the user for the **north-star** in one sentence (what "done" looks like).
2. Set the **reference bar**: one real, inspectable example of what great looks like for this goal. The `AC-n` criteria define *correct*. The bar defines *good*. A critic must be able to compare the artifact with the bar side by side. Examples: screenshots of an app to match, an exemplar site or report in the same category, a test suite or a latency target for backend work. "Make it amazing" is not a bar. If the user does not know the right bar, finding one is part of P0: research candidates and propose two or three for the user to pick. The idea comes from the [Gauntlet Loop](https://somethingbig.ai/gauntlet-loop).
3. Write `04-projects/<goal>/spec.md` from `../closed-loop/references/spec-template.md`:
   - North-star statement
   - **Reference bar**: what it is, where the exemplar lives, and which phases it gates
   - Falsifiable `AC-n` acceptance criteria (these define done for the *whole* goal)
   - Phase decomposition `P0…Pn` — each phase is a shippable increment mapped to a subset of `AC-n`
   - Traceability matrix (`AC-n` ↔ phase ↔ status)
4. Apply the Registry bootstrap contract above. Create `STATUS.md` (see template below), then append one registry row for the new goal without changing unrelated rows.

Record: `bash .claude/lib/checkpoint.sh record 04-projects/<goal>/evidence/P0 CP-1 PASS "N criteria, M phases"`

## The phase loop (every phase, no lane downgrade)

Each phase runs the **full** closed loop. Do not shortcut with `tiny`. Ultragoals are `full` lane by construction.

```
select next phase from STATUS.md
        │
        ▼
CP-2 PLAN     tasks for this phase ↔ AC-n   → evidence/P<n>/CP-2-plan.md
        │
        ▼
CP-3 BUILD    worker implements (traced to AC-n); returns paths only
        │
        ▼ (optional: high-variance, cheap, non-mutating artifact)
SELECT        fan out N candidates, pivot tournament, winner (/best-of-n)
        │
        ▼ (only if the phase is bar-gated: see Gauntlet rounds)
GAUNTLET      builder and fresh critic against the reference bar, largest gap per round
        │
        ▼
CP-3v VERIFY  task-verifier (fresh context, read-only) → evidence rows per AC-n
        │       ├── FAIL:fixable → fix-agent (max 2) → re-verify
        │       └── FAIL:escalate → stop, escalate to the user
        ▼
CP-4 INTEGRATE  integration-verifier → does this phase wire correctly with prior phases?
        │        (always run for ultragoals — cross-phase regression is the main risk)
        ▼
CP-5 ACCEPT   observe the artifact (curl / screenshot / re-fetch), not the tool return
        │       EVIDENCE AC-n | CP-5 | PASS | <observation> | <artifact>
        ▼
CP-6 SHIP     external mutation? → Review Gate: you approve. Internal? → auto.
        │
        ▼
update STATUS.md (phase → done, advance current phase, log open AC-n)
        │
        ▼
CP-7 RETRO    /retro 04-projects/<goal>/evidence/P<n>  → harvest + STATUS
```

Merge every verifier's `EVIDENCE` rows into `evidence/P<n>/ledger.md`.

## Gauntlet rounds (quality iteration, bar-gated phases only)

The verify steps catch wrong output. Nothing in them pushes an adequate artifact toward a good one. A phase that the spec marks **bar-gated** (UI, reports, content, anywhere quality is the point) adds gauntlet rounds between CP-3 and CP-3v. The method follows the [Gauntlet Loop](https://somethingbig.ai/gauntlet-loop).

```
round:
  1. A builder makes or improves the artifact.
  2. A fresh-context critic (a read-only subagent that gets the artifact path
     and the reference bar, never the builder's summary) inspects the ACTUAL
     artifact next to the bar: pixels, rendered output, test results.
  3. The critic returns BAR-PARITY, or the SINGLE largest remaining gap.
  4. A gap goes back to the builder, and the next round starts.
```

**Stop condition.** The loop ends on bar parity (or a critic verdict that the remaining gaps are taste, not quality), or when the user calls the phase ready. A builder saying "good enough" does not end it. When rounds go flat, change the angle (a new critic lens, a different facet split, a different builder approach) and record the flat streak in `STATUS.md` so the user can call it.

Rules for the rounds:

- **One gap per round.** The critic names the largest gap, not a list. Fixing the biggest gap first is the mechanism.
- **Facets.** When a phase has independent facets (for example layout, typography, and motion), run one builder and critic loop per facet, within the delegation cap in `CLAUDE.md`.
- **Smoothing pass.** After facet loops, `integration-verifier` reads the whole artifact for seams between facets. Its findings go to one worker that fixes cohesion only. No redesign.
- **Evidence.** Each round writes its screenshot and critic verdict to `evidence/P<n>/gauntlet/round-<k>/`. The last verdict becomes an `EVIDENCE` row in the ledger, and `report.html` shows the progression.
- **Correctness is a separate track.** A wrong result found mid-gauntlet goes to `fix-agent` through CP-3v with its two-attempt wall.
- **Selection comes first.** `/best-of-n` picks the round 0 artifact, and the gauntlet then improves it. Skip selection when the artifact is expensive to regenerate or changes external state.

## The two acceptance gates

1. **Per-phase (CP-5):** every `AC-n` this phase claims has a PASS row before the phase is marked done.
2. **North-star (final):** before the ultragoal is declared complete, spawn a fresh-context verifier whose only job is to check the spec matrix — **every** `AC-n` across all phases has ≥1 PASS evidence row. Any `AC-n` without one is a gap, not a ship. This is the ultragoal-level analogue of CP-5.

```
North-star acceptance:
  read spec.md matrix (all AC-n)
  read every evidence/P*/ledger.md
  for each AC-n: assert ≥1 PASS row exists, artifact re-observed
  any miss → list open AC-n, STATUS stays "in progress", do NOT declare done
```

## The HTML report (regenerate at every phase gate + final)

Every ultragoal carries a single self-contained HTML report that **covers everything**: north-star, live status, all phases, the full `AC-n` traceability table with pass/open/fail, evidence rows per phase, and the open-items / next-action block.

- **Renderer:** build structured JSON using the Safe report data contract in `closed-loop`, then run `python3 scripts/render-harness-report.py --data <report-data.json> --output 04-projects/<goal>/report.html`. The renderer uses `.claude/skills/closed-loop/references/report-template.html` by default.
- **No manual token substitution:** never copy a template and paste raw project/evidence text into HTML. The renderer HTML-escapes every text field and derives CSS classes from fixed mappings.
- **Media:** screenshots may be supplied only as validated base64 `data:image/png`, `jpeg`, `webp`, or `gif` entries in the structured `media` list. Arbitrary HTML and non-image data URIs are rejected.
- **Deliverable path:** `04-projects/<goal>/report.html`. One file, overwritten each phase so it reflects current truth.
- **When:** regenerate at each phase gate (CP-6) and again at final north-star acceptance. The final report must show every `AC-n` with a PASS row. If any status is open, the goal is not done.
- **Self-contained only:** inline permitted image data so the report also works when published as an Artifact. Before publishing as an Artifact, load the `artifact-design` skill.
- **Surface it:** `SendUserFile 04-projects/<goal>/report.html` (display: render) so the user can open it, or publish via `Artifact` for a shareable link.

## STATUS.md template

```markdown
# <Goal> — status ledger

North-star: <one sentence>
Reference bar: <the exemplar and the phases it gates, or "none (no bar-gated phases)">
Spec: 04-projects/<goal>/spec.md · Registry: 04-projects/harness/ultragoals.md
Current phase: P<n> · Overall: <not-started|in-progress|blocked|done>

## Phases
| Phase | AC covered | State | Evidence | Notes |
|---|---|---|---|---|
| P0 | AC-1,AC-2 | done | evidence/P0/ | <one line> |
| P1 | AC-3 | in-progress | evidence/P1/ | <what's left> |

## Open AC-n (no PASS row yet)
- AC-3 — <why still open>

## Next action (resume cold from here)
<the single next concrete step + any user-gated decision waiting>
```

## Resuming cold (most common entry)

`/ultragoal <name>` with no other context:
1. Read `04-projects/<goal>/STATUS.md` → "Next action" and "Open AC-n".
2. Read the spec's phase for the current phase only (progressive disclosure).
3. Run the phase loop for the current phase.
4. Never re-do a phase already marked `done` unless integration verify caught a regression.

## Rules

- **Never downgrade the lane.** Even a one-line phase inside an ultragoal runs CP-3v + CP-4. The point is compounding correctness.
- **Bar-gated phases run gauntlet rounds.** The critic compares the actual artifact with the reference bar and names one gap per round. The loop ends on bar parity or when the user calls the phase ready. Quality iteration (gauntlet rounds) and correctness fixing (the two-attempt `fix-agent` wall) are separate tracks.
- **UI/UX phases verify visually.** If a phase touches a UI/UX flow, capture screenshots of each state with whatever browser tooling the environment has, read the image, fix any visual defect, and re-capture. Do not accept a DOM check. Media lands in `evidence/P<n>/` and feeds `report.html`. See CLAUDE.md → Visual Verification.
- **Fresh-context verifiers.** `task-verifier`, `integration-verifier`, north-star verifier get paths only — never paste worker output in (CLAUDE.md fresh-context isolation).
- **Read-only verifiers.** They cannot edit files or mutate external state.
- **Gate all external.** Any publish / deploy / push waits at CP-6 for the user (Review Gate = your approval).
- **One STATUS.md is the source of truth** for where the goal stands. Update it at the end of every phase or it drifts.
- Model routing per CLAUDE.md: Sonnet workers build/collect/verify; Opus lead reasons, decomposes, synthesizes.

## Escalation template

```
ULTRAGOAL ESCALATED — <goal> / P<n>
Last CP: <CP-id> | Open AC: <list without PASS rows>
Evidence: 04-projects/<goal>/evidence/P<n>/
Decision needed: <one question>
```

## Registered ultragoals

Live list: `04-projects/harness/ultragoals.md`. Each ultragoal gets its own `04-projects/<goal>/` folder holding `spec.md`, `STATUS.md`, `evidence/`, and `report.html`.
