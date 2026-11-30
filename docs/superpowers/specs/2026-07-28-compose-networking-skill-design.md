# Design: compose-networking Skill

**Date:** 2026-07-28
**Status:** Approved
**Author:** citytexi

## Summary

Fourth skill in the Compose Multiplatform skills library: `compose-networking`,
covering HTTP networking with the Ktor client. It follows the conventions in
`CLAUDE.md`: a strong-enforcement `SKILL.md` router plus focused `references/`,
auto-triggering, inline contextual pointers (no Quick Routing table), content
adapted from the Meet-Miyani sources and verified against the official Ktor
documentation.

## Scope

**In scope:** the Ktor client in a CMP app — dependencies and platform engines,
`HttpClient` configuration, DTO/serialization, the API service and repository
layers, error handling, auth (bearer tokens with refresh), realtime
(WebSockets, SSE), and testing with `MockEngine`.

**Retrofit is excluded entirely** — it is JVM/Android-only, so it has no place
in a CMP skill. The skill does not mention it, mirroring the exclusion of Hilt
from `compose-di`.

**Ktor server is out of scope.** This skill is client-side only.

## Opinionated Defaults

- **Ktor client is the only path.** No alternative HTTP client is documented.
- **`sealed NetworkResult<T>`** is the result model. A `safeRequest` wrapper
  catches and classifies exceptions into typed variants; repositories return
  the sealed type rather than throwing. It maps directly onto MVI state.
- **kotlinx.serialization** for JSON, configured with `ignoreUnknownKeys = true`.
- **DTOs are not domain models.** Mappers live at the data boundary; the domain
  layer never sees a `@Serializable` DTO.
- **One `HttpClient` instance**, created once and injected — never constructed
  per request or per repository.

## Current Version (as of 2026-07-28)

Verify on Maven Central during implementation and add a `// verify latest`
comment in every dependency block.

| Library | Coordinates | Version |
|---|---|---|
| Ktor client | `io.ktor:ktor-client-core` (+ engines, plugins) | 3.5.1 |

Engine artifacts to document (verify each against the Ktor docs during
implementation — do not assume from the source file):

| Target | Engine artifact |
|---|---|
| Android | `ktor-client-okhttp` or `ktor-client-android` |
| JVM / desktop | `ktor-client-okhttp` or `ktor-client-cio` |
| iOS / macOS | `ktor-client-darwin` |
| JS / Wasm | `ktor-client-js` |

Plugin artifacts: `ktor-client-content-negotiation`,
`ktor-serialization-kotlinx-json`, `ktor-client-logging`, `ktor-client-auth`,
`ktor-client-websockets`, `ktor-client-mock` (test).

## Repository Structure

Mirrors the prior skills. No plugin packaging.

```
skills/compose-networking/
├── SKILL.md
└── references/
    ├── client-setup.md      # dependencies, per-platform engines, HttpClient config
    │                        #   (ContentNegotiation, Logging, timeouts, defaultRequest)
    ├── data-layer.md        # @Serializable DTOs, DTO→domain mappers, API service layer,
    │                        #   repository pattern, type-safe Resources
    ├── error-handling.md    # sealed NetworkResult, safeRequest wrapper, exception
    │                        #   classification, plugin composition, debug vs prod logging
    ├── auth-realtime.md     # Bearer auth + refresh, isolated refresh client,
    │                        #   WebSockets, Server-Sent Events
    └── testing-di.md        # MockEngine testing, DI integration
```

## Activation

Auto-triggering, superpowers-style.

```yaml
---
name: compose-networking
description: Use when adding or reviewing HTTP networking in a Compose Multiplatform
  app — configuring the Ktor client and platform engines, modeling DTOs and mappers,
  writing API service or repository code, handling network errors, wiring bearer-token
  auth, WebSockets or SSE, or testing with MockEngine.
---
```

## Content Approach

Adapted and refined from the four Meet-Miyani sources (`networking-ktor.md`,
`networking-ktor-architecture.md`, `networking-ktor-auth.md`,
`networking-ktor-testing.md`). Adaptation work:

- Re-split the four sources into the five references above; the 270-line
  `networking-ktor.md` splits into `client-setup.md` and `data-layer.md`.
- Refresh coordinates and versions to Ktor 3.5.1; verify engine and plugin
  artifact names against the official Ktor documentation before writing them.
- Commit to the `sealed NetworkResult<T>` default where the source presents a
  choice of result wrappers; document the alternative in one sentence at most.
- Remove foreign links to files outside this skill; cross-skill references
  (DI wiring → `compose-di`, MVI state mapping → `compose-architecture`,
  coroutine/Flow mechanics → `compose-async`) become prose, never `.md` links.

## SKILL.md Shape (Strong Enforcement)

Per `CLAUDE.md`: `<HARD-GATE>`, `## Checklist` ("create a todo per item"),
`## Core Rules` with inline `→ references/x.md` pointers, `## Red Flags — STOP`
table. No Quick Routing.

Core Rules to cover inline:
- Client setup — one injected `HttpClient`, engine per platform source set,
  ContentNegotiation + kotlinx.serialization. → `references/client-setup.md`
- Data layer — `@Serializable` DTOs mapped to domain models at the boundary;
  service layer wraps endpoints; repository exposes domain types.
  → `references/data-layer.md`
- Error handling — every call goes through `safeRequest`; return
  `NetworkResult<T>`; classify exceptions rather than leaking Ktor types.
  → `references/error-handling.md`
- Auth and realtime — bearer tokens with `refreshTokens`, an isolated refresh
  client to avoid recursion; WebSocket/SSE session lifetimes.
  → `references/auth-realtime.md`
- Testing — `MockEngine` for deterministic tests; inject the engine.
  → `references/testing-di.md`

Red Flags (networking-specific): constructing `HttpClient` per request or per
repository; exposing DTOs above the data layer; leaking Ktor exceptions
(`ClientRequestException`) into the domain or UI; missing
`ignoreUnknownKeys`; logging bodies/tokens at production log level; refreshing
tokens with the same client that triggered the 401 (infinite recursion);
catching `Exception` around a request without rethrowing
`CancellationException`; hardcoding base URLs instead of `defaultRequest`;
testing against the live network instead of `MockEngine`.

## Reference Linking

Inline contextual pointers at each Core Rule. No Quick Routing table.
Cross-links resolve only to the five in-skill files.

## Out of Scope (future skills)

- Ktor server, Retrofit, and any non-Ktor HTTP client.
- Local persistence and caching (future persistence skill); this skill stops at
  the repository's network boundary.
- Paging (future skill).
- Navigation, UI, and the remaining roadmap domains.
- Plugin/marketplace packaging.
