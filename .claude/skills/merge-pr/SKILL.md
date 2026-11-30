---
name: merge-pr
description: Use when the user asks to merge a PR in this repository, or asks to update issues after a merge. Keywords - merge, merge it, ship it, update issues, sync issues, progress comment, deferred findings, hand-off.
---

# Merge PR

## Overview

Merge a PR, then record on the issues what the merge changed. Issues are the
only record a later session can pick up without this conversation's history: a
new session starting a skill reads the issue, not the chat. Merging without
updating them forces the next session to rediscover the same facts — which
findings were deferred, which conventions a skill introduced, what is still
open.

Creating branches and opening PRs belongs to the `git-flow` skill. This skill
starts at the merge.

## When to start

- Merge only when the user asks for it: "merge it", "merge and update the
  issues", "ship it". "Open a PR" is not a merge request.
- If the user only asks to update issues and the PR is already merged, skip
  steps 1–3 and start at step 4.

## Procedure

### 1. Before merging

```bash
gh pr view <PR> --json state,baseRefName,headRefName,mergeable,reviewDecision,closingIssuesReferences,body
gh pr checks <PR> --watch     # "no checks reported" is normal while the repo has no CI
git status --short            # must be clean before switching branches
gh pr checkout <PR>
python3 scripts/check_skill.py --all
```

- The base must match the git-flow branch table for the head branch. If it does
  not, stop and tell the user.
- Wait for GitHub checks to finish, even if the user is in a hurry. Broken
  content merged into `develop` or `main` reaches everyone working on top of it.
- `check_skill.py --all` is the repository's own check and runs on the PR head.
  Any `FAIL` line blocks the merge.
- Do not merge if any of these hold: a failing check, a `FAIL` from the script,
  `mergeable` not `MERGEABLE`, or `reviewDecision` `CHANGES_REQUESTED`. Report
  the state to the user and wait.
- If the working tree is not clean, do not check out the PR. Report it and wait;
  never stash or force a switch.
- If an issue the PR closes states a precondition in its body (e.g. "start after
  #22 is merged") that is not met yet, tell the user and wait for an answer
  before merging — even though the merge was already requested. The user may not
  have known when asking.

### 2. Merge

The merge method follows the git-flow branch table.

```bash
gh pr merge <PR> --squash   # feature/*, bugfix/*
gh pr merge <PR> --merge    # release/*, hotfix/*, chore/back-merge-*
```

- Do not pass `--delete-branch`. The repository setting deletes the remote head
  branch.
- Never use `--admin` to bypass protection rules.
- For a release or hotfix, return to the git-flow Release or Hotfix section after
  the merge, finish the tag and the back-merge, then come back to step 3.

### 3. Confirm the merge and clean up locally

```bash
gh pr view <PR> --json state,mergeCommit --jq '.state, .mergeCommit.oid[0:7]'
gh issue view <closed issue> --json state --jq .state    # CLOSED via Closes
git switch develop && git pull --ff-only origin develop  # main for release/hotfix
git fetch --prune
git branch --list <head branch>    # run the next line only if this prints
git branch -D <head branch>        # a squash merge makes -d refuse
```

- Check `git status --short` before `git switch`. If there are uncommitted
  changes, skip the local cleanup and note it in the report. No stash, no forced
  switch.
- Keep the short sha; the step 4 comments use it.
- An issue that `Closes` should have closed but is still open: tell the user. Do
  not close it yourself. Exception: a hotfix PR into `main` never auto-closes
  issues (GitHub closes only on merges into the default branch, `develop`), so
  close those by hand with format A naming the tag.
- Delete release, hotfix, and back-merge branches only after the tag push is
  confirmed.
- If `.superpowers/` holds the SDD workspace of the plan this PR finished, and
  the PR's final review is clean, delete that workspace (CLAUDE.md
  Housekeeping).

### 4. Update issues

Collect the related issues first. `{owner}/{repo}` is filled in by `gh` from the
current repository.

```bash
gh api 'repos/{owner}/{repo}/issues/<closed issue>' --jq .parent_issue_url        # parent
gh api 'repos/{owner}/{repo}/issues/<parent>/sub_issues' --jq '.[] | "\(.number) \(.state) \(.title)"'
gh api 'repos/{owner}/{repo}/issues/<parent>/dependencies/blocking' --jq '.[].number'  # issues the parent blocks
```

Walk the table row by row. Where the "When" cell holds, do the action. Where it
does not, skip the row and list it as "not applicable" in the report.

| Target | When | Action |
|---|---|---|
| Closed issue | Always | Closing comment (format A) |
| Parent issue | The closed issue has a parent | Progress comment (format B) |
| Checklist line in the parent body | The body has a `- [ ] #<closed issue>` line | Change only that line to `- [x]`. Touch no other line |
| Next issue to start | It must use a value, interface, or rule this PR settled — a stance, a pinned version, a reference file split, a new convention | Hand-off comment (format C) |
| Deferred findings | The PR body lists review findings that were not fixed | Follow-up issue (format D) |
| Top-level tracking issue | The parent chain has one, and this PR set a rule that binds every sub-issue | Shared-rule comment (format E) |

- "Next issue to start" means the open siblings under the same parent and the
  issues the closed issue was blocking. If the parent closed with this PR, add
  the issues the parent was blocking. Follow-up issues (format D targets) are
  excluded here; only format D applies to them.
- If the parent also closed with this PR, do not add format A to the parent.
  Format B with "complete" in its heading doubles as the closing comment. On the
  issue above it, only flip the checklist line, and add format E only for a new
  shared rule.
- Comments contain only verified facts. Nothing that was not confirmed in the PR
  body, the diff, or command output.
- Never edit an issue body except for the checklist line. Put changes in
  comments.
- Write each comment body to a scratch file and post it with
  `gh issue comment <N> --body-file <file>`.

### 5. Report

Tell the user, briefly: the merge sha, the issues closed, links to the comments
posted and issues created, and the table rows that were "not applicable".

## Comment formats

**Format A: closed issue**

```markdown
Closed by the merge of #<PR> (squash `<sha>`).

Acceptance criteria:
- <one criterion from the issue body>: <how it was verified — check_skill.py output, grep count, file path>
- ...

Findings not fixed in this PR:
- <finding>: <why it was left, or where it went>
```

Follow the issue body's criteria list one by one. If the body has no criteria
section (e.g. a follow-up issue), use its item list instead. For an item not
fixed, carry over the reason given in the PR body. If nothing was deferred, drop
the last section.

**Format B: parent progress**

```markdown
## Progress: <PR title> merged (#<PR>, closes #<closed issue>)

Merged into develop (squash `<sha>`). <Remaining sub-issues and the next piece of work.>

Against this issue's acceptance criteria:
- [x] <criterion met>: <the PR that met it, and the evidence>
- [ ] <criterion open> (<issue that owns it>)
```

Take the criteria from the parent body. Criteria already `[x]` in an earlier
progress comment carry over as `[x]` with their evidence; verify only what this
PR met. When every criterion is met, append "— #<parent> complete" to the
heading and state that the issues it was blocking can now start.

**Format C: hand-off**

```markdown
#<PR> (#<closed issue>) merged into develop (`<sha>`). <If this issue can start now: This issue can start now.>

Carry over from <PR title>:
- <value, interface, or rule>: <where it lives — file path, section> and what to keep consistent
```

Do not comment on an issue that has nothing to carry over. Never post a comment
that only says "merged".

**Format D: deferred findings**

If an open, not-yet-started follow-up issue ("Deferred review findings") exists
under the same parent, add to it as a comment. If it has a linked PR or is in
progress, create a new follow-up issue instead.

Create the new issue in this shape and attach it as a sub-issue of the parent:

```bash
gh issue create --label "enhancement" --title "[Feature]: Deferred review findings from <PRs>" --body-file <file>
id=$(gh api 'repos/{owner}/{repo}/issues/<new issue>' --jq .id)
gh api -X POST 'repos/{owner}/{repo}/issues/<parent>/sub_issues' -F sub_issue_id=$id
```

Use `--label "bug"` and the `[Bug]:` prefix instead when every deferred finding
is wrong content in a released skill.

```markdown
### Skill
<skill name, or "repository tooling">

### What to add or change
Findings deferred in <PRs>. Decide each one: fix it or close it with a reason.

**Deferred in <PR>**
- **<short name>**: <what is wrong, and the file or sample where it shows>

### Stance check
<Issues that must merge first — open issues touching the same files. Repository
rules that apply, e.g. verify against official docs, do not regress the
corrections in docs/claude/upstream-corrections.md.>

### Sources
Parent #<parent>. The review record is in <PR body, issue comment location>.
```

If the PR closing a follow-up issue decides not to fix some findings, record
them in format A's "Findings not fixed" with the reason and stop. Do not open
another issue.

**Format E: shared rule on the top-level tracking issue**

```markdown
#<issue> <PR title>: #<PR> (merged, `<sha>`)

**New rule for every sub-issue**
- **<rule>**: <why, and how to follow it>

**Left as comments on**: #<N>, #<M>.
```

If the rule belongs in `CLAUDE.md` (a new hard convention) or in
`docs/claude/upstream-corrections.md` (an upstream correction), say so in the
comment and propose the edit to the user; do not edit either file as part of
the merge.

## Common mistakes

| Mistake | Fix |
|---|---|
| Skipping the parent comment because "the sub-issue links show progress" | The progress bar does not show the criteria. Post format B. |
| Leaving deferred findings only in the PR body | A closed PR is not read again. Record them with format D. |
| Adding a new finding to a follow-up issue already in progress | That changes the scope of the PR closing it. Open a new follow-up issue. |
| Ticking a criterion on a guess | Without evidence (script output, grep count, path) leave it `- [ ]`. |
| Closing an issue that `Closes` did not close | The PR body may be wrong. Tell the user. (Hotfix into `main` is the exception above.) |
| Merging on "no checks reported" without running the script | This repo has no CI yet; `check_skill.py --all` is the check. |
