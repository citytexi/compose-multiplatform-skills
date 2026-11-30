# Design: compose-async Skill

**Date:** 2026-07-24
**Status:** Approved
**Author:** citytexi

## Summary

Third skill in the Compose Multiplatform skills library: `compose-async`,
covering Kotlin Coroutines and Flow for CMP apps. It follows the structure of
the first two skills (`compose-architecture`, `compose-di`): a strong-enforcement
`SKILL.md` router plus focused `references/`, auto-triggering, inline contextual
pointers (no Quick Routing table), content adapted from the Meet-Miyani sources
(`coroutines-flow.md`, `coroutines-flow-advanced.md`) and refreshed against the
official kotlinx.coroutines documentation.

## Scope

**In scope:** Kotlin Coroutines and Flow as used in Compose Multiplatform — hot
streams, Flow operators, dispatchers, structured concurrency, exception
handling, cold→hot conversion, and advanced patterns (backpressure,
callbackFlow/channelFlow, concurrency primitives, testing).

**Complementary to `compose-architecture`.** That skill decides *where*
`StateFlow<State>` and `Channel<Effect>` live in an MVI screen; this skill covers
the coroutine *mechanics* behind them. Overlap is cross-referenced in prose (no
cross-skill markdown link), never duplicated.

## Opinionated Defaults

The skill takes firm stances (as `compose-architecture` is MVI-only and
`compose-di` defaults to Koin):

- Structured concurrency always; **`GlobalScope` is banned**.
- UI state → `StateFlow`; one-off events → `Channel`; fan-out signals → `SharedFlow`.
- Cold→hot exposure default: `stateIn(scope, SharingStarted.WhileSubscribed(5000), initial)`.
- Flow testing → **Turbine**.

## CMP Platform Caveats (first-class content)

- `Dispatchers.IO` exists on **JVM and Kotlin/Native** (Native since coroutines
  1.7.0) but **NOT on Kotlin/JS or Wasm**. For code in `commonMain` that must
  compile for JS/Wasm, avoid referencing `Dispatchers.IO` directly — inject the
  dispatcher (constructor param) or provide it via `expect/actual`, and fall back
  to `Dispatchers.Default` / `Dispatchers.Default.limitedParallelism(n)`. (The
  Meet-Miyani source's "all targets since 1.7" is inaccurate for JS/Wasm.)
- `Dispatchers.Main` needs platform artifacts (`kotlinx-coroutines-android` on
  Android; included on Darwin; Swing/JavaFX on desktop).
- Depend on `org.jetbrains.kotlinx:kotlinx-coroutines-core` in `commonMain`; the
  Kotlin/Native and JS targets pull their platform variants automatically.

## Current Versions (as of 2026-07-24)

Verify on Maven Central during implementation; add a `// verify latest` comment.

| Library | Coordinates | Version |
|---|---|---|
| Coroutines | `org.jetbrains.kotlinx:kotlinx-coroutines-core` | 1.11.0 (Kotlin 2.2.20 companion) |
| Coroutines (Android Main) | `org.jetbrains.kotlinx:kotlinx-coroutines-android` | 1.11.0 |
| Turbine (Flow test) | `app.cash.turbine:turbine` | verify latest (~1.2.x) |
| Coroutines test | `org.jetbrains.kotlinx:kotlinx-coroutines-test` | 1.11.0 |

## Repository Structure

Mirrors the prior skills. No plugin packaging.

```
skills/compose-async/
├── SKILL.md
└── references/
    ├── hot-streams.md         # StateFlow vs SharedFlow vs Channel — selection + config (replay, buffer, WhileSubscribed)
    ├── flow-operators.md      # operator quick reference: map/filter/transform/combine/zip/flatMapLatest/flatMapConcat/flatMapMerge/debounce/distinctUntilChanged
    ├── dispatchers-scopes.md  # Dispatchers (+ CMP caveats), structured concurrency, coroutine scopes, exception handling (try/catch, catch{}, CoroutineExceptionHandler, SupervisorJob)
    ├── statein-sharein.md     # cold→hot conversion, SharingStarted policies, WhileSubscribed(5000), initial value
    └── advanced.md            # backpressure/buffering, callbackFlow & channelFlow, Mutex/Semaphore/atomics, Turbine testing
```

## Activation

Auto-triggering, superpowers-style.

```yaml
---
name: compose-async
description: Use when writing or reviewing Kotlin Coroutines and Flow in a Compose
  Multiplatform app — choosing StateFlow/SharedFlow/Channel, applying Flow operators,
  picking dispatchers, structuring concurrency and exception handling, converting
  cold flows to hot with stateIn/shareIn, or testing flows.
---
```

## Content Approach

Adapted and refined from the two Meet-Miyani sources plus the official
kotlinx.coroutines docs. Adaptation work:

- Split the two source files across the five topic references above.
- Refresh versions/coordinates to 1.11.0; add CMP dispatcher caveats prominently.
- Remove foreign links to non-existent files (`architecture.md`, `performance.md`,
  etc.); convert to prose (e.g. "see the compose-architecture skill") or repoint
  to in-skill files.
- Keep the opinionated defaults above explicit.

## SKILL.md Shape (Strong Enforcement)

Same style as prior skills: `<HARD-GATE>`, Checklist ("create a todo per item"),
Core Rules with inline `→ references/x.md` pointers, and a Red Flags table.

Core Rules to cover inline:
- Hot-stream selection (StateFlow / SharedFlow / Channel). → `references/hot-streams.md`
- Flow operators — prefer declarative operators over manual collection; `flatMapLatest`
  for restartable work. → `references/flow-operators.md`
- Dispatchers + structured concurrency + exception handling; inject dispatchers;
  CMP `Dispatchers.IO` caveat. → `references/dispatchers-scopes.md`
- Cold→hot with `stateIn`/`shareIn` and `WhileSubscribed(5000)`. → `references/statein-sharein.md`
- Advanced (backpressure, callbackFlow, primitives, Turbine testing). → `references/advanced.md`

Red Flags (async-specific): `GlobalScope`; swallowing `CancellationException`;
hardcoding `Dispatchers.IO` in `commonMain`; `SharingStarted.Eagerly`/`Lazily`
where `WhileSubscribed` belongs; collecting a Flow without a lifecycle-aware
collector; blocking calls inside a coroutine on the wrong dispatcher; unbounded
`Channel`/buffer causing memory growth; launching from a non-structured scope.

## Reference Linking

Inline contextual pointers at each Core Rule. No Quick Routing table. Cross-links
resolve only to the five in-skill files.

## Out of Scope (future skills)

- MVI/state-owner placement (lives in `compose-architecture`).
- Compose recomposition/performance specifics (future `compose-performance` skill).
- Networking/paging Flow usage (future data-layer skills).
- Plugin/marketplace packaging.
