# Design: Orchestration Session Pipeline

**Date:** 2026-08-05
**Status:** Approved
**Author:** citytexi

## Summary

A harness change, not a Compose Multiplatform skill. It adds an entry point —
`start-orchestration-session` — that takes one approved design spec and drives
the rest of this repository's skill-authoring workflow across multiple agents
running in parallel git worktrees, coordinated by Orca orchestration.

Three artifacts ship:

| File | Role |
|---|---|
| `.claude/skills/start-orchestration-session/SKILL.md` | New. The pipeline entry point. |
| `.claude/skills/start-default-session/SKILL.md` | The existing `start-session` directory, renamed. Body unchanged. |
| `scripts/check_skill.py` | New. Deterministic structural checker for a skill folder. |

Plus two edits to `CLAUDE.md`: routing between the two entry points, and a
revision of the "acceptance checks are greps" convention.

`README.md` is untouched. Its Skills table lists Compose Multiplatform skills;
this work is harness tooling.

The design is adapted from a pipeline built for an Android repository
(`team-yg-pesonal-agent`, spec `2026-08-05-orchestration-session-pipeline.md`).
The topology carries over. The verification layer does not: that pipeline gates
on Gradle `RED`/`GREEN` test logs, and this repository's deliverable is Markdown,
which neither compiles nor runs.

## Why this repository needs it

`CLAUDE.md` already records the finding this pipeline is built on:

> one subagent for the whole plan (fast), or `superpowers:subagent-driven-development`
> — fresh implementer per task plus a reviewer after each and a whole-branch final
> review. **This route caught real defects** the single-agent route did not, and is
> preferred for accuracy-critical content.

The reviewed route is better and slower. Every reference file is written, then
reviewed, then the next one starts, all in one session's context. Reference files
are independent by construction — `references/koin.md` does not depend on
`references/metro.md` — so the serialization buys nothing.

The pipeline keeps the reviewer-per-task structure and removes the serialization.

## Scope

**In scope:** pipeline topology, per-worker contracts, the evidence gate, gate and
escalation policy, model tiering, the structural checker, and the two skill files.

**Out of scope:** the skills the pipeline will later produce; brainstorming and
spec authoring, which stay a human conversation (see below); any change to the
six shipped skills.

## Confirmed preconditions (measured 2026-08-05)

| Item | Result |
|---|---|
| Orca runtime | 1.4.164, `orchestration.contract.v1` present, state `ready` |
| This repository | Registered as an Orca repo, one worktree on `main` |
| Repo name collision | `compose-multiplatform-skills` is registered at **two** paths — `work_station/github/…` and `work_station/personal/…`. `--repo name:` is ambiguous; use `--repo path:<path>` |
| Installed agent CLIs | `claude` only. No codex, gemini, opencode, droid, grok, cursor |
| Verified CLI surface | `worktree create --repo/--base-branch`, `terminal create --worktree/--command`, `orchestration task-create --deps`, `worker-start --terminal/--retry-of`, `gate-create --options`, `check --wait --types --ack` all exist |
| `.claude/skills/` | `start-session` only |

One agent vendor means **reviewer independence by vendor is impossible**. The
design splits by model tier alone and states the residual risk rather than
pretending it is covered.

## Where automation starts

Automation begins **after the design spec is approved**. Brainstorming and spec
authoring stay a human conversation.

This is not a cost decision. `CLAUDE.md` calls brainstorming "the design gate"
and forbids skipping it, and each skill in this library commits to a stance —
MVI over MVVM, Koin over Hilt, Ktor over Retrofit. Those are editorial positions
about what the library teaches, not derivations from the source material. An
agent that picks them unsupervised has taken a decision that belongs to the person
who owns the library.

Everything downstream of the approved spec is mechanical enough to delegate:
planning is constrained by the spec, and writing is constrained by the plan.

## Topology

```
main checkout (this session)  — branch <skill>-skill, the only point that talks to the human
   │  brainstorming, spec, and the spec/plan commits live here
   │
   ├─ W1 planner        (--worktree current)  writes docs/superpowers/plans/
   ├─ W2 plan-reviewer  (--worktree current)  independent review of the plan
   │        ↓ G1 human approval
   │
   ├─ wt-router   branch <skill>-skill-router      writes SKILL.md        ← runs first
   │        ↓ task-create --deps
   ├─ wt-ref-a    branch <skill>-skill-ref-a   ┐
   ├─ wt-ref-b    branch <skill>-skill-ref-b   ├ parallel, each with its own file reviewer
   ├─ wt-ref-c    branch <skill>-skill-ref-c   ┘
   │
   └─ wt-integrate branch <skill>-skill-integrate
          merge all → repo-wide checks → final reviewer → fixes
             ↓
      coordinator merges --no-ff into <skill>-skill → G2 → push + gh pr create
```

### Why the document workers get no worktree

W1 and W2 write to `docs/` in this same repository. There is no cross-repository
write and no build to isolate, so they run with `--worktree current` — a terminal
in the coordinator's checkout, nothing more. Files do not collide because the
planner writes one plan file and the reviewer writes none.

### Branch naming

No slashes. `<skill>-skill` and `<skill>-skill/router` cannot coexist in git —
`refs/heads/x` and `refs/heads/x/y` are mutually exclusive. Every child branch
uses dashes: `<skill>-skill-router`, `<skill>-skill-ref-<topic>`,
`<skill>-skill-integrate`.

### Why integration needs its own branch

The PR branch is `<skill>-skill`, per this repository's convention. That branch is
checked out in the coordinator's main checkout, and git will not let a second
worktree check out the same branch. So the integrator works on
`<skill>-skill-integrate` and the coordinator pulls it in with `git merge --no-ff`
at the end.

## Worker ordering: router first

`SKILL.md` is written before the reference files, and the reference tasks declare
it as a dependency:

```bash
ROUTER=$(orca orchestration task-create --spec "<router spec>" --json | jq -r '.result.task.id')
orca orchestration task-create --spec "<ref-a spec>" --deps "[\"$ROUTER\"]" --json
```

The router is the contract. It fixes each reference file's responsibility and the
inline pointer that sends a reader there, and the parallel workers read it as
input. Without that, three workers write from the plan alone and overlap.

**The dependency alone does not deliver it.** `--deps` sequences the tasks; it
does not put the router's commit where a reference worker can read it. After the
router passes the evidence gate the coordinator fast-forwards `<skill>-skill` to
the router branch, and only then creates the reference worktrees from it. A
reference worktree cut before that carries no `SKILL.md`, and the ordering becomes
decorative.

**This inverts the one precedent in this repository.** `compose-dependencies`
committed its four reference files first and `SKILL.md` last
(`5164585 docs(compose-dependencies): add SKILL.md router`). Writing the router
first means its pointers describe content that does not exist yet, and only the
final reviewer can catch a pointer that ends up not matching what was written.

Accepted with a measurement: count the pointer/content mismatches the final
reviewer reports on the first run. If there are more than a couple, invert back to
references-first and let the router be written last from finished material.

## Worker contract

Every implementation worker — router and reference alike — receives the same
contract, with one file each.

**Input**

- absolute path to the plan document
- the one file it owns
- that file's responsibility, quoted from the plan
- the acceptance checks the plan specified for that file
- the upstream source path, `/tmp/compose_skill_check/references/<file>.md`
  (re-cloned by the coordinator at pipeline start; `CLAUDE.md` warns not to assume
  it still exists)
- the branch it must be on, `<skill>-skill-<worker>`
- **for a reference worker only:** the finished `SKILL.md`. Without it the
  router-first ordering buys nothing — the worker writes from the plan alone,
  which is the outcome the ordering exists to prevent.

**Branches are created by the worker, not inferred.** `orca worktree create` takes
`--name` and `--base-branch`; whether the branch it produces is named after the
worktree is a runtime detail this design does not rely on. Each worker's first
step is `git switch -c <skill>-skill-<worker>` (or confirming it is already
there), and its report names the branch. The integrator merges the names it was
handed, never names it guessed.

**Prohibited**

- editing any file outside its assignment — escalate instead
- the word `verbatim` in any instruction about code. Task specs say *"adapt from
  the source, verify each API against the official docs, correct what is wrong"*.
  `CLAUDE.md` records that a `verbatim` instruction turned every reviewer catch
  into a plan conflict needing a ruling, three times in one skill. `verbatim` is
  reserved for tables and prose.

**Report — all three or the task is rejected**

1. The acceptance checks from the plan, run, with **the command and its raw
   output**. Not a summary.
2. For every library fact written: a **source URL and the date checked**. Version
   pins carry a `// verify latest` comment.
3. The entries in `CLAUDE.md`'s "Corrections to the upstream source" that apply to
   this file, and **how each was handled**. If none apply, say so explicitly.

Plus the branch name, which the integrator consumes.

Item 3 is specific to this repository. The upstream material contains defects that
do not compile on Compose Multiplatform targets: `Dispatchers.IO` claimed for all
targets when it is JVM and Native only, `markAsRefreshTokenRequest()` called
outside the request builder where it does not compile, `java.nio.channels.UnresolvedAddressException`
matched in `commonMain` where it breaks the iOS/JS/Wasm build. Any worker reading
upstream can reintroduce them. Requiring the author to declare the handling first —
rather than leaving it to the reviewer — puts the burden on the agent that has the
source open.

## The evidence gate

The Android pipeline this is adapted from gates on a `RED` log and a `GREEN` log:
two Gradle runs whose outputs are the only externally checkable proof that the
test was written before the implementation.

Markdown has no equivalent. A grep can pass against a file that is structurally
correct and factually wrong. So the gate splits in two:

| Layer | Mechanism | Judges |
|---|---|---|
| Structure | `scripts/check_skill.py` | Deterministic. Exit code decides. |
| Content | plan-specified greps with expected counts, plus the three report items | The reviewer, against the plan |

Neither layer alone is sufficient, and the design does not claim otherwise. The
structural checker cannot read; the reviewer shares a model family with the author.

Two boundaries keep the gate honest:

**File scope is checked, not claimed.** The coordinator runs
`git diff --name-only <skill>-skill..<child branch>` and compares the result with
the plan's assignment. `--files-modified` is the worker's claim; the diff is the
evidence. A worker that edits a neighbour's file and omits it from its report
would otherwise pass cleanly.

**`check_skill.py` runs at integration, never per file.** On the router branch the
reference files do not exist yet, so every inline pointer fails link resolution;
on a reference branch `SKILL.md` does not exist at all. Either way the worker
would be handed a failure it has no power to fix. The plan must not name the
checker in a per-file acceptance check.

## `scripts/check_skill.py`

Standard library only. Repository root resolved as
`Path(__file__).resolve().parents[1]`.

```
python3 scripts/check_skill.py <skill-name>   # one skill
python3 scripts/check_skill.py --all          # every skill, plus repo-level consistency
```

One line per check, `PASS` or `FAIL`, exit 1 if any check fails.

| # | Check | Scope |
|---|---|---|
| 1 | frontmatter `name:` equals the directory name | skill |
| 2 | `description:` starts with `Use when` | skill |
| 3 | `<HARD-GATE>`, `## Checklist`, `## Core Rules`, `## Red Flags — STOP` occur exactly once each | skill |
| 4 | `Quick Routing` occurs zero times | skill |
| 5 | every `.md` link resolves to an existing file inside the same skill directory | skill |
| 6 | no `TBD`, `TODO`, `FIXME`, or "similar to the above" | skill |
| 7 | the skill appears in the README Skills table and not in the Roadmap | repo |
| 8 | the skill appears in the `start-default-session` Coverage table | repo |

Check 3 is why this is a script. The obvious one-liner —

```bash
grep -c 'HARD-GATE\|## Checklist\|Red Flags — STOP' skills/<skill>/SKILL.md
```

— counts lines matching *any* of the three and cannot tell "one of each" from
"three of one". Inline greps fail this way quietly.

Check 5 is the other reason. The convention in `CLAUDE.md` requires listing each
skill's in-skill filenames by hand inside the grep, which goes stale the moment a
reference file is added. A script reads the directory.

Checks 7 and 8 are the two that were actually missed before. The
`start-default-session` skill says of its own Coverage table: *"Update this table
in the same commit that adds a skill, or step 3's audit starts lying."*

### Deliberately excluded: banned-term counts

`mvvm` and `hilt` are not repository-wide banned strings.
`skills/compose-navigation/references/di-modularization.md` says "Hilt is
Android-only and is out of scope for this library" on purpose. The expected count
differs per file, so no script can judge it. That stays where it works: the plan
names the expected count per file, the worker pastes the grep output, the reviewer
compares. Structure is judged by the script; content expectations are judged
against the plan.

### How the checker is verified

The test corpus is the six merged skills. `--all` must report `PASS` for every one
of them. A `FAIL` means either the checker is wrong or it found a real defect in
shipped work, and both are worth knowing before the pipeline depends on it.

## Reviewers

**Per-file reviewer** — a second terminal in the same worktree as the author. No
write access; returns findings only. Checks that the author's three report items
actually hold, the plan's banned-term expectations, in-skill link resolution, and
placeholders. Style notes are prohibited.

Its findings go back to the author's dispatch; the author fixes and re-reports,
and the reviewer runs again. Cap 2, then escalation — the same loop the plan
review and the final review use. A review whose findings have no return path is
an observation, not a gate.

**Final reviewer** — Opus, in `wt-integrate`, after the merge and the repo-wide
checks. No write access. Sees what no per-file reviewer can:

- whether each `SKILL.md` inline pointer matches what the reference file actually
  says — the one structural risk the router-first ordering creates, and its only
  detection point
- duplicated material across reference files, since the parallel authors could not
  see each other
- stance violations, against the per-skill stance table in `CLAUDE.md`
- changes outside the plan's file assignments

Findings go back to the integrator, who fixes them. The reviewer does not edit,
because a worker that reviews its own fix approves it.

Rejection loops cap at 2. The third is an escalation: author and reviewer have
failed to converge and will not converge on their own.

## Integration

The integrator merges the router branch first, then the reference branches.

**A merge conflict is an immediate escalation, not something to resolve.** One
worker owned each file; a conflict means the plan's file split was wrong. Patching
it in the integrator destroys the only signal that says so.

After the merge: `python3 scripts/check_skill.py --all`, plus the README Skills
table entry, Roadmap removal, and Coverage table update — checks 7 and 8 fail
until those edits exist, so the integrator makes them.

## Final delivery

The coordinator merges `<skill>-skill-integrate` into `<skill>-skill` with
`--no-ff`, then reports at G2:

- files changed
- `check_skill.py --all` output
- final review findings and their disposition — resolved, deferred, or disputed
- spec and plan paths
- child branch names

`git push`, `gh pr create`, and `gh pr merge --merge --delete-branch` happen only
after human approval, as `CLAUDE.md` requires.

**Child worktrees are kept after the report.** The human may want the intermediate
history, and a follow-up request continues from there. They are archived only when
the human asks.

## Model tiering

One vendor, so tiers are the only axis. Three principles govern; the table is
derived from them.

1. **Failure cost rises upstream.** A wrong plan discards every parallel worker
   downstream. A wrong reference file re-runs one worker.
2. **Lower the tier where judgment is constrained — but only where a check can
   catch the failure.** This repository qualifies that: `check_skill.py` sees
   structure, not truth. A file whose subject matter has known upstream defects
   does not get a lower tier just because it is structurally simple.
3. **A reviewer is never below the author's tier.** A lower tier does not reject
   a higher tier's work.

| Worker | Balanced (default) | Quality | Economy |
|---|---|---|---|
| Coordinator | Opus | Opus | Opus |
| W1 planner | Opus | Opus | Opus |
| W2 plan-reviewer | Opus | Opus | Opus |
| wt-router (`SKILL.md`) | Opus | Opus | Sonnet |
| Reference worker | per the plan's `model:` field | Opus | Sonnet |
| Per-file reviewer | same tier as its author | Opus | same tier as its author |
| Integrator | Sonnet | Sonnet | Sonnet |
| Final reviewer | Opus | Opus | Opus |

The final reviewer is Opus in every profile. What it misses reaches the human
unfiltered.

The planner assigns `model:` per reference file with a one-line justification:

- **Opus** — subject matter on the upstream corrections list (coroutine
  dispatchers, Ktor auth, per-target API availability), many code examples, or
  target-specific branching
- **Sonnet** — tables and procedures, nothing on the corrections list

**Retries go up one tier.** The same model with the same prompt returns the same
answer.

## Gates

| Gate | When | Skippable |
|---|---|---|
| G0 | Spec approval | No. The brainstorming skill enforces it and `CLAUDE.md` calls it the design gate |
| G1 | After the plan passes review | Yes, in `auto` mode |
| G2 | Final report, and approval to push and open the PR | No |

On `proceed` the coordinator commits the plan document — `CLAUDE.md` requires a
committed plan, and no worker commits it. Leaving it uncommitted would surface as
a dirty tree in the G2 report and keep the plan out of the pull request.

Gates are created with `gate-create` and awaited with `check --wait`. A timeout is
not a failure — the human has not looked yet. The coordinator keeps waiting and
does not kill workers.

## Escalation

| Condition | Action |
|---|---|
| Any of the three report items missing | Reject; require re-report on the same dispatch |
| `check_skill.py` reports FAIL | Reject; return the output verbatim |
| A file outside the assignment was modified | Reject |
| Third rejection in a review loop | Call the human |
| Merge conflict | Call the human immediately — the plan's file split was wrong |
| Worker failed and is being retried | One retry, one tier up |
| Same task failed three times | Orca circuit-breaks the task; report and stop |
| `worker-start` failed | Read the receipt's `stage` and `effects`, retry once with `--retry-of`. Never loop |

## Skill file layout

`start-orchestration-session/SKILL.md` sections:

```
0. Preconditions      Orca runtime, orchestration capability, repo selector, clean main
1. Intake             target domain, profile, auto mode, branch name
2. Run creation       run-create, workspace card
3. Planning           W1 → W2 → G1
4. Implementation     wt-router first, references in parallel via --deps, per-file reviewers, the evidence gate
5. Integration        merge, check_skill.py --all, final reviewer, fixes
6. Delivery           merge --no-ff, G2, push and PR
7. Escalation
```

`start-session` becomes `start-default-session` by `git mv`, with the frontmatter
`name` and `description` updated. **The body does not change** — its Coverage table
is the audit trail for what upstream material has been consumed, and rewriting it
here would break the one thing it exists to do.

### Absolute paths

No local absolute path goes into a skill file. Such a path is true of one machine
and one clone, and a skill document is read on others — it would send a worker to
a directory that does not exist there. The upstream clone path
`/tmp/compose_skill_check` is already documented in `CLAUDE.md` and stays. The
repository's own path is read at runtime from `orca worktree list --json`.

(Earlier revisions of this spec justified the rule by calling the repository
public. It is not — the remote is `citytexi/compose-multiplatform-skills-private`.
The rule stands on portability, which is what it was always doing.)

## `CLAUDE.md` changes

1. Two entry points in the workflow section: `start-default-session` for
   onboarding, `start-orchestration-session` for the pipeline.
2. "Acceptance checks are greps" becomes: structure is judged by
   `scripts/check_skill.py`, content expectations by plan-specified greps with
   expected counts. The existing grep examples stay as the content layer.

## Open risks

**The router-first inversion.** Stated above with its measurement. The precedent in
this repository runs the other way, and only the final reviewer sees the failure
mode.

**No reviewer independence.** One agent vendor. The same model family shares blind
spots, so there is a class of error this pipeline systematically will not catch.
Author self-declaration of upstream corrections is a partial mitigation, not a fix.

**Per-file parallelism is not always worth it.** A skill with three reference files
may cost more in worktree and coordination overhead than it saves. The planner must
be free to choose a single worker, and must record that choice and its reasoning
in the plan.

**Gradle-style contention has no analogue here, but disk does.** Each worktree is a
full checkout. This repository is small and Markdown-only, so the cost is expected
to be negligible; it is stated so that a future reader does not assume it was
measured. It was not.
