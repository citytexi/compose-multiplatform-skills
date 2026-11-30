---
name: start-default-session
description: Use when starting a session in the compose-multiplatform-skills repository and deciding what to build next — orienting in an unfamiliar state, picking the next skill domain, or explaining what this project is and how its skills are structured. For running one approved spec through the multi-agent pipeline instead, use start-orchestration-session.
---

# Start a Default Session in compose-multiplatform-skills

## What this project is

A library of agent skills for building **Compose Multiplatform (CMP)** apps.

- **Structure** comes from [obra/superpowers](https://github.com/obra/superpowers): many small,
  independently-triggering skills under `skills/`, one folder each, a `SKILL.md` router plus
  `references/*.md` loaded on demand.
- **Knowledge** comes from [Meet-Miyani/compose-skill](https://github.com/Meet-Miyani/compose-skill),
  which packs ~40 references into one monolithic skill. That packaging is deliberately **not**
  copied — the content is split by domain into superpowers-style skills, and corrected on the way in.
- **No plugin packaging.** No `.claude-plugin/`, no `plugin.json`, no `marketplace.json`.

Each skill commits to one stance instead of surveying options. `CLAUDE.md` and the files it
routes to under `docs/claude/` are the authority on conventions, per-skill stances, and the
corrections to upstream that must not regress. This skill does not restate them — read
`CLAUDE.md` and the files its "Load on demand" table names for your task before writing anything.

## The routine

- [ ] **1. Survey what exists.**

```bash
ls -1 skills/
git log --oneline -5
git status --short
ls -1 docs/superpowers/specs/ docs/superpowers/plans/ 2>/dev/null   # git-ignored, local only
```

- [ ] **2. Check for unfinished work before proposing new work.**

```bash
git branch -a
ls .superpowers/sdd/ 2>/dev/null && echo "-- an SDD workspace exists; read its progress.md before starting anything new"
gh pr list --state open
```

A `progress.md` under `.superpowers/sdd/<plan>/` is the authority on where a paused plan stopped —
resume from it rather than re-running completed tasks.

- [ ] **3. Map coverage.** Compare the Coverage table below with `ls -1 skills/`. Anything whose
  skill does not exist yet is available work. The table is hand-maintained, so audit it before
  trusting it:

```bash
rm -rf /tmp/compose_skill_check
git clone --depth 1 https://github.com/Meet-Miyani/compose-skill.git /tmp/compose_skill_check
ls -1 /tmp/compose_skill_check/references/*.md | wc -l   # expect 40; a different count means the table is stale
```

- [ ] **4. Find labeled gaps.** A domain that shipped skills already point at leaves a hole a reader
  hits today. This grep is a **heuristic, not a census** — nothing enforces the phrasing, so read the
  hits rather than counting them, and scan any `see the X skill` pointer that names a skill which
  does not exist yet.

```bash
grep -rniE "future .*skill|out of scope|not covered here|belongs to a (future|separate)|see the [a-z-]+ skill" \
  skills/*/SKILL.md skills/*/references/*.md
```

- [ ] **5. Get the user's pick before designing.** The roadmap order is a default, not a decision.

- [ ] **6. Enter the workflow.** `superpowers:brainstorming` first — `docs/claude/new-skill-workflow.md`
  calls this the design gate and puts it first on every route. Then spec, plan, execution, PR, as
  that file documents.

## Coverage: upstream references to skills

40 upstream references. 23 consumed, 2 excluded by stance, 15 remaining. Not every
shipped skill comes from an upstream reference, though — `compose-dependencies` has
none; it was designed directly from the Compose Multiplatform release notes and Maven
metadata, not from the Meet-Miyani source, so it doesn't move any file out of the 40
and doesn't change the consumed/excluded/remaining counts below.

| Domain | Skill | Upstream references |
|---|---|---|
| Architecture | `compose-architecture` ✅ | architecture, mvi, clean-code, anti-patterns |
| DI | `compose-di` ✅ | dependency-injection, koin |
| Async | `compose-async` ✅ | coroutines-flow, coroutines-flow-advanced |
| Networking | `compose-networking` ✅ | networking-ktor, -architecture, -auth, -testing |
| Navigation | `compose-navigation` ✅ | navigation, navigation-2, navigation-2-di, navigation-3, navigation-3-di, navigation-migration |
| Dependencies | `compose-dependencies` ✅ | **no upstream reference** — first-party, sourced from Compose Multiplatform's own release notes |
| Persistence | `compose-persistence` ✅ | room-database, datastore, paging, paging-offline, paging-mvi-testing |
| UI | not built | compose-essentials, material-design, lists-grids, ui-ux, image-loading, resources, accessibility |
| Animation | not built | animations, animations-advanced |
| Cross-platform | not built | cross-platform, ios-swift-interop |
| Performance | not built | performance |
| Testing | not built | testing |
| Build | not built | gradle-build, ci-cd-distribution |
| — | **excluded, permanently** | mvvm (MVI-only stance), hilt (Android-only) |

Upstream file count is not a reference-file count. A domain with seven upstream files does not
default to seven `references/` — split by task in brainstorming. Shipped skills carry 4–10.

Update this table in the same commit that adds a skill, or step 3's audit starts lying.

## Common mistakes

| Mistake | Fix |
|---|---|
| Reasoning about coverage from the README roadmap alone | Use the Coverage table — it names the actual upstream files |
| Treating step 4's grep as a complete list | Read the hits; unmatched phrasings exist |
| Copying an upstream reference's structure into the new skill | Split by task, not by upstream file boundaries |
