---
name: compose-navigation
description: Use when adding or reviewing navigation in a Compose Multiplatform app — defining Nav 3 route keys and back stack, configuring NavDisplay, scenes and adaptive layouts, tabs with multiple back stacks, returning results between screens, deep links per platform, wiring navigation with Koin or Metro, or working in an existing Nav 2 codebase.
---

# Compose Multiplatform Navigation (Nav 3)

Navigation 3 is the default for new Compose Multiplatform code, because its state-owned back stack
fits this library's MVI stance: the back stack is Compose state that the route layer owns, and
`NavDisplay` renders it. ViewModels emit semantic effects and never touch the stack directly.
Nav 2 is covered only for work inside an existing Nav 2 codebase.

<non-negotiables>
- Take `NavDisplay` from `org.jetbrains.androidx.navigation3:navigation3-ui` on CMP, never putting
  `androidx.navigation3:navigation3-ui` in `commonMain`, because its non-Android targets are stubs
  that compile but do not function.
- Keep the back stack (or a `NavController`) in the route layer, where the `entry<Key>` lambda in
  `entryProvider` is the only place that touches it, never passing it into a ViewModel or a leaf
  composable, because state ownership stays explicit only while the route layer alone holds it.
- Navigate from an effect handler or an event callback, never from a composable body, because a
  body reruns on every recomposition and fires the navigation again.
- Pass `onBack` and install both entry decorators (saveable state holder + ViewModel store) — as
  `NavDisplay`'s `entryDecorators` on the `backStack` overload, or inside
  `rememberDecoratedNavEntries` on the `entries` overload, which has no `entryDecorators`
  parameter of its own — because without them system back does nothing and a screen silently
  loses state or leaks a ViewModel. Exception: the shared-ViewModel decorator from the
  results-scoping reference replaces the ViewModel-store one, not beside it.
- Register every `NavKey` subclass polymorphically in `SavedStateConfiguration` for a persisted
  back stack on a non-Android target, desktop JVM included, because a missing subclass fails at
  restore time, not build time.
- Respect an existing Nav 2 codebase and leave it on Nav 2, never forcing a migration, because
  Navigation 2 is not deprecated.
</non-negotiables>

## Checklist

Create a todo for each item and complete them in order:

1. Read the existing navigation code — which library, where the back stack lives, how effects
   reach it.
2. Identify the concern — core setup, scenes, tabs, results, deep links, modularization, or Nav 2.
3. Apply the Core Rules below.
4. Before writing or reviewing code from a rule, open the reference its pointer names.
5. Confirm every back stack mutation sits in an effect handler or an event callback.
6. Check the work against the non-negotiables and the Red Flags table.

## Core Rules

### Typed route keys
Model routes as a `@Serializable sealed interface AppRoute : NavKey`, one member per destination,
with primitive-only payloads, because a sealed set keeps `when` exhaustive and a key is an
address, not a data transfer object.
→ When defining route keys, read [references/nav3-core.md](references/nav3-core.md) — route keys, dependencies, and common mistakes.

### Back stack creation
The app owns `NavBackStack<NavKey>` as a `SnapshotStateList`; in `commonMain` create it
unconditionally with `rememberNavBackStack(navConfig, ...)`, because the no-config overload is
Android-only and lives in `androidMain`.
→ When creating the back stack or wiring `NavDisplay`, read [references/nav3-core.md](references/nav3-core.md) — back stack tiers, `SavedStateConfiguration`, `NavDisplay`, and entry decorators.

### The MVI boundary
The `entry<Key>` lambda defines the callbacks a Route composable receives; the Route collects
ViewModel state and maps each `Effect` to one, and leaf composables get only `state` and
`onEvent`, no navigation callback, because each layer then has one job.
→ When connecting a ViewModel to navigation, read [references/nav3-core.md](references/nav3-core.md) — the ViewModel/route/back-stack split.

### Entries opt into scenes
A `SceneStrategy` examines the entry list and claims a set or declines; entries opt in through
`metadata`, not branching inside the composable, because one screen then renders in any scene.
→ When adding a dialog, sheet, or adaptive layout, read [references/scenes-animations.md](references/scenes-animations.md) — scenes and adaptive layouts.

### Chain strategies most-specific first
Order scene strategies dialog and bottom sheet before an adaptive list-detail split, because
`NavDisplay` renders the first strategy that claims the entries.
→ When combining scene strategies, read [references/scenes-animations.md](references/scenes-animations.md) — chaining strategies.

### Set all three transition specs
Set `transitionSpec`, `popTransitionSpec`, and `predictivePopTransitionSpec`, because without the
third, predictive back falls back to the wrong preview.
→ When animating navigation, read [references/scenes-animations.md](references/scenes-animations.md) — transitions and per-entry overrides.

### A tab is a back stack
Root-swap a single stack only when every tab is one flat screen; once a tab can be navigated into,
give it its own `NavBackStack` behind a `NavigationState`/`Navigator` pair, because root swap
deletes a tab's history on every switch.
→ When adding tabs, read [references/tabs-flows.md](references/tabs-flows.md) — per-tab back stacks, the navigation bar, and common mistakes.

### Gate conditional flows above the destination
Gate a conditional flow (auth, a restricted step) above `NavDisplay` or by swapping the stack from
an effect handler, never by redirecting from inside the destination composable, because the
redirecting screen shows for a frame and Back can return to it.
→ When gating auth or a restricted step, read [references/tabs-flows.md](references/tabs-flows.md) — conditional flows.

### Results do not travel in route arguments
A `NavKey` carries data forward, never a result backward — pick an event channel for a one-shot
action, a state channel for a rendered value, or saved state when it must survive process death,
because returning through a key pushes a second copy of the caller.
→ When returning a result, read [references/results-scoping.md](references/results-scoping.md) — result channels and common mistakes.

### ViewModels are entry-scoped
ViewModels are entry-scoped by default; reach for `SharedViewModelStoreNavEntryDecorator` only
when two adjacent entries are genuinely one flow, because a shared owner makes one screen silently
depend on the other staying on the stack.
→ When two screens share a ViewModel, read [references/results-scoping.md](references/results-scoping.md) — ViewModel scoping and the shared-ViewModel decorator.

### Deep links are parsed in commonMain, registered per target
Write `parseDeepLink(uri): List<AppRoute>?` once in `commonMain`, returning the whole synthetic
stack (not a single destination) so Up and Back behave correctly; each platform only hands it the
URI, because Navigation 3 ships no deep-link API.
→ When adding a deep link, read [references/deeplinks-platform.md](references/deeplinks-platform.md) — URI parsing, the Android manifest intent filter plus `onNewIntent`, iOS `onOpenURL`, a desktop process argument, web history sync, and common mistakes.

### Features contribute their entries
A feature module exposes an `EntryProviderScope<NavKey>` extension that adds its own entries; the
app module calls it by name and never writes `entry<Details>` itself, because every `entry<...>`
is a compile-time dependency on that feature's implementation.
→ When modularizing navigation, read [references/di-modularization.md](references/di-modularization.md) — entry builder functions, Koin and Metro wiring, and common mistakes.

### Split each feature into api and impl
Put route keys only in `api`; `impl` depends on other features' `api` modules, never their
`impl`, because an `impl`-to-`impl` dependency re-tangles the feature graph.
→ When laying out feature modules, read [references/di-modularization.md](references/di-modularization.md) — the api/impl split.

### Migrate Nav 2 leaf screens first
When a migration is warranted, convert leaf screens first, move graph-scoped ViewModels last, and
expect the two libraries to coexist at a screen boundary, because a screen cannot be half-migrated.
→ When working in or migrating a Nav 2 codebase, read [references/nav2-migration.md](references/nav2-migration.md) — Nav 2 patterns, the concept mapping, and migration steps.

## Red Flags

| Smell | Do instead | Why |
|---|---|---|
| `androidx.navigation3:navigation3-ui` in `commonMain` | Use `org.jetbrains.androidx.navigation3:navigation3-ui` | Non-negotiable 1. |
| Back stack or `NavController` held by a ViewModel | ViewModel emits an `Effect`; the route layer navigates | Non-negotiable 2. |
| `backStack.add(...)` in a composable body | Move it into an effect handler or an event callback | Non-negotiable 3. |
| `NavDisplay` without `onBack` | Always provide it | Non-negotiable 4. |
| Missing entry decorators | Install both the saveable-state and ViewModel-store decorators | Non-negotiable 4. |
| Persisted back stack on iOS/JS/Wasm/desktop without `SavedStateConfiguration` | Register every `NavKey` subclass polymorphically | Non-negotiable 5. |
