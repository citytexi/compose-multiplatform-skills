# Design: compose-navigation Skill

**Date:** 2026-07-31
**Status:** Approved
**Author:** citytexi

## Summary

Fifth skill in the Compose Multiplatform skills library: `compose-navigation`,
covering in-app navigation with Navigation 3. It follows the conventions in
`CLAUDE.md`: a strong-enforcement `SKILL.md` router plus focused `references/`,
auto-triggering, inline contextual pointers (no Quick Routing table), content
adapted from the Meet-Miyani sources and verified against the official
Navigation 3 documentation and the two recipe repositories.

## Scope

**In scope:** Navigation 3 in a CMP app — route keys and back stack ownership,
back stack persistence across configuration change and process death,
`NavDisplay` configuration and entry decorators, the MVI effect boundary,
scenes and adaptive layouts, scene decorators, transitions, top-level tabs with
per-tab back stacks, conditional navigation flows, returning results between
screens, ViewModel scoping and retention, deep links with per-target entry
points, and modularized entry providers wired with Koin or Metro.

**Nav 2 is kept to a minimum** — one reference holding the working set needed to
operate inside an existing `NavHost`/`NavController` codebase, plus the
Nav 2 → Nav 3 migration path. Nav 2 is not deprecated and migration is optional.
This mirrors `compose-di`, which commits to Koin as the default while
documenting Metro as the alternative.

**Excluded — Android-only:** Fragment/View interop, dynamic feature module
navigation, and `Parcelable` back stacks. A CMP skill must not teach APIs that
cannot compile in `commonMain`.

**Excluded — repository stance:** Hilt wiring. `compose-di` excludes Hilt, and
this skill keeps that line; `di-modularization.md` names the exclusion once in
prose and moves on.

**Excluded — other libraries:** Voyager, Decompose, Appyx, and other
third-party navigation libraries. They are candidates for their own skills.

## Opinionated Defaults

- **Navigation 3 is the default for new CMP code.** The back stack is state the
  route layer owns; `NavDisplay` renders it. This aligns with the MVI stance in
  `compose-architecture`, where state ownership is explicit.
- **The ViewModel emits a semantic `Effect`; the route layer mutates the back
  stack.** The back stack and any `NavController` never enter a ViewModel or a
  leaf composable.
- **Navigation never happens during composition.** Back stack mutation belongs
  in an effect handler or an event callback, guarded with `dropUnlessResumed`
  where a double tap could double-navigate.
- **Both entry decorators are always installed** —
  `rememberSaveableStateHolderNavEntryDecorator()` and
  `rememberViewModelStoreNavEntryDecorator()`. Omitting either silently loses
  `rememberSaveable` state or leaks ViewModels.
- **Results are never round-tripped through route arguments.** Pick one of the
  three documented result channels and state its durability.
- **Feature modules contribute their own entries.** The app module aggregates;
  it does not enumerate every destination.
- **Respect an existing Nav 2 codebase.** Do not force a migration.

## Artifact Coordinates (verified 2026-07-31)

Re-verify during implementation and add a `// verify latest` comment in every
dependency block.

| Artifact | Targets | Latest stable |
|---|---|---|
| `androidx.navigation3:navigation3-runtime` | Android, desktop, iOS, JS, Wasm, native | 1.1.5 |
| `androidx.navigation3:navigation3-ui` | **Android + `jvmstubs` + `linuxx64stubs` only** | 1.1.5 |
| `org.jetbrains.androidx.navigation3:navigation3-ui` | all CMP targets | 1.1.1 |
| `org.jetbrains.androidx.lifecycle:lifecycle-viewmodel-navigation3` | all CMP targets | 2.11.0 |
| `androidx.lifecycle:lifecycle-viewmodel-navigation3` | Android, desktop, iOS (KMP from 2.11.0) | 2.11.0 |
| `org.jetbrains.compose.material3.adaptive:adaptive-navigation3` | all CMP targets | 1.3.0-beta02 |
| `org.jetbrains.androidx.navigation:navigation-compose` (Nav 2) | all CMP targets | 2.9.2 |
| `com.github.terrakok:navigation3-browser` (third-party, web history) | Web | 1.1.0 |

**The correction this skill must carry:** `androidx.navigation3:navigation3-ui`
publishes only Android plus `jvmstubs` and `linuxx64stubs` variants. Its
non-Android targets are stubs and do not function. In a CMP project the
`NavDisplay` layer must come from
`org.jetbrains.androidx.navigation3:navigation3-ui`. The runtime artifact
(`navigation3-runtime`) is genuinely multiplatform on the androidx coordinates,
which makes the asymmetry easy to miss. Neither Meet-Miyani source records this.

Package names are identical across both publishers
(`androidx.navigation3.runtime.*`, `androidx.navigation3.ui.*`), so only the
Gradle coordinates differ — another reason the mistake is easy to make and
worth a HARD-GATE line.

## Repository Structure

Mirrors the prior skills. No plugin packaging.

```
skills/compose-navigation/
├── SKILL.md
└── references/
    ├── nav3-core.md            # building blocks, route keys, back stack creation and
    │                           #   persistence (incl. SavedStateConfiguration on non-JVM),
    │                           #   NavDisplay config, entry decorators, MVI effect
    │                           #   boundary, back stack manipulation patterns
    ├── scenes-animations.md    # Scene/SceneStrategy, dialog and bottom sheet, Material
    │                           #   adaptive list-detail and supporting pane, custom
    │                           #   scenes, strategy chaining, scene decorators,
    │                           #   global/per-entry/conditional transitions, predictive back
    ├── tabs-flows.md           # top-level tabs, per-tab back stacks, NavigationState and
    │                           #   Navigator, conditional navigation (auth, onboarding)
    ├── results-scoping.md      # returning results three ways, entry-scoped ViewModels,
    │                           #   shared ViewModel decorator, retain
    ├── deeplinks-platform.md   # URI→NavKey matching, synthetic back stacks, per-target
    │                           #   registration (Android, iOS, desktop, web)
    ├── di-modularization.md    # api/impl split, entry builder aggregation, Koin
    │                           #   navigation DSL, Metro graph contribution
    └── nav2-migration.md       # Nav 2 working set for existing codebases, Nav 2 → Nav 3
                                #   concept mapping and migration steps
```

Housekeeping: add a row to the README Skills table and remove `navigation` from
the README Roadmap.

## Activation

Auto-triggering, superpowers-style.

```yaml
---
name: compose-navigation
description: Use when adding or reviewing navigation in a Compose Multiplatform
  app — defining Nav 3 route keys and back stack, configuring NavDisplay, scenes and
  adaptive layouts, tabs with multiple back stacks, returning results between screens,
  deep links per platform, wiring navigation with Koin or Metro, or working in an
  existing Nav 2 codebase.
---
```

## SKILL.md Shape (Strong Enforcement)

Per `CLAUDE.md`: `<HARD-GATE>`, `## Checklist` ("create a todo per item"),
`## Core Rules` with inline `→ references/x.md` pointers, `## Red Flags — STOP`
table. No Quick Routing.

H1: `# Compose Multiplatform Navigation (Nav 3)`

### HARD-GATE

- CMP: `NavDisplay` comes from
  `org.jetbrains.androidx.navigation3:navigation3-ui`. NEVER put
  `androidx.navigation3:navigation3-ui` in `commonMain` — its non-Android
  targets are stubs.
- NEVER pass the back stack (or a `NavController`) into a ViewModel or a leaf
  composable.
- NEVER navigate during composition — navigate from `LaunchedEffect` or an
  event callback.
- ALWAYS pass `onBack`, AND both entry decorators (saveable state holder +
  ViewModel store).
- Persisted back stacks on non-JVM targets REQUIRE `SavedStateConfiguration`
  with every `NavKey` subclass registered polymorphically.
- Respect an existing Nav 2 codebase — do NOT force a migration.

### Checklist

Six items: read the existing navigation code (which library, where the back
stack lives, how effects reach it) → identify the concern → apply the Core
Rules → load the relevant reference → check against the Red Flags table →
confirm every back stack mutation sits in an effect handler or event callback.

### Core Rules

Eight rules across seven references; `nav3-core.md` carries two.

- **Route keys and back stack ownership** — `@Serializable` keys implementing
  `NavKey`, one `SnapshotStateList` owned by the route layer, persisted with
  `rememberNavBackStack`. → `references/nav3-core.md`
- **The MVI boundary** — the ViewModel emits a semantic `Effect`; the route
  layer translates it into `backStack.add` / `removeLastOrNull`.
  → `references/nav3-core.md`
- **Scenes decide layout** — entries opt into a scene through metadata;
  strategies chain with `then` and fall back to single pane.
  → `references/scenes-animations.md`
- **A tab is a back stack** — top-level destinations keep their own stacks so
  switching tabs preserves history. → `references/tabs-flows.md`
- **Results do not travel in route arguments** — choose one of event, state, or
  serializable state, and know what each survives.
  → `references/results-scoping.md`
- **Deep links are parsed in `commonMain`, registered per target** — build a
  synthetic back stack so Up behaves correctly.
  → `references/deeplinks-platform.md`
- **Features contribute their entries** — the app module aggregates entry
  builders rather than enumerating destinations.
  → `references/di-modularization.md`
- **Nav 2 is for existing codebases** — the working set plus the migration path.
  → `references/nav2-migration.md`

### Red Flags — STOP

Twelve rows, navigation-specific:

| Smell | Fix |
|---|---|
| `androidx.navigation3:navigation3-ui` in `commonMain` | Use `org.jetbrains.androidx.navigation3:navigation3-ui` |
| Back stack or `NavController` held by a ViewModel | ViewModel emits an `Effect`; the route layer navigates |
| `backStack.add(...)` in a composable body | Move into `LaunchedEffect` or an event callback |
| `NavDisplay` without `onBack` | System back does nothing — always provide it |
| Missing entry decorators | Install both saveable-state and ViewModel-store decorators |
| Persisted back stack on iOS/JS/Wasm without `SavedStateConfiguration` | Register every `NavKey` subclass polymorphically |
| String routes | `@Serializable` key types implementing `NavKey` |
| Tab switch rebuilds the tab's stack | Per-tab back stacks, or a documented root-swap tradeoff |
| Result passed back by navigating to the caller with new arguments | Pick a result channel from `results-scoping.md` |
| Deep link pushes a single destination | Build a synthetic back stack so Up works |
| App module enumerates every `entry<...>` | Feature-contributed entry builders |
| Nav 2 chosen for new CMP code | Nav 3 unless the codebase is already Nav 2 |

## Reference Content

### `nav3-core.md`

Building-block table (`NavKey`, `NavEntry`, `NavDisplay`, `Scene` /
`SceneStrategy`, `NavEntryDecorator`) and the data flow from back stack mutation
through `NavDisplay` to a rendered scene. Dependency block showing CMP and
Android-only coordinates side by side with the stub warning. Route definitions
as a `@Serializable sealed interface AppRoute : NavKey`. Back stack creation in
three tiers — `remember { mutableStateListOf(...) }` for prototypes,
`rememberNavBackStack(start)` on JVM/Android, and
`rememberNavBackStack(config, start)` with a `SavedStateConfiguration` whose
`serializersModule` registers `polymorphic(NavKey::class) { subclass(...) }` for
non-JVM targets. Full `NavDisplay` configuration. Both entry-provider forms: the
`when (key)` + `NavEntry(key)` form and the `entryProvider { entry<T> { } }`
DSL. What each decorator preserves. The MVI boundary with an effect collector.
`dropUnlessResumed` to stop double navigation. A back stack manipulation
cookbook: forward, back, replace-duplicate, synthetic stack, root swap.

### `scenes-animations.md`

What a `Scene` decides and the implicit single-pane fallback. Built-in dialog
scene; bottom sheet with a note on whether the current version ships one or the
recipe supplies a custom strategy — to be confirmed against the version pinned
at implementation time. Material adaptive list-detail and supporting pane via
`org.jetbrains.compose.material3.adaptive:adaptive-navigation3`, including
`listPane(detailPlaceholder = ...)` and `detailPane()` metadata. Writing a
custom `Scene`/`SceneStrategy`: the calculation entry point, the entries and
previous entries it receives, and metadata-based opt-in. Strategy chaining with
`then` and first-match-wins. Scene decorators for shared chrome such as top app
bars and navigation bars. Transitions: `transitionSpec`, `popTransitionSpec`,
`predictivePopTransitionSpec`; per-entry overrides composed as metadata; and
conditional transitions selected from the initial/target key pair.

### `tabs-flows.md`

Defining the top-level key set and hosting `NavDisplay` inside a navigation
scaffold. The single-stack root-swap pattern with its tradeoff stated: simple,
but per-tab history is lost. The per-tab back stack pattern — a map from
top-level key to its own `SnapshotStateList`, the back-handling rule (exhaust
the current tab's stack, then decide whether Back leaves the tab), and
restoration after configuration change and process death. Collecting the rules
into a `@Stable NavigationState` plus a `Navigator`, and injecting the
`Navigator`. Conditional navigation for auth and onboarding: swapping the stack
when the condition flips, and removing the login destination after success.

### `results-scoping.md`

The rule first: results do not round-trip through route arguments. Then the
three channels — an event channel (one-shot, does not survive process death), a
`CompositionLocal` result store (survives configuration change, not process
death), and serializable saved state (survives process death) — with a
comparison table and a selection rule. Why entry-scoped ViewModels are the
default, and passing key arguments with `koinViewModel { parametersOf(key.id) }`.
Sharing a ViewModel across entries with a custom decorator, and when not to.
`retain` for keeping values alive while an entry sits on the back stack, plus
writing a custom `NavEntryDecorator`.

### `deeplinks-platform.md`

Navigation 3 has no deep link API; the app owns parsing. A `commonMain` pattern
matcher producing a `NavKey`, and a synthetic back stack builder so Up behaves
correctly. Per-target registration: Android intent filters and `Intent.data`;
iOS URL schemes, Universal Links, and the `openURL` entry point; desktop
protocol handlers and single-instance argument forwarding; web browser history
synchronized with the back stack. `com.github.terrakok:navigation3-browser` is
labeled third-party, with a sketch of the same integration written by hand. Cold
start versus warm start, and setting the stack before first composition.

### `di-modularization.md`

The problem: an app module that knows every entry defeats feature
modularization. The api/impl split — `NavKey` types in `api`, screens,
ViewModels, and the entry builder in `impl`. Pattern one: entry builder
extension functions aggregated by the app module. Pattern two: Koin's
`navigation<Route> { }` DSL with `koinEntryProvider()`, where the app module
enumerates nothing, plus `koinViewModel { parametersOf(...) }` for key
arguments. Pattern three: Metro graph contribution. Scoping caution: the back
stack belongs to composition, and an injected `Navigator` only references it.
Hilt is named once as out of scope. References to `compose-di` and
`compose-architecture` are prose, never links.

### `nav2-migration.md`

The Nav 2 working set for an existing codebase: `rememberNavController`,
`NavHost`, `composable<T>`, `toRoute()`, `navigate` / `popBackStack` /
`navigateUp`, `popUpTo` and `launchSingleTop`, nested graphs, tabs with
`saveState`/`restoreState`, results through `savedStateHandle`, and
`navDeepLink`. The CMP coordinate is
`org.jetbrains.androidx.navigation:navigation-compose`. String routes are
legacy; type-safe routes are the default. Then the Nav 2 → Nav 3 concept
mapping table and migration steps: start with leaf screens, move graph-scoped
ViewModels last, run both libraries side by side during the transition, and
convert effect handlers one screen at a time. Nav 2 is not deprecated and
migration is optional.

## Content Approach

Adapted and corrected from the six Meet-Miyani sources (`navigation.md`,
`navigation-2.md`, `navigation-2-di.md`, `navigation-3.md`,
`navigation-3-di.md`, `navigation-migration.md`), and cross-checked against
`https://github.com/android/nav3-recipes`,
`https://github.com/terrakok/nav3-recipes`, and
`https://developer.android.com/guide/navigation`. Adaptation work:

- Re-split six sources into the seven references above. The two DI sources
  collapse into one `di-modularization.md` once Hilt is dropped; four Nav 3
  concern areas (scenes, tabs, results, deep links) are promoted out of the
  single 229-line `navigation-3.md`.
- Add what the sources omit but the recipes demonstrate: returning results,
  `retain`, scene decorators, conditional transitions, conditional navigation,
  shared ViewModel decorators, and per-tab back stacks.
- Replace the prose-only mention of non-JVM serialization with working
  `SavedStateConfiguration` code — this is the most common CMP-specific failure.
- Record the `navigation3-ui` publisher asymmetry, which neither source has.
- Compress the Nav 2 material to a single working-set reference and fold the
  migration content in beside it.
- Verify every API against the pinned version's documentation rather than
  copying from the sources; correct what is wrong.
- Cross-skill references (`compose-di`, `compose-architecture`, `compose-async`)
  become prose, never `.md` links.

## Acceptance Checks

The deliverable is Markdown, so each task's tests are shell assertions. Every
task runs them and confirms the expected output before committing.

```bash
head -1 skills/compose-navigation/SKILL.md            # "# Compose Multiplatform Navigation (Nav 3)"
grep -ic 'hilt' skills/compose-navigation/SKILL.md                          # expect 0
grep -ic 'hilt' skills/compose-navigation/references/di-modularization.md   # expect 1
grep -c 'Quick Routing' skills/compose-navigation/SKILL.md                  # expect 0
grep -c 'HARD-GATE' skills/compose-navigation/SKILL.md                      # expect 2
grep -c '## Checklist' skills/compose-navigation/SKILL.md                   # expect 1
grep -c '## Core Rules' skills/compose-navigation/SKILL.md                  # expect 1
grep -c '## Red Flags' skills/compose-navigation/SKILL.md                   # expect 1

# every markdown link resolves inside this skill
grep -ohE '\]\([^)]+\.md[^)#]*' skills/compose-navigation/SKILL.md skills/compose-navigation/references/*.md \
  | sed -E 's/\]\(//' \
  | grep -vE '^(references/)?(nav3-core|scenes-animations|tabs-flows|results-scoping|deeplinks-platform|di-modularization|nav2-migration)\.md$' \
  || echo "ALL LINKS IN-SKILL"

# coordinate trap must not regress
grep -rn 'androidx.navigation3:navigation3-ui' skills/compose-navigation/   # only in a warning, never in a commonMain block
grep -c 'org.jetbrains.androidx.navigation3' skills/compose-navigation/references/nav3-core.md  # >= 1

# no placeholders
grep -rniE 'TBD|TODO|similar to (the )?above' skills/compose-navigation/    # expect 0
```

The final task also runs a repository-wide cross-link resolution loop.

## Execution

`superpowers:subagent-driven-development` — a fresh implementer per task, a
reviewer after each, and a whole-branch review at the end. That route caught
real defects in `compose-networking` that the single-agent route did not.

Branch `compose-navigation-skill`, one commit per task, then push →
`gh pr create` → `gh pr merge --merge --delete-branch`.

Deferred to the plan, not fixed here:

- Exact version pins, re-verified at implementation time against the table above.
- Whether the pinned version ships a bottom sheet scene strategy or the recipe
  supplies a custom one.
- Target length per reference: 150–260 lines, matching the existing skills.

## Out of Scope (future skills)

- Fragment/View interop, dynamic feature modules, `Parcelable` back stacks —
  Android-only.
- Hilt wiring — repository stance.
- Voyager, Decompose, Appyx, and other third-party navigation libraries.
- Screen UI itself: scaffold layout, Material components, and animation design
  beyond navigation transitions — future `compose-ui` and `compose-animation`.
- Persistence, paging, performance, testing, cross-platform, and build — the
  remaining roadmap domains.
- Plugin/marketplace packaging.
