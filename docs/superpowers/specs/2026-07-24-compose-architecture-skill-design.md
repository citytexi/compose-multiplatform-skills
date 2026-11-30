# Design: compose-architecture Skill

**Date:** 2026-07-24
**Status:** Approved
**Author:** citytexi

## Summary

First skill in a Compose Multiplatform (CMP) skills library. The library
borrows its knowledge base from the `Meet-Miyani/compose-skill` repository but
adopts the multi-skill packaging philosophy of `obra/superpowers`: each domain
becomes an independent, focused skill folder under `skills/`, rather than one
monolithic skill with 40 reference files.

This design covers only the first skill, `compose-architecture`, which handles
architecture and state management. Later domains (navigation, networking,
persistence, DI, UI, etc.) will be added one at a time as their own skills.

## Scope

**In scope:** MVI-based screen architecture and state management for Compose
Multiplatform.

**MVVM is explicitly excluded.** In a CMP environment MVI is judged strictly
superior, so this skill is MVI-only. Shared architecture content that originally
branched between MVI and MVVM is trimmed to the MVI path.

## Repository Structure

No Claude Code plugin packaging. No `.claude-plugin/`, `plugin.json`, or
`marketplace.json`. The repository is a flat skills directory.

```
compose-multiplatform-skills/
├── skills/
│   └── compose-architecture/
│       ├── SKILL.md
│       └── references/
│           ├── architecture.md      # state owner selection, domain layer, module rules (MVI-only)
│           ├── mvi.md               # Event/State/Effect 3-type pattern + examples
│           ├── state-modeling.md    # forms/calculators, derived state, avoiding duplication
│           ├── clean-code.md        # disciplined vs bloated vs overengineered MVI
│           └── anti-patterns.md     # cross-cutting anti-patterns (MVVM references removed)
├── docs/
│   └── superpowers/specs/
├── README.md
└── LICENSE
```

## Activation

Auto-triggering, superpowers-style. The frontmatter `description` states the
trigger conditions so Claude activates the skill when relevant work is detected —
no explicit invocation required.

```yaml
---
name: compose-architecture
description: Use when designing or refactoring Compose/CMP screen architecture,
  modeling MVI state, choosing a state owner, or fixing architecture anti-patterns.
---
```

## Content Approach

Content is **adapted and refined** from the five Meet-Miyani source references
(`architecture.md`, `mvi.md`, `mvvm.md`, `clean-code.md`, `anti-patterns.md`),
not copied verbatim. Adaptation work:

- Restructure and compress for the superpowers layout.
- Strip all MVVM branches; reframe shared architecture content as MVI-only.
- Remove the centralized Quick Routing table (a Meet-Miyani artifact needed
  only because 40 references lived in one skill).
- Reorganize the five sources into the five references listed above (the
  `mvvm.md` source is dropped; `architecture.md` state-modeling content is
  split into a dedicated `state-modeling.md`).

## SKILL.md Shape (Strong Enforcement)

superpowers-style strong enforcement: checklist, `HARD-GATE` tags, "You MUST"
directives, and a Red Flags table.

```
---
name: compose-architecture
description: <see Activation>
---

# Compose Multiplatform Architecture (MVI)

<HARD-GATE>
- No business logic inside composables.
- Do not write screen code before deciding the state owner.
- Respect an existing project's MVI conventions — no forced migration.
</HARD-GATE>

## Checklist   (create a todo per item)
1. Read existing code conventions (base class, naming, layout).
2. Identify the concern (state owner / MVI contract / anti-pattern).
3. Apply Core Rules.
4. Load the relevant reference when deeper guidance is needed.
5. Check against the anti-patterns.
6. Write the minimal correct solution (no overengineering).

## Core Rules
### MVI 3-type
Event/State/Effect. Event is the only input; single onEvent() entry point...
→ full pattern & examples: references/mvi.md

### Choosing a state owner
[state owner selection table]
→ domain layer & module rules: references/architecture.md

### State immutability
data class + immutable collections to preserve Compose skipping...
→ forms & derived-state depth: references/state-modeling.md

### Avoiding overengineering
→ disciplined vs bloated vs overengineered MVI: references/clean-code.md

## Red Flags  (STOP signals)
[table: business logic in composables / god-ViewModel / duplicated derived
state / one-off events stored as consumable state / ...]
→ full table: references/anti-patterns.md
```

## Reference Linking

**Inline contextual pointers.** Each Core Rule points to its relevant reference
right where the rule is stated (`→ references/x.md`). No centralized routing
table. References may also cross-link each other where a concept spans files.

## Out of Scope (future skills, not this design)

- Other CMP domains: navigation, networking, persistence, DI, async, UI,
  animation, cross-platform, performance, testing, build.
- Any plugin/marketplace packaging.
- MVVM support.
