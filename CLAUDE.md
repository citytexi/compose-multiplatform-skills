# CLAUDE.md

Working notes for agents in this repository. This file is loaded into every
session, so it holds only what applies to every task. Detail lives in
`docs/claude/` and is read when a task needs it — see "Load on demand" below.

## What this repo is

A library of agent skills for building **Compose Multiplatform (CMP)** apps.
The structure follows [obra/superpowers](https://github.com/obra/superpowers):
many small, independently triggering skills under `skills/`, one folder each.

The knowledge base is adapted from
[Meet-Miyani/compose-skill](https://github.com/Meet-Miyani/compose-skill),
which packs ~40 references into a single skill. This repo splits that material
by domain instead, so each skill loads only when its domain comes up.

The repo has no plugin packaging — no `.claude-plugin/`, `plugin.json`, or
`marketplace.json` — and keeps it that way. Skills live as plain folders under
`skills/`.

## Hard conventions (every change)

- **Links stay inside the skill.** Every relative `.md` link in a skill
  resolves to a file in that same skill. Refer to another skill in prose
  ("see the compose-architecture skill"). Skills trigger independently, so a
  link into another skill's folder can point at a file that is not loaded. External
  `http(s)` links are fine.
- **Adapt the source; do not copy it.** Restructure, compress, and correct the
  upstream material, and drop whatever contradicts the skill's stance. The
  upstream code has shipped samples that do not compile on CMP targets.
- **Verify library facts against official docs** before writing them. Pin exact
  versions and add a `// verify latest` comment in dependency blocks, so a
  reader knows the pin is a snapshot.
- **Write finished content.** No "TBD" and no "similar to the above"; a reader
  of one reference file cannot see the file it points back to.
- **Every type named in `commonMain` exists on every target the skill claims.**
  Most upstream defects break this rule; see the corrections file below.
- **Run `python3 scripts/check_skill.py --all` before committing skill
  changes.** It is the repo's only check; there is no CI yet.
- **Branches and PRs follow the `git-flow` skill** (`.claude/skills/git-flow/`).
  Pushing, opening a PR, merging, and tagging are visible to others; do only
  the step the user asked for.

## Load on demand

Read the file in the right column before starting the task in the left one.
Each file is self-contained.

| When you are about to… | Read |
|---|---|
| Write or restructure a `SKILL.md` or a reference file | `docs/claude/skill-anatomy.md` |
| Add content to a skill, or judge whether a library belongs in one | `docs/claude/stances.md` |
| Port or review code involving coroutines, dispatchers, Ktor, Room, DataStore, Paging, or exceptions in shared code | `docs/claude/upstream-corrections.md` |
| Start a new skill, write a spec or plan, or define acceptance checks | `docs/claude/new-skill-workflow.md` |
| Orient yourself, pick the next domain, or explain the project | the `start-default-session` skill |
| Run an approved spec through the multi-agent pipeline | the `start-orchestration-session` skill |
| Merge a PR or update issues after a merge | the `merge-pr` skill |

## Housekeeping

- A new skill goes into the README Skills table and comes out of the Roadmap.
- `.superpowers/` is git-ignored scratch (SDD ledgers, briefs, review
  packages). Delete a plan's workspace once its final review is clean.
- Upstream sources are cloned to `/tmp/compose_skill_check` when needed.
  Re-clone rather than assuming the clone survived from an earlier session.
- `docs/superpowers/` (specs and plans) is git-ignored: dated, local-only
  records of past decisions, absent from a fresh clone. Leave existing files as
  written; record a changed decision in a new spec.
