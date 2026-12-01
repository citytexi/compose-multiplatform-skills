# Skill anatomy

Read this before writing or restructuring a `SKILL.md` or a reference file.
`scripts/check_skill.py` enforces the structural parts of it.

## Layout

```
skills/<skill-name>/
├── SKILL.md            # router — the only file always in context
└── references/         # topic files, loaded on demand
    └── *.md
```

`SKILL.md` is loaded whenever the skill triggers, so it stays a router: the
stance, the non-negotiables, and a pointer to the reference that holds each
topic. Detail goes in `references/`, which an agent opens only when a rule
points there.

## `SKILL.md`, in order

1. **YAML frontmatter.** `name:` equals the folder name. `description:` starts
   with "Use when …", so the skill triggers on the situation it covers. A
   description in the "only when explicitly mentioned" style never triggers on
   its own.
2. **H1 and a short intro** stating the skill's default stance (see
   `stances.md`), with its reason.
3. **`<non-negotiables>` … `</non-negotiables>`** — one concern per bullet, no
   bullet cap. Each bullet starts with what to do, then the prohibition if
   any, then its reason (`because …`, or a clause stating the consequence):
   "Launch every coroutine in a lifecycle-bound scope, never `GlobalScope`,
   because …". No bullet starts with `Never`, `Do not`, `Don't` or `Avoid`
   (checked). A long bullet wraps with a two-space continuation. No links
   inside the block: write the link as prose and let the matching Core Rule
   carry the pointer. An exact error message may stay when it is how the agent
   recognises the failure.
4. **`## Checklist`** — "Create a todo for each item and complete them in
   order:", then numbered steps. One step is exactly this sentence (checked;
   a numbered-list prefix such as `3. ` is fine):
   `Before writing or reviewing code from a rule, open the reference its pointer names.`
   The review step reads "Check the work against the non-negotiables and the
   Red Flags table."
5. **`## Core Rules`** — one `###` per rule. Each rule states one decision and
   its reason; a topic list is not a rule. The body is at most 3 non-blank
   lines (checked), not counting the heading and the pointer line, and ends in
   exactly one pointer line:
   `→ When <situation>, read [references/x.md](references/x.md) — <what you get>.`
   One pointer line may link more than one reference when one situation needs
   both.
6. **`## Red Flags`** — a table with exactly the header
   `| Smell | Do instead | Why |`. It keeps the rows that cut across
   sub-tasks. A row that applies to only one sub-task moves into that
   sub-task's reference, under a `## Red Flags` (or `## Common mistakes`)
   heading, where it loads with the sub-task.

`<non-negotiables>`, `</non-negotiables>`, `## Checklist`, `## Core Rules` and
`## Red Flags` each occur exactly once. The markers they replaced
(`<HARD-GATE>`, `</HARD-GATE>`, `Red Flags — STOP`) must not appear.

## One home per fact

Each fact and each reason appears once in the router.

- A non-negotiable and its reason appear only in `<non-negotiables>`.
- No Core Rule restates a non-negotiable. A Core Rule may build on one (how to
  satisfy it, where the detail lives).
- A Red Flags row whose smell is a non-negotiable violation stays as a
  recognition row. Its `Why` cell is exactly `Non-negotiable N.`, where N is
  the gate's 1-based position in `<non-negotiables>`.
- Before removing a restatement, merge any detail only it carried into the
  surviving copy, and record the merge in the ledger.

These are content rules, judged in review and the ledger, not by the script: a
script can only compare strings, and paraphrased duplicates defeat it.

## Lazy loading

The router holds only what an agent needs to decide and to recognise a
mistake: the stance, the non-negotiables, the checklist, each rule with its
reason, and the red flags. Coordinates, version numbers, driver or target
matrices, code, and full error-message lists move to `references/`, which load
on demand.

- `SKILL.md` stays within 10240 bytes (UTF-8, whole file, frontmatter
  included). Bytes measure the always-loaded context cost, and reflowing lines
  cannot change them.
- Prose lines are at most 100 characters. Frontmatter, fenced code, table rows
  and `→ When` pointer lines are exempt.
- Core Rule bodies are at most 3 lines.
- Every `*.md` file under `references/` is reachable from at least one
  `→ When` pointer line, because an unlinked reference can never be loaded.

If a skill cannot reach 10240 bytes without losing a fact, open an issue to
split the skill rather than raising the number.

## Emphasis

Write plain imperatives with a reason. No all-caps words outside code
(`NEVER`, `ONLY`, `MUST` and the like): the checker rejects any all-caps word
not in its `ALLOWED_CAPS` acronym list. Extend `ALLOWED_CAPS` only for a real
acronym, with a test; a guard test keeps the shouted words in `SHOUT_WORDS`
out of the allowlist.

## Routing by inline pointers

Point to a reference from the rule it supports, not from a routing table. The
Meet-Miyani source uses a Quick Routing table because 40 references share one
skill. A focused skill has few references, and a pointer placed at the rule
reaches the agent at the moment the rule applies. `check_skill.py` rejects a
`Quick Routing` heading.

## Links

Every relative `.md` link resolves to a file inside the same skill. Refer to
another skill in prose. External `http(s)` links are fine.
