---
name: start-orchestration-session
description: Use when running one approved design spec through the multi-agent pipeline in this repository — planning, parallel per-file authoring, per-file review, integration, and final review across Orca-coordinated worktrees. For plain session onboarding, use start-default-session instead.
---

# start-orchestration-session — the multi-agent skill pipeline

Takes one **approved** design spec and drives the rest of this repository's
authoring workflow: plan → plan review → G1 → `SKILL.md` → reference files in
parallel → per-file review → integration → final review → G2 → PR.

Design of record: `docs/superpowers/specs/2026-08-05-orchestration-session-pipeline-design.md`.
Where this document and that spec disagree, the spec wins. `docs/superpowers/` is
git-ignored and local to the maintainer's clone; if the spec is not there, this
document is the reference.

## When not to use this

- No approved spec yet → `superpowers:brainstorming`. Automation starts *after*
  G0, never before. `docs/claude/new-skill-workflow.md` puts the design gate first on every route, and each
  skill's stance is an editorial decision that belongs to the repository owner.
- Orienting, picking the next domain, explaining the project → `start-default-session`.
- A one-file correction to a shipped skill → just make it. Worktree and
  coordination overhead exceeds the benefit.

## Vocabulary

| Term | Meaning |
|---|---|
| Coordinator | This session, in the main checkout on branch `feature/<skill>-skill`. The only agent that talks to the human. |
| W1 planner | Writes `docs/superpowers/plans/`. Runs with `--worktree current`. |
| W2 plan-reviewer | Independent review of the plan. `--worktree current`. |
| wt-router | Child worktree that writes `SKILL.md`. Runs before every reference worker. |
| wt-ref-\<topic\> | Child worktree that writes one `references/<topic>.md`. |
| wt-integrate | Child worktree that merges, runs repo checks, and holds the final reviewer. |
| G0 / G1 / G2 | Human gates — spec approval / plan approval / final report and PR approval. |
| Profile | Model tiering: `balanced` (default), `quality`, `economy`. |

## 0. Preconditions

Run all of these first. If any fails, report it and do not start the pipeline.

```bash
orca status --json
orca repo list --json
orca worktree list --json
git status --short
command -v jq
```

| Item | Passing condition |
|---|---|
| Runtime | `result.runtime.state == "ready"` |
| Orchestration | `result.runtime.capabilities` contains `orchestration.contract.v1` |
| Repo registered | `repo list` contains this repository's path |
| Working tree | `git status --short` is empty |
| Approved spec | The spec file named at intake exists under `docs/superpowers/specs/` |
| `jq` | `command -v jq` prints a path. Section 4 reads the router's task id out of `task-create --json` with it; without `jq` the `--deps` wiring silently produces an empty id |

**Select the repo by path, never by name.** `compose-multiplatform-skills` is
registered at more than one path, so `--repo name:compose-multiplatform-skills`
is ambiguous. Read this checkout's path from `orca worktree list --json` and use
`--repo path:<that path>`. Never hardcode it in this file — an absolute path is
specific to one machine and one clone, and this document is read on others.

Refresh the upstream clone the reference workers read:

```bash
rm -rf /tmp/compose_skill_check
git clone --depth 1 https://github.com/Meet-Miyani/compose-skill.git /tmp/compose_skill_check
ls -1 /tmp/compose_skill_check/references/*.md | wc -l   # expect 40
```

`CLAUDE.md` warns not to assume this clone survived from a previous session.

## 1. Intake

Collect four things. Where the human gives no answer, use the default and say so.

| Item | Default | Meaning |
|---|---|---|
| Spec path | — | Required. The approved spec under `docs/superpowers/specs/`. |
| Branch | `feature/<skill>-skill` | The PR branch into `develop`, per the git-flow skill. Child branches derive from it. |
| Profile | `balanced` | Model tiering, below. |
| Mode | gated | `auto` skips G1. G0 and G2 are never skipped. |

Create and check out the branch in this checkout before anything else, from the
latest `develop`:

```bash
git switch develop && git pull --ff-only origin develop
git switch -c feature/<skill>-skill
```

### Profiles

| Worker | balanced | quality | economy |
|---|---|---|---|
| Coordinator | Opus | Opus | Opus |
| W1 planner | Opus | Opus | Opus |
| W2 plan-reviewer | Opus | Opus | Opus |
| wt-router (`SKILL.md`) | Opus | Opus | Sonnet |
| Reference worker | the plan's `model:` field | Opus | Sonnet |
| Per-file reviewer | same tier as its author | Opus | same tier as its author |
| Integrator | Sonnet | Sonnet | Sonnet |
| Final reviewer | Opus | Opus | Opus |

Three principles decide anything the table does not cover:

1. **Failure cost rises upstream.** A wrong plan discards every parallel worker
   below it; a wrong reference file re-runs one worker.
2. **Lower the tier where judgment is constrained — but only where a check can
   catch the failure.** `check_skill.py` sees structure, not truth. A file whose
   subject matter appears in `docs/claude/upstream-corrections.md` does not get
   a lower tier for being structurally simple.
3. **A reviewer is never below its author's tier.** Only one agent vendor is
   installed, so tier is the only independence available and it is not spent.

The final reviewer is Opus in every profile. What it misses reaches the human
unfiltered.

Pass the approved spec to workers **by path, unabridged**. Never summarize it —
W1 and W2 must read the same source independently or the review means nothing.

## 2. Create the Run

```bash
orca orchestration run-create --objective "<skill name>: <one-line goal>" --json
```

The Run is the namespace for this one skill and the coordinator's mailbox. It
does not schedule anything — placement and concurrency are decided here.

Mark the start on the workspace card:

```bash
orca worktree set --worktree current \
  --comment "orchestration start: <skill> (profile=<balanced|quality|economy>)" \
  --workspace-status in-progress --json
```

Update the comment at each stage transition, move to `in-review` when the final
reviewer starts, and `completed` at G2. This is **decoration**. The authority on
progress is `orca orchestration task-list --json` and each worker's `worker_done`.

## 3. Planning (W1 → W2 → G1)

Both workers run in this checkout — they write to `docs/` in this same
repository, so there is nothing to isolate.

| Worker | Placement | Model (balanced) | Output |
|---|---|---|---|
| W1 planner | `--worktree current` | Opus | `docs/superpowers/plans/YYYY-MM-DD-<skill>-skill.md` |
| W2 plan-reviewer | `--worktree current` | Opus | findings only, no files |

They run in sequence. The second reads the first's output.

### W1 planner

```bash
orca orchestration task-create --task-title "plan <skill>" --spec "$(cat <<'SPEC'
[role] Write the implementation plan for one skill. You write no skill content.

[read]
- Approved spec: <absolute path to the spec>
- Conventions: CLAUDE.md (hard conventions), docs/claude/skill-anatomy.md,
  docs/claude/stances.md, docs/claude/upstream-corrections.md, and
  docs/claude/new-skill-workflow.md
- An existing plan for shape: docs/superpowers/plans/2026-08-04-compose-dependencies-skill.md
- Upstream material: /tmp/compose_skill_check/references/

[do]
1. Load the superpowers:writing-plans skill.
2. Decide the reference split. Split by the question each file answers, not by
   upstream file boundaries. Shipped skills carry 4-7 references.
3. One task per file. Exactly one file is owned by exactly one task. If two
   tasks would touch one file, the split is wrong — redo it.
4. For every task record:
   - the owned file path
   - its responsibility in one sentence
   - the acceptance checks for it: the exact grep commands and their expected
     counts, including expected counts for domain terms such as hilt and mvvm
     where the stance requires them
   - the upstream source file it adapts, or "no upstream source"
   - model: opus | sonnet, with a one-line justification
     - opus: subject matter in docs/claude/upstream-corrections.md (coroutine
       dispatchers, Ktor auth, per-target API availability), many code examples,
       or per-target branching
     - sonnet: tables and procedures with nothing on that list
5. Write the plan to docs/superpowers/plans/YYYY-MM-DD-<skill>-skill.md.

[judge]
- If the files overlap so heavily that parallelism buys nothing, say so and plan
  a single worker. Record that decision and its reasoning in the plan.

[forbidden]
- Writing any file under skills/. You plan; you do not author.
- The word "verbatim" in any instruction about code. Write "adapt from the
  source, verify each API against the official docs, correct what is wrong".
  docs/claude/new-skill-workflow.md records that a verbatim instruction turned every reviewer catch into
  a plan conflict needing a ruling, three times in one skill.
- Placeholders: TBD, TODO, "similar to the above", "handle edge cases".
- scripts/check_skill.py as a per-file acceptance check. It is meaningful only
  after every file is merged: on the router branch the reference files do not
  exist yet, so every inline pointer fails link resolution, and on a reference
  branch SKILL.md does not exist at all. Either way the worker would be handed a
  failure it has no power to fix. The integrator runs it, once, over the merge.

[report]
worker_done --outcome succeeded --files-modified "<plan path>"
Body: a table of file / responsibility / model / upstream source.
SPEC
)" --json
```

Start it:

```bash
orca orchestration worker-start --task <task_id> --worktree current --agent claude --json
```

### W2 plan-reviewer

The reviewer gets **the spec and the plan only** — never W1's conversation. That
is what makes "is this plan intelligible on its own?" a real question.

```bash
orca orchestration task-create --task-title "review plan <skill>" --spec "$(cat <<'SPEC'
[role] Independent review of an implementation plan. You did not write it.

[input]
- Spec: <absolute path>
- Plan: <absolute path>
- Conventions: CLAUDE.md, docs/claude/stances.md, docs/claude/new-skill-workflow.md

[reject on any of these]
1. A spec requirement no task implements.
2. Two tasks touching one file — a merge conflict announced in advance.
3. Acceptance checks that are not runnable: no command, or no expected count.
4. A missing or unjustified model: field.
5. A task entry with no one-sentence responsibility for its file.
6. A task entry that neither names an upstream source file nor says "none".
7. A task large enough that a reviewer could not gate it in one pass.
8. Placeholders, or an instruction to copy anything verbatim.
9. A stance violation against the stance table in docs/claude/stances.md.

[forbidden]
- Editing any file. You return findings only.
- Style notes. The nine items above are the whole job.

[report]
Pass: worker_done --outcome succeeded, body's first line "PASS".
Reject: worker_done --outcome succeeded, body's first line "REJECT", then one
entry per finding: "reason number / which task / what is missing or wrong".
SPEC
)" --json
```

Reasons 1-6 together cover everything W1 was told to record. An entry missing any
of them cannot be turned into an implementation worker's task spec.

On `REJECT`, send the findings back to W1:

```bash
orca orchestration send --to dispatch:<W1_dispatch_id> \
  --subject "plan review rejected" --body "<findings verbatim>" --json
```

When W1 reports again, restart W2 the same way. **Cap: 2.** A third rejection is
an escalation — author and reviewer have failed to converge and will not converge
on their own.

### G1 — plan approval

Skipped in `auto` mode. Otherwise:

```bash
orca orchestration gate-create --task <plan_task_id> \
  --question "Plan ready: <plan path>. Start implementation?" \
  --options '["proceed","revise","stop"]' --json
orca orchestration check --wait --types decision_gate,question --timeout-ms 900000 --json
```

- `proceed` → **confirm the plan file is saved**, then section 4
- `revise` → relay the human's points to W1, then re-run W2 from the top
- `stop` → leave the Run in place and tell the human how to resume

W1 writes the plan and names it in `--files-modified`. Nobody commits it:
`docs/superpowers/` is git-ignored, so the plan stays a local working record and
never reaches the pull request. On `proceed`, the coordinator confirms the file
exists:

```bash
test -f docs/superpowers/plans/YYYY-MM-DD-<skill>-skill.md && echo PLAN SAVED
```

Child worktrees do not contain the plan, because git-ignored files are not
checked out. Every brief therefore passes the plan as an absolute path into the
coordinator's worktree (the `Plan: <absolute path>` lines below). In `auto` mode
the gate is skipped but this check is not — run it as soon as W2 returns
`PASS`, before any worktree is cut.

A timeout is not a failure. The human has not looked yet. Keep waiting; do not
kill workers.

## 4. Implementation

One worker per file. `SKILL.md` goes first and every reference task declares it
as a dependency.

```bash
ROUTER=$(orca orchestration task-create --task-title "SKILL.md" \
  --spec "<router spec>" --json | jq -r '.result.task.id')
orca orchestration task-create --task-title "references/<topic>.md" \
  --spec "<reference spec>" --deps "[\"$ROUTER\"]" --json
```

The router is the contract: it fixes each reference file's responsibility and
the inline pointer that sends a reader there, and the parallel workers read it as
input. Without it, several workers write from the plan alone and overlap.

**This inverts the one precedent in this repository.** `compose-dependencies`
committed its references first and `SKILL.md` last. Router-first means the
pointers describe content that does not exist yet, and only the final reviewer
can catch a pointer that ends up not matching. Count those mismatches on the
first run; if there are more than a couple, invert the order and write the router
last from finished material.

### Branch naming

No slash after the `feature/` prefix. `feature/<skill>-skill` and `feature/<skill>-skill/router` cannot coexist in git —
`refs/heads/x` and `refs/heads/x/y` are mutually exclusive. Every child branch
uses dashes: `feature/<skill>-skill-router`, `feature/<skill>-skill-ref-<topic>`, and
`feature/<skill>-skill-integrate`.

**Branches are created by the worker, not inferred.** `orca worktree create`
takes `--name` and `--base-branch`; it has no `--branch` flag, and whether the
branch it produces is named after the worktree is a runtime detail this pipeline
does not rely on. Each worker's first step is
`git switch -c feature/<skill>-skill-<worker>`, and its report names the branch it ended
on. The integrator merges the names it was handed, never names it guessed.

### Starting a worker with a chosen model

`worker-start --agent claude` cannot choose a model. To honour the plan's
`model:` field, create the worktree and the terminal first, then attach the task.

```bash
# 1) child worktree
orca worktree create --name wt-<worker> --repo path:<this checkout path> \
  --base-branch feature/<skill>-skill --json

# 2) terminal with the model the plan chose
orca terminal create --worktree name:wt-<worker> \
  --command "claude --model <opus|sonnet>" --json

# 3) attach the task to that terminal
orca orchestration worker-start --task <task_id> --terminal <handle> --json
```

`<worker>` is `router` for the `SKILL.md` task and `ref-<topic>` for each
reference task, matching the Vocabulary table. The worker creates
`feature/<skill>-skill-<worker>` itself as its first step and reports the name, so
`wt-ref-networking` reports `feature/<skill>-skill-ref-networking`. Nothing here assumes
the worktree tool named the branch.

Attaching by `--terminal` preserves the task and dispatch lineage, the
`worker_done` permission, and the injected preamble.

Read the checkout path from `orca worktree list --json`; it is never written into
this file, for the same reason as in section 0 — it is true of one machine only.

If a repository setup policy ever requires `wait-for-setup`, this two-step path
cannot enforce it. Fall back to the single call below and tell the human the
plan's model choices were not honoured.

```bash
orca orchestration worker-start --task <task_id> --worktree new-child \
  --name wt-<worker> --agent claude --setup run --json
```

Each child worktree is a full checkout. This repository is Markdown-only and
small, so the cost is expected to be negligible — but it has not been measured.
Watch the first run.

### Cutting the reference worktrees

**Create them only after the router lands.** `--deps` sequences the tasks; it
does not put the router's commit anywhere a reference worker can read it. A
reference worktree cut from `feature/<skill>-skill` before the router's work reaches that
branch carries no `SKILL.md`, and the ordering above becomes decorative.

So `wt-router` is created and run alone. Once it reports and passes the evidence
gate, the coordinator fast-forwards `feature/<skill>-skill` to the branch the router
reported, and only then cuts the reference worktrees from it:

```bash
# in the main checkout, after the router passed the evidence gate
git merge --ff-only feature/<skill>-skill-router      # feature/<skill>-skill now carries SKILL.md
# only now:
orca worktree create --name wt-ref-<topic> --repo path:<this checkout path> \
  --base-branch feature/<skill>-skill --json
```

A fast-forward is required, not a merge. If it refuses, `feature/<skill>-skill` has moved
since the router branched — stop and escalate rather than merging, because the
reference workers would then be reading a `SKILL.md` the router did not write.

Each reference worker is then handed the path to that `SKILL.md` in its own
worktree, as its `[input]` block below requires.

### Implementation worker task spec

The same contract covers the router and every reference worker; only the owned
file changes.

```bash
orca orchestration task-create --task-title "<owned file>" --spec "$(cat <<'SPEC'
[role] Write exactly one file of this skill.

[input]
- Plan: <absolute path>
- The file you own: <path>
- Its responsibility, quoted from the plan: <one sentence>
- Acceptance checks from the plan: <commands and expected counts>
- Upstream source: /tmp/compose_skill_check/references/<file>.md, or "none"
- The branch you must be on: feature/<skill>-skill-<worker>
- Conventions: CLAUDE.md (hard conventions), docs/claude/skill-anatomy.md,
  docs/claude/stances.md, and docs/claude/upstream-corrections.md
- Reference workers only — the finished router: <path to SKILL.md on this
  branch>. It is the contract for your file: satisfy the responsibility line it
  gives you and the inline pointer that sends a reader to you. If what it
  promises and what your source supports disagree, escalate; do not silently
  write something else.

[do]
1. Run: git switch -c feature/<skill>-skill-<worker>
   If git says the branch already exists, run git switch feature/<skill>-skill-<worker>
   and confirm with git branch --show-current. Everything below happens on that
   branch. Do not rely on the branch the worktree opened on.
2. Read the plan entry for your file, CLAUDE.md, and the three docs/claude/
   files listed under Conventions, in full. A reference worker
   also reads the router's SKILL.md entry for your file.
3. Adapt from the upstream source. Verify every API you name against the
   official documentation and correct what is wrong. Do not copy code verbatim —
   the upstream has shipped defects that do not compile on Compose Multiplatform
   targets. Reserve verbatim for tables and prose.
4. Write the file.
5. Run the acceptance checks from the plan and keep the raw output.
6. Commit with a repo-conventional message.

[forbidden]
- Editing any file other than the one you own. Escalate instead.
- Placeholders: TBD, TODO, "similar to the above".
- A markdown .md link to anything outside this skill. Cross-skill references are
  prose ("see the compose-di skill"), never links. External http(s) links are fine.

[report — all three, or this task is rejected]
worker_done --outcome succeeded --files-modified "<your file>"
Body:
  1. Each acceptance check: the command and its raw output. Not a summary.
  2. Every library fact you wrote: a source URL and the date you checked it.
     Version pins carry a "// verify latest" comment.
  3. The entries in docs/claude/upstream-corrections.md that apply
     to your file, and how you handled each. If none apply, say "none apply"
     and name the section you checked.
Plus, as its own line: the branch you committed on, as the raw output of
  git branch --show-current. The integrator merges that name, so a wrong or
  missing one loses your work.
If you did not finish, use --outcome failed. Do not describe failure in prose
under a succeeded outcome.
SPEC
)" --json
```

### Per-file reviewer

A second terminal in the **same worktree** as the author, at the author's tier or
above. No write access.

```bash
orca terminal create --worktree name:wt-<worker> --command "claude --model <tier>" --json
orca orchestration worker-start --task <review_task_id> --terminal <handle> --json
```

```bash
orca orchestration task-create --task-title "review <owned file>" --spec "$(cat <<'SPEC'
[role] Independent review of one file. You did not write it.

[input]
- Plan: <absolute path>
- The file: <path>
- The author's report: <the three items, verbatim>
- Upstream source: /tmp/compose_skill_check/references/<file>.md, or "none"

[check]
1. Do the author's three report items actually hold? Re-run one acceptance check
   yourself and compare.
2. Do the plan's expected counts for domain terms hold in this file?
3. Does every .md link resolve inside this skill?
4. Any placeholders?
5. Any upstream defect from docs/claude/upstream-corrections.md reproduced here?
6. Any stance violation against the stance table in docs/claude/stances.md?

[forbidden]
- Editing the file. Findings only.
- Style notes: wording, table alignment, heading polish.

[report]
Pass: worker_done --outcome succeeded, body's first line "PASS".
Findings: first line "FINDINGS", then one entry each:
"severity(Critical|Important|Minor) / file#section / what is wrong / how to fix".
SPEC
)" --json
```

On `FINDINGS`, relay them to the author's dispatch:

```bash
orca orchestration send --to dispatch:<author_dispatch_id> \
  --subject "file review findings" --body "<findings verbatim>" --json
```

The author fixes and re-reports on the same dispatch; then start the reviewer
again. **Cap: 2.** A third round is an escalation — the same loop the plan review
and the final review use. A review whose findings have no return path is an
observation, not a gate.

### Evidence gate

When `worker_done` arrives, the coordinator checks the body before accepting.

| Check | Passing condition |
|---|---|
| Acceptance-check output | present, raw, one block per check the plan listed |
| Sources | a URL and a date for every library fact |
| Upstream corrections | each applicable entry named with its handling, or an explicit "none apply" |
| Branch | the report names one, it is `feature/<skill>-skill-<worker>`, and `git rev-parse --verify <that branch>` resolves |
| File scope | `git diff --name-only feature/<skill>-skill..<the reported branch>` lists exactly the plan's assignment for this worker |

**File scope is checked, not claimed.** Run the diff:

```bash
git diff --name-only feature/<skill>-skill..<the branch the worker reported>
```

`--files-modified` is the worker's claim; the diff is the evidence. A worker that
edits a neighbour's file and leaves it out of its report passes cleanly on the
claim alone.

Any miss is a rejection:

```bash
orca orchestration send --to dispatch:<dispatch_id> --subject "evidence missing" \
  --body "Re-report with all three items and the branch name. This task is not accepted without them." --json
```

The three items exist because Markdown has no compiler. A grep passes against a
file that is structurally correct and factually wrong, so the only leverage left
is making the agent that had the source open declare what it did with it.

Retries go **one tier up**. The same model with the same prompt returns the same
answer. A second failure is an escalation.

### Waiting

```bash
orca orchestration check --wait --types worker_done,escalation,question --timeout-ms 900000 --json
orca orchestration check --ack <delivery_id> --wait --types worker_done,escalation,question --timeout-ms 900000 --json
```

Handle every message in a delivery before acknowledging it. A timeout or
`{count:0}` is a checkpoint, not a failure — do not kill or restart workers.

## 5. Integration and final review

Once every implementation worker has reported and passed the evidence gate,
collect the branch names out of those reports — the router's first, then each
reference worker's — and paste them into the integrator's spec below. The
integrator merges the names it was handed; nothing in this pipeline infers a
branch name from a worktree name.

```bash
orca worktree create --name wt-integrate --repo path:<this checkout path> \
  --base-branch feature/<skill>-skill --json
orca terminal create --worktree name:wt-integrate --command "claude --model sonnet" --json
orca orchestration worker-start --task <integrate_task_id> --terminal <handle> --json
```

### integrator task spec

```bash
orca orchestration task-create --task-title "integrate <skill>" --spec "$(cat <<'SPEC'
[role] Merge the child branches and make the repository consistent.

[input]
- The branches to merge, in order, exactly as each worker reported them:
  <router branch>, then <ref branch>, <ref branch>, ...
  These names come from the workers' reports. Do not derive them from worktree
  names and do not guess.

[do]
1. Run: git switch -c feature/<skill>-skill-integrate  (or switch to it if it exists).
2. Merge the branches you were handed, in the order given: the router branch
   first, then each reference branch. The coordinator already fast-forwarded
   feature/<skill>-skill onto the router branch, so "Already up to date" on that first
   merge is the expected result, not an error. Merge it anyway — it is the
   cheapest way to confirm you were handed the branch you think you were.
3. On a merge conflict, STOP and escalate. Do not resolve it. One worker owned
   each file, so a conflict means the plan's file split was wrong, and patching
   it here destroys the only signal that says so.
4. Run: python3 scripts/check_skill.py --all
5. Three repo-level lines fail for this skill until the repository is updated:
   "README Skills table lists <skill>", "README Roadmap no longer names
   <domain>", and "Coverage table marks <skill> shipped". Make those edits:
   - README.md: add the skill to the Skills table, remove its domain from the
     Roadmap paragraph
   - .claude/skills/start-default-session/SKILL.md: mark the skill shipped in the
     Coverage table with the upstream references it consumed, and update the
     consumed/excluded/remaining counts in the sentence above it
6. Re-run: python3 scripts/check_skill.py --all — it must exit 0.
7. Commit.

[report]
worker_done --outcome succeeded --files-modified "<files>"
Body: the full output of the final check_skill.py --all run, the branch you
worked on as the raw output of git branch --show-current, and the list of
branches merged.
SPEC
)" --json
```

### Final reviewer

A separate terminal in the same worktree, Opus in every profile. No write access.

```bash
orca terminal create --worktree name:wt-integrate --command "claude --model opus" --json
orca orchestration worker-start --task <review_task_id> --terminal <handle> --json
```

```bash
orca orchestration task-create --task-title "final review <skill>" --spec "$(cat <<'SPEC'
[role] Review the whole skill after integration. You wrote none of it.

[input]
- Spec: <absolute path>
- Plan: <absolute path>
- Diff: git diff feature/<skill>-skill...HEAD

[check — these are the things no per-file reviewer could see]
1. Does every SKILL.md inline pointer match what its reference file actually
   says? Router-first ordering means the pointers were written before the
   content. This is the only place that mismatch is visible.
2. Duplicated material across reference files — the authors could not see each
   other.
3. Stance violations, against the stance table in docs/claude/stances.md.
4. Changes outside the plan's file assignments.
5. Requirements in the spec that no file delivers.

[forbidden]
- Editing anything. Findings only.
- Style notes.

[report]
Pass: worker_done --outcome succeeded, body's first line "PASS".
Findings: first line "FINDINGS", then one entry each:
"severity(Critical|Important|Minor) / file#section / what is wrong / how to fix".
SPEC
)" --json
```

Relay findings to the integrator, who fixes them; then review again. **Cap: 2.**
The reviewer never edits, because a worker that reviews its own fix approves it.

## 6. Delivery

In the main checkout, on `feature/<skill>-skill`, merge the branch the integrator
reported — `feature/<skill>-skill-integrate`, confirmed by the `git branch
--show-current` output in its report, not assumed:

```bash
git merge --no-ff feature/<skill>-skill-integrate
python3 scripts/check_skill.py --all
```

The integration branch exists because git will not check out `feature/<skill>-skill` in
two worktrees at once, and `feature/<skill>-skill` is the PR branch this repository's
conventions require.

### G2 — final report

Never skipped, not even in `auto` mode. Report:

- files changed (`git status --short` and `git diff --stat develop...HEAD`)
- the full `check_skill.py --all` output
- final review findings and their disposition: resolved, deferred, or disputed
- spec and plan paths
- child branch names
- anything the pipeline escalated and how it was settled

Then, **after human approval only**:

```bash
git push -u origin feature/<skill>-skill
gh pr create --base develop --title "feat: <skill> skill" --body-file <body.md>
gh pr merge --squash
```

### Cleanup

**Child worktrees stay after the report.** The human may want the intermediate
history, and a follow-up request continues from there. Archive them only when
asked.

## 7. Escalation

| Condition | Action |
|---|---|
| Any of the three report items, or the branch name, missing | Reject; require a re-report on the same dispatch |
| `check_skill.py --all` reports FAIL **during integration** | Reject the integrator's report; return the output verbatim. It never applies to a per-file worker: before the merge, a router branch has no reference files and a reference branch has no `SKILL.md`, so the failure is unfixable where it lands |
| The `git diff --name-only` at the evidence gate shows a file outside the assignment | Reject |
| Third rejection in any review loop | Call the human |
| Merge conflict | Call the human immediately — the plan's file split was wrong |
| `git merge --ff-only feature/<skill>-skill-router` refuses | Call the human. `feature/<skill>-skill` moved since the router branched; merging instead would hand the reference workers a `SKILL.md` the router did not write |
| Worker failed | One retry, one tier up |
| Same task failed three times | Orca circuit-breaks it; report and stop |
| `worker-start` failed | Read the receipt's `stage` and `effects`, retry once with `--retry-of`. Never loop |
| A skill's stance is genuinely unclear | Call the human. Stances are editorial decisions, not derivations |

## Checking progress

```bash
orca orchestration task-list --brief --json
orca orchestration dispatch-show --task <task_id> --json
orca orchestration worker-read --dispatch <dispatch_id> --limit 50 --json
```
