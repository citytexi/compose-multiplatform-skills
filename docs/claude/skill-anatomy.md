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
2. **Short intro** stating the skill's default stance (see `stances.md`).
3. **`<HARD-GATE>`** — the non-negotiables.
4. **`## Checklist`** — opens with "Create a todo for each item and complete
   them in order."
5. **`## Core Rules`** — each rule ends with an inline contextual pointer:
   `→ <what you get>: [references/x.md](references/x.md)`.
6. **`## Red Flags — STOP`** — a smell/fix table.

Each of the markers in items 3, 4 and 6, plus `## Core Rules`, occurs exactly
once.

## Routing by inline pointers

Point to a reference from the rule it supports, not from a routing table. The
Meet-Miyani source uses a Quick Routing table because 40 references share one
skill. A focused skill has few references, and a pointer placed at the rule
reaches the agent at the moment the rule applies. `check_skill.py` rejects a
`Quick Routing` heading.

## Links

Every relative `.md` link resolves to a file inside the same skill. Refer to
another skill in prose. External `http(s)` links are fine.
