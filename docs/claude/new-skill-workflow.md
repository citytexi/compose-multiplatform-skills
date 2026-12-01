# Workflow for a new skill

Read this before starting a new skill, writing a spec or plan, or defining
acceptance checks.

## Session entry points

- **`start-default-session`** — orientation, picking the next domain, or
  explaining the project.
- **`start-orchestration-session`** — runs one approved spec through the
  multi-agent pipeline: plan, plan review, parallel per-file authoring,
  per-file review, integration, final review.

Automation begins after the spec is approved. Step 1 below comes first on both
routes, because scope and stance decided by the user are what every later
review checks against.

## Steps, in order

1. **`superpowers:brainstorming`** — settle scope, stance, and the reference
   split with the user before writing anything.
2. **Spec** → `docs/superpowers/specs/YYYY-MM-DD-<topic>-design.md`, saved locally.
3. **`superpowers:writing-plans`** — plan →
   `docs/superpowers/plans/YYYY-MM-DD-<topic>.md`, saved locally. One task per
   file, each ending in acceptance checks and a commit.
4. **Execute.** Two routes have been used:
   - one subagent for the whole plan (fast), or
   - `superpowers:subagent-driven-development` — a fresh implementer per task,
     a reviewer after each, and a whole-branch final review. This route caught
     real defects the single-agent route missed, so prefer it for
     accuracy-critical content.
5. **Branch and PR** per the `git-flow` skill: branch
   `feature/<skill-name>-skill` from the latest `develop`, commit per task,
   push, `gh pr create --base develop`, then squash-merge through the
   `merge-pr` skill, which also records the merge on the related issues. The PR
   body follows `.github/PULL_REQUEST_TEMPLATE.md`; issues use the forms in
   `.github/ISSUE_TEMPLATE/`.

## Writing plan steps

Phrase each step as "adapt from the source, verify each API against the
official docs, correct what is wrong". Reserve "verbatim" for tables and prose.
A plan that mandates copying upstream code turns every reviewer catch into a
conflict with the plan that needs a ruling — this happened three times in one
skill, because the upstream code has defects (see `upstream-corrections.md`).

## Acceptance checks: structure by script, content by grep

The deliverable is Markdown, so a task's "tests" split in two.

**Structure is judged by `scripts/check_skill.py`**, 17 checks per skill, in
this order:

1. frontmatter `name` equals the directory;
2. the description starts with `Use when`;
3. the five required markers (`<non-negotiables>`, `</non-negotiables>`,
   `## Checklist`, `## Core Rules`, `## Red Flags`) occur exactly once each,
   and the replaced markers (`<HARD-GATE>`, `</HARD-GATE>`, `Red Flags — STOP`)
   not at all;
4. no Quick Routing;
5. every relative link resolves inside the same skill;
6. no placeholders;
7. the router is at most 10240 bytes;
8. every `references/*.md` file is reachable from a `→ When` pointer;
9. every reference link (`references/` or `./references/`) sits on a `→ When`
   line;
10. the Red Flags section has the `| Smell | Do instead | Why |` header;
11. no all-caps emphasis words outside code, except `ALLOWED_CAPS`;
12. no links inside `<non-negotiables>`;
13. no prose line wider than 100 characters;
14. no Core Rule body longer than 3 lines;
15. the Checklist contains the fixed read-the-reference sentence exactly once;
16. no non-negotiable starts with `Never`, `Do not`, `Don't` or `Avoid`, with
    or without leading emphasis, after a `-`, `*` or `+` bullet;
17. every `Non-negotiable N.` cell in the Red Flags table names an existing
    gate (1 ≤ N ≤ the number of non-negotiables), and a Why cell that names a
    non-negotiable in any other form fails rather than being skipped.

With `--all` it also checks repo-level consistency with the README Skills table
and the `start-default-session` Coverage table. The script's unit tests run
with `python3 -m unittest tests.test_check_skill`.

```bash
python3 scripts/check_skill.py <skill-name>   # one skill
python3 scripts/check_skill.py --all          # every skill plus repo consistency
```

Two of those checks cannot be inline greps. A single
`grep -c 'non-negotiables>\|## Checklist\|## Red Flags'` counts lines matching any
of the three and cannot tell "one of each" from "three of one". Link resolution
as a grep needs each skill's filenames listed by hand, which goes stale when a
reference is added.

**Content expectations stay greps**, because their expected values differ per
file. Every task states the command and the expected count, and confirms them
before committing:

```bash
head -1 <file>                                   # exact H1
grep -ic '<banned term>' <file>                  # expect 0  (e.g. mvvm, hilt)
grep -oE '\]\([^)]+\.md[^)#]*' <file> | sed -E 's/\]\(//' \
  | grep -vE '^(<in-skill files>)\.md' || echo "ALL LINKS IN-SKILL"
grep -c '<required marker>' SKILL.md             # <non-negotiables> / Checklist / Red Flags = 1
grep -c 'Quick Routing' SKILL.md                 # expect 0
```

Expected counts are per file; see the `compose-navigation` exception in
`stances.md`. The final task adds a repo-wide cross-link resolution loop.

## After the skill ships

Add it to the README Skills table, remove it from the Roadmap, and list it in
the `start-default-session` Coverage table. `check_skill.py --all` fails until
all three agree.
