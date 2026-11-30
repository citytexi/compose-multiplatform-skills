# Skill stances

Read this before adding content to a skill, or when judging whether a library
belongs in one.

Each skill commits to one default instead of surveying options, so an agent
using it gets a single answer. An excluded library appears only where the table
below allows it: as a migration path, or named once as out of scope. A skill
whose stance changes is a major version bump (see the `git-flow` skill).

| Skill | Stance |
|---|---|
| `compose-architecture` | **MVI only.** MVVM is excluded on purpose — no `mvvm.md`, no "MVI vs MVVM" comparison. Orbit is documented as one MVI implementation. |
| `compose-di` | **Koin is the default.** Koin Annotations layers compile-time safety on it; Metro is the compile-time alternative. **Hilt is excluded** (Android-only). |
| `compose-async` | Structured concurrency always, `GlobalScope` banned. StateFlow = UI state, `Channel(BUFFERED)` = one-off effects, SharedFlow = fan-out. `stateIn(scope, WhileSubscribed(5_000), initial)` declared once. Turbine for Flow tests. |
| `compose-networking` | **Ktor client only** — **Retrofit is excluded** (JVM/Android-only), Ktor server is out of scope. One injected `HttpClient`; DTOs never escape the data layer; every request returns sealed `NetworkResult<T>` via `safeRequest` (status-based, `expectSuccess = false`) or `safeCall` (exception-based). kotlinx.serialization with `ignoreUnknownKeys`. |
| `compose-persistence` | **Room 3 (`androidx.room3`, package `androidx.room3.*`) is the single local-database default.** SQLDelight is named once, in the router intro, as the right call for the targets Room 3 dropped (`iosX64`/`macosX64`/`mingwX64`/`tvosX64`/`watchosX64`) or a non-SQLite dialect — otherwise excluded. DataStore for key-value and typed settings; Paging 3 for large lists. **SharedPreferences is excluded** (Android-only) and appears only as a migration path. |

Banned-term greps are per file, not global. `compose-navigation` says "Hilt is
Android-only and is out of scope for this library" on purpose, so that file's
expected `hilt` count is 1, not 0.
