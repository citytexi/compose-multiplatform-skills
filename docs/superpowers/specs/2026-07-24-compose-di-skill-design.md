# Design: compose-di Skill

**Date:** 2026-07-24
**Status:** Approved
**Author:** citytexi

## Summary

Second skill in the Compose Multiplatform skills library: `compose-di`, covering
dependency injection for CMP apps. It follows the exact structure established by
the first skill (`compose-architecture`): a strong-enforcement `SKILL.md` router
plus focused `references/` files, auto-triggering, inline contextual pointers
(no Quick Routing table), content adapted from the Meet-Miyani knowledge base
and refreshed with current library versions.

## Scope

**In scope:** dependency injection for Compose Multiplatform using three
libraries — **Koin** (runtime DSL), **Koin Annotations** (KSP compile-safe layer
on Koin), and **Metro** (compile-time graph DI for KMP).

**Hilt is excluded.** Hilt is Android-only and does not support non-Android CMP
targets, so it is out of scope for this skill.

## Default Recommendation

**Koin is the default DI for CMP.** It is mature, first-class on all CMP targets,
and low-ceremony. Positioning:

- **Koin** — default. Runtime DSL modules; `koin-compose` for Compose/CMP.
- **Koin Annotations** — layer Koin users adopt for compile-time safety (KSP
  code generation + the Koin compiler plugin verifying the graph at build time).
- **Metro** — the compile-time alternative when a team wants full build-time
  graph validation without KAPT/KSP, or is migrating from Dagger/Anvil/
  kotlin-inject. Newer and less battle-tested than Koin.

## Repository Structure

Mirrors `compose-architecture`. No plugin packaging.

```
skills/compose-di/
├── SKILL.md
└── references/
    ├── di-concepts.md        # framework-agnostic: constructor injection, interface binding,
    │                         #   scoping principles, module organization, testing/verification
    ├── koin.md               # runtime DSL: module/single/factory/viewModel/scope, koin-compose,
    │                         #   koinInject/koinViewModel, startKoin/KoinApplication
    ├── koin-annotations.md   # KSP: @Module/@ComponentScan/@Single/@Factory/@KoinViewModel,
    │                         #   koin-ksp-compiler, compile-time verification
    └── metro.md              # compile-time graph: @DependencyGraph/@Inject/@Provides/@Binds/
                              #   @ContributesTo/@ContributesBinding, scopes, assisted injection
```

## Current Library Versions (as of 2026-07-24)

Recorded for accuracy; the implementation must re-verify on Maven Central and add
a "verify latest" comment per the dependency-verification rule.

| Library | Group | Version |
|---|---|---|
| Koin | `io.insert-koin` (via `koin-bom`) | 4.2.2 |
| Koin Annotations | `io.insert-koin:koin-annotations` + `koin-ksp-compiler` | 2.3.0 |
| Metro | `dev.zacsweers.metro` (Gradle compiler plugin + `runtime`) | 1.3.2 |

Key coordinates:
- Koin CMP: `koin-core`, `koin-compose`, `koin-compose-viewmodel`,
  `koin-compose-viewmodel-navigation`; Android extras: `koin-android`,
  `koin-androidx-compose`.
- Koin Annotations: `io.insert-koin:koin-annotations`,
  `io.insert-koin:koin-ksp-compiler` (KSP).
- Metro: applied as a Kotlin compiler plugin (`plugins { id("dev.zacsweers.metro") }`);
  verify runtime artifact coordinates during implementation.

## Activation

Auto-triggering, superpowers-style.

```yaml
---
name: compose-di
description: Use when setting up or refactoring dependency injection in a Compose
  Multiplatform app — choosing between Koin, Koin Annotations, and Metro; writing
  modules or graphs; injecting ViewModels; or scoping dependencies.
---
```

## Content Approach

Adapted and refined from the Meet-Miyani sources (`dependency-injection.md`,
`koin.md`) plus current official docs for Koin Annotations and Metro (Metro has
no Meet-Miyani source — authored fresh from its documentation). Adaptation work:

- Drop all Hilt content and the "Hilt vs Koin" framing; replace with a
  Koin/Koin-Annotations/Metro decision table.
- Refresh all version numbers and coordinates to the table above.
- Remove foreign links to non-existent files (`navigation-2-di.md`,
  `navigation-3-di.md`, `hilt.md`, etc.); repoint to in-skill files or convert
  to prose.
- Author `metro.md` fresh from Metro's documentation.
- Keep CMP-first: `commonMain` package selection is the primary path; Android
  specifics are secondary notes.

## SKILL.md Shape (Strong Enforcement)

Same style as `compose-architecture`: `<HARD-GATE>`, a Checklist ("create a todo
per item"), Core Rules with inline `→ references/x.md` pointers, and a Red Flags
table. Additionally includes a compact **framework decision table** (Koin vs
Koin Annotations vs Metro) since choosing the framework is the first DI decision.

Core Rules to cover inline:
- Constructor injection as the default; interface-to-implementation binding.
  → `references/di-concepts.md`
- Koin runtime DSL modules + `koinViewModel()` (default path).
  → `references/koin.md`
- Compile-time safety via Koin Annotations (KSP) or the Koin compiler plugin.
  → `references/koin-annotations.md`
- Metro as the compile-time graph alternative.
  → `references/metro.md`

Red Flags (DI-specific): field injection over constructor injection; depending on
concrete classes instead of interfaces; god-module with everything as `single`;
`startKoin` called more than once / not at app entry; leaking DI framework types
into domain; no graph verification test (Koin `verify()` / build-time check).

## Reference Linking

Inline contextual pointers at each Core Rule. No Quick Routing table. Cross-links
between reference files resolve only to the four in-skill files.

## Out of Scope (future skills)

- Hilt (Android-only).
- Navigation-specific DI integration (belongs to a future `compose-navigation`
  skill) — mention `koinViewModel()` usage but do not document Nav 2/Nav 3 wiring.
- Other CMP domains.
- Plugin/marketplace packaging.
