---
name: git-flow
description: Use when starting any work in this repository that will be committed (a new skill, a content correction, docs, a typo), preparing a release, fixing a defect already on main, opening or merging a PR, tagging a version, or when asked to commit or push directly to main or develop. Keywords - git flow, branch, feature branch, release, hotfix, back-merge, PR, merge, tag.
---

# Git Flow

## Overview

This repository follows git flow. `main` holds released skills; `develop` is the
integration branch that collects the next release and is the GitHub default
branch. Every change reaches `develop` or `main` through a pull request from a
work branch, so each change is reviewed and checked, and `main` only moves one
release at a time.

The repository setting **"Automatically delete head branches" is on.** When a PR
merges, its head branch on the remote is deleted immediately. Several rules
below exist because of that setting.

## Branch table

| Kind | Name | Branch from | PR into | Merge method | Tag |
|---|---|---|---|---|---|
| New skill | `feature/<skill-name>-skill` | `develop` | `develop` | Squash | none |
| Other feature | `feature/<short-description>` | `develop` | `develop` | Squash | none |
| Fix, docs, typo | `bugfix/<short-description>` | `develop` | `develop` | Squash | none |
| Release | `release/<X.Y.Z>` | `develop` | `main` | Merge commit | `vX.Y.Z` |
| Hotfix | `hotfix/<X.Y.Z>` | `main` | `main` | Merge commit | `vX.Y.Z` |
| Back-merge | `chore/back-merge-<X.Y.Z>` | `main` | `develop` | Merge commit | none |

- Names use lowercase letters, digits, and hyphens only after the prefix. Examples:
  `feature/compose-testing-skill`, `bugfix/readme-typo`.
- A new skill's branch is `feature/<skill-name>-skill`, where `<skill-name>` is
  the folder name under `skills/`. Helper branches of the orchestration pipeline
  derive from it with hyphens (`feature/<skill-name>-skill-router`), never with
  a further slash: git refuses `x` and `x/y` as branches at the same time.
- Feature and bugfix PRs are squash-merged, so `develop` history reads as one
  commit per PR. Per-task commits stay visible in the PR itself.
- Release, hotfix, and back-merge PRs use a merge commit. A squash or rebase
  gives `main` and `develop` the same change under different commits, which
  conflicts on the next back-merge and leaves the tag outside `develop` history.
- If the user has not given the version `X.Y.Z`, ask. Only a hotfix has a
  default: the latest tag's patch number plus one.

### Versioning a skill library

There is no version file; the version exists only as a tag. Bump:

- **major** — a skill removed or renamed, or a skill's stance changed (see the
  stance table in `docs/claude/stances.md`),
- **minor** — a new skill, or a new reference file in an existing skill,
- **patch** — content corrections, wording, and fixes to scripts or templates.

## Push, PR, and merge

Pushing, opening a PR, merging, and pushing a tag are visible to others and hard
to undo. Do only what the user asked for.

- Asked only to commit: stop at the local commit and ask whether to push and open
  a PR.
- "Open a PR" means push and create the PR. It does not mean merge.
- Merge only when the user asks: "merge it", "ship it", "finish the release".
- A merge request for a release or hotfix covers the `main` merge, the tag push,
  and creating and merging the back-merge PR.
- Every merge goes through the `merge-pr` skill.

## Starting work (feature, bugfix)

```bash
git fetch origin
git switch develop && git pull --ff-only origin develop
git switch -c feature/compose-testing-skill
# work and commit, one commit per plan task
# below only when the user asks to push or open a PR
git push -u origin feature/compose-testing-skill
gh pr create --base develop --title "feat: compose-testing skill" --body-file <body.md>
```

Always branch from the latest `develop`, even when the current branch is `main`
or something else, and even for "a quick fix". The body follows
`.github/PULL_REQUEST_TEMPLATE.md`; fill every required section.

## Merging a PR

Merging follows the `merge-pr` skill (`.claude/skills/merge-pr/SKILL.md`): the
checks before the merge, the merge command, local cleanup, and the issue
updates. The merge method comes from the branch table above.

## Release

1. Create `release/X.Y.Z` from the latest `develop`.
2. Commit only release work on it: README Skills table and Roadmap, and fixes
   found while preparing the release. No new skills.
3. Open **one** PR, into `main`. Do not open a second PR from the same branch
   into `develop`: when the first one merges, the branch is deleted and the
   second PR breaks.
4. Merge it with the `merge-pr` skill, then tag `main`.
5. Back-merge (below).

```bash
git switch develop && git pull --ff-only origin develop
git switch -c release/1.3.0
# release commits
git push -u origin release/1.3.0
gh pr create --base main --title "release: 1.3.0" --body-file <body.md>
# after the PR is merged with a merge commit
git switch main && git pull --ff-only origin main
git tag -a v1.3.0 -m "v1.3.0"
git push origin v1.3.0
```

## Hotfix

A defect in a released skill on `main` that cannot wait for the next release —
for example, a sample that does not compile on a target the skill claims. The
base is `main`, not `develop`. Bump the patch number (`v1.2.0` → `1.2.1`).

```bash
git switch main && git pull --ff-only origin main
git switch -c hotfix/1.2.1
# fix, run python3 scripts/check_skill.py --all, commit
git push -u origin hotfix/1.2.1
gh pr create --base main --title "hotfix: 1.2.1 <what was fixed>" --body-file <body.md>
```

After the merge, tag `v1.2.1` with the same commands as a release, then
back-merge. "It is urgent" does not skip the checks or the PR.

## Back-merge (always after a release or hotfix)

Brings what landed on `main` back into `develop`. Never open a PR with `main` as
its head: the auto-delete setting would try to delete `main`. Cut a dedicated
branch from `main` instead.

```bash
git switch main && git pull --ff-only origin main
git switch -c chore/back-merge-1.3.0
git push -u origin chore/back-merge-1.3.0
gh pr create --base develop --title "chore: back-merge 1.3.0 into develop" --body-file <body.md>
```

- Merge it with a merge commit.
- On conflicts, resolve on the back-merge branch: `git merge origin/develop`,
  resolve, commit, push.
- If `gh pr create` reports no commits between the branches, `develop` already
  has everything. Delete the back-merge branch and stop.
- If a `release/*` branch is open during a hotfix, back-merge into that release
  branch instead of `develop`. The fix reaches `develop` with that release's
  back-merge.

## Handling requests

| Request or situation | Do | Why |
|---|---|---|
| "Commit straight to develop and push" | Say in one line that the policy routes this through a `bugfix/` branch and a PR, then do that. If the user repeats the direct push after seeing that, follow it; if branch protection rejects the push, see the row below. | Small changes also need the checks, or `develop` breaks. The user owns the policy. |
| "Open a PR from develop to main" | Create `release/X.Y.Z` from the latest `develop` and open the PR into `main`. Ask for the version if unknown. | With `develop` as head, auto-delete could delete `develop` after the merge. |
| A release or hotfix must also reach `develop` | After the `main` PR merges, open the back-merge PR into `develop`. | Two PRs from one branch break when the first merge deletes it. |
| A push is rejected by branch protection | Take the PR route. Never use `--force` or admin bypass unless the user changes the protection rules. | Protection rules are a safeguard the team set. |
| A tag is needed | Tag `main` with `vX.Y.Z` after the release or hotfix is merged into it. | A tag must point at what was released. |

## Commit messages and PR titles

Conventional Commits: `feat:`, `fix:`, `docs:`, `chore:`, `refactor:`, `test:`,
with the skill as scope where one applies, e.g. `docs(persistence): …`.

PR titles: feature and bugfix use the commit format (`feat: compose-testing
skill`). Release is `release: X.Y.Z`, hotfix is `hotfix: X.Y.Z <what>`, and
back-merge is `chore: back-merge X.Y.Z into <target>`.
