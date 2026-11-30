# compose-navigation Skill Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Author the fifth skill of the Compose Multiplatform skills library — `compose-navigation` — covering Navigation 3, in the same superpowers multi-skill format as `compose-architecture`, `compose-di`, `compose-async`, and `compose-networking`.

**Architecture:** One skill folder `skills/compose-navigation/` with a strong-enforcement `SKILL.md` router plus seven topic references. Content adapted from six Meet-Miyani sources (`navigation.md`, `navigation-2.md`, `navigation-2-di.md`, `navigation-3.md`, `navigation-3-di.md`, `navigation-migration.md`) and corrected against two recipe repositories and the official Navigation 3 documentation. Nav 3 is the committed default; Nav 2 shrinks to one reference for existing codebases plus the migration path.

**Tech Stack:** Markdown only. Kotlin/Gradle/TOML appear in fenced code blocks. Verification is structural (frontmatter, grep, cross-link resolution) — no code tests.

## Global Constraints

- Skill folder: `skills/compose-navigation/`. References: `skills/compose-navigation/references/`.
- Exactly seven references: `nav3-core.md`, `scenes-animations.md`, `tabs-flows.md`, `results-scoping.md`, `deeplinks-platform.md`, `di-modularization.md`, `nav2-migration.md`.
- **No Hilt.** Zero occurrences of `Hilt`/`hilt` (case-insensitive) anywhere except **exactly one** line in `references/di-modularization.md` naming it as out of scope. The sources cover Hilt heavily — strip it.
- **No Android-only navigation topics.** Zero occurrences of `Fragment`, `Parcelable`, or `dynamic feature` (case-insensitive) in any file. These are excluded by the spec.
- **All markdown `.md` links must resolve to one of the seven in-skill files.** External `http(s)` links to `developer.android.com`, `kotlinlang.org`, `insert-koin.io`, and the two recipe repositories are encouraged. Cross-skill references become prose: "see the compose-di skill", "see the compose-architecture skill", "see the compose-async skill" — never `.md` links.
- Auto-triggering: frontmatter `description` starts with "Use when ...".
- SKILL.md strong enforcement: `<HARD-GATE>`, `## Checklist` ("Create a todo for each item and complete them in order."), `## Core Rules` with inline `→ references/<file>.md` pointers, `## Red Flags — STOP` table. **No Quick Routing.**
- `name` frontmatter equals folder name: `compose-navigation`.
- No placeholders — no "TBD", no "TODO", no "similar to the above".

### Artifact coordinates (verified 2026-07-31 — re-verify and keep `// verify latest`)

| Artifact | Targets | Version to pin |
|---|---|---|
| `org.jetbrains.androidx.navigation3:navigation3-ui` | all CMP targets | `1.1.1` |
| `androidx.navigation3:navigation3-runtime` | Android, desktop, iOS, JS, Wasm, native | `1.1.5` |
| `androidx.navigation3:navigation3-ui` | **Android + `jvmstubs` + `linuxx64stubs` only** | n/a — never in `commonMain` |
| `org.jetbrains.androidx.lifecycle:lifecycle-viewmodel-navigation3` | all CMP targets | `2.11.0` |
| `org.jetbrains.compose.material3.adaptive:adaptive-navigation3` | all CMP targets | `1.3.0-beta02` |
| `org.jetbrains.androidx.navigation:navigation-compose` (Nav 2) | all CMP targets | `2.9.2` |
| `com.github.terrakok:navigation3-browser` (third-party) | Web | `1.1.0` |

**The correction this skill exists to carry:** `androidx.navigation3:navigation3-ui` publishes only Android plus `jvmstubs` and `linuxx64stubs`; its non-Android variants are non-functional stubs. In CMP the `NavDisplay` layer must come from `org.jetbrains.androidx.navigation3:navigation3-ui`. The runtime artifact *is* genuinely multiplatform on the androidx coordinates, which hides the asymmetry. Package names are identical across publishers (`androidx.navigation3.runtime.*`, `androidx.navigation3.ui.*`), so only the Gradle coordinate differs.

### Shared example names (must match exactly across all files)

```kotlin
@Serializable sealed interface AppRoute : NavKey
@Serializable data object Home : AppRoute
@Serializable data class Details(val id: String) : AppRoute
@Serializable data object Search : AppRoute
@Serializable data object Profile : AppRoute
@Serializable data object Settings : AppRoute
```

- `navConfig` — the `SavedStateConfiguration` value.
- `HomeEffect` — the ViewModel effect type, with `NavigateToDetails(val id: String)` and `NavigateBack`.
- `CollectEffect` — the effect collector composable (defined in the compose-architecture skill; referenced in prose, never redefined).
- `NavigationState`, `rememberNavigationState`, `Navigator` — the tab/back-stack state holder trio.
- `parseDeepLink(uri: String): List<AppRoute>?` — the deep link matcher.
- `AppNavDisplay` — the single app-level composable that hosts `NavDisplay`.

Composable signatures, fixed once and reused unchanged in every file:

```kotlin
HomeRoute(onOpenDetails: (String) -> Unit)          // Route layer: obtains its own ViewModel
SearchRoute(onOpenDetails: (String) -> Unit)
ProfileRoute()
DetailsRoute(id: String, onBack: () -> Unit)
HomeScreen(state: HomeState, onEvent: (HomeEvent) -> Unit)       // stateless renderer
DetailsScreen(state: DetailsState, onEvent: (DetailsEvent) -> Unit)
```

A `*Route` composable never takes a ViewModel as a parameter — it obtains one. A
`*Screen` composable never takes a ViewModel at all. Do not vary these signatures
between references.

### API facts verified against the recipes (do not "correct" these back)

- `rememberNavBackStack(start)` — JVM/Android. `rememberNavBackStack(config, start)` where `config: SavedStateConfiguration` — required on iOS/JS/Wasm.
- `SavedStateConfiguration { serializersModule = SerializersModule { polymorphic(NavKey::class) { subclass(RouteX::class, RouteX.serializer()) } } }`.
- `NavBackStack<NavKey>` is the type `rememberNavBackStack` returns.
- `NavDisplay` has two forms: `NavDisplay(backStack = …, onBack = …, entryProvider = …)` and `NavDisplay(entries = …, onBack = …)`. The `entries` form is what multi-stack navigation uses.
- `rememberDecoratedNavEntries(backStack = …, entryDecorators = …, entryProvider = …)` turns one back stack into decorated entries.
- `entryProvider { entry<Home> { … } }` is the DSL; the manual form is `{ key -> when (key) { is Home -> NavEntry(key) { … } … } }`.
- Decorators: `rememberSaveableStateHolderNavEntryDecorator()`, `rememberViewModelStoreNavEntryDecorator()`.
- `dropUnlessResumed { }` from `androidx.lifecycle.compose` guards click handlers against double navigation.
- Koin's Nav 3 DSL is `navigation<Route> { }` from `org.koin.dsl.navigation3.navigation`, currently `@KoinExperimentalAPI`. CMP consumes it with `koinEntryProvider()`.

### Source material

Clone fresh; do not assume prior clones exist:

```bash
rm -rf /tmp/compose_skill_check && mkdir -p /tmp/compose_skill_check
git clone --depth 1 https://github.com/Meet-Miyani/compose-skill.git /tmp/compose_skill_check/compose-skill
git clone --depth 1 https://github.com/android/nav3-recipes.git /tmp/compose_skill_check/android-nav3
git clone --depth 1 https://github.com/terrakok/nav3-recipes.git /tmp/compose_skill_check/terrakok-nav3
```

**Adapt from these sources — do not copy verbatim.** Verify every API against the official documentation for the pinned version and correct what is wrong. The upstream markdown contains claims that do not hold on CMP targets.

---

## File Structure

- `skills/compose-navigation/SKILL.md` — router.
- `references/nav3-core.md` — building blocks, dependencies, route keys, back stack creation and persistence, `NavDisplay` configuration, entry decorators, MVI effect boundary, back stack cookbook.
- `references/scenes-animations.md` — `Scene`/`SceneStrategy`, dialog, bottom sheet, Material adaptive panes, custom scenes, strategy chaining, scene decorators, transitions.
- `references/tabs-flows.md` — top-level tabs, per-tab back stacks, `NavigationState`/`Navigator`, conditional navigation.
- `references/results-scoping.md` — returning results three ways, entry-scoped ViewModels, shared ViewModel decorator, retain.
- `references/deeplinks-platform.md` — URI→`AppRoute` matching, synthetic back stacks, per-target registration.
- `references/di-modularization.md` — api/impl split, entry builder aggregation, Koin navigation DSL, Metro.
- `references/nav2-migration.md` — Nav 2 working set, Nav 2 → Nav 3 migration.
- `README.md` — add the compose-navigation row, trim the roadmap (modify).

Order: `nav3-core.md` first because every other reference links back to it, then the remaining references, then `SKILL.md`, then README plus the repository-wide link sweep.

Target length per reference: 150–260 lines.

---

## Task 1: references/nav3-core.md

**Files:**
- Create: `skills/compose-navigation/references/nav3-core.md`

**Interfaces:**
- Produces: the route definitions (`AppRoute`, `Home`, `Details`, `Search`, `Profile`, `Settings`), `navConfig`, `AppNavDisplay`, and `HomeEffect` — every later reference reuses these names. Headings: `## Building Blocks`, `## Dependencies`, `## Route Keys`, `## Creating the Back Stack`, `## NavDisplay`, `## Entry Decorators`, `## The MVI Boundary`, `## Back Stack Cookbook`.

- [ ] **Step 1: Acceptance checks for this task**

The file must satisfy all of these when it is written:

```bash
head -1 skills/compose-navigation/references/nav3-core.md   # "# Navigation 3 Core"
grep -c 'org.jetbrains.androidx.navigation3:navigation3-ui' skills/compose-navigation/references/nav3-core.md  # >= 1
grep -c 'SavedStateConfiguration' skills/compose-navigation/references/nav3-core.md   # >= 1
grep -c 'rememberViewModelStoreNavEntryDecorator' skills/compose-navigation/references/nav3-core.md  # >= 1
grep -c '// verify latest' skills/compose-navigation/references/nav3-core.md   # >= 1
grep -ic 'hilt\|fragment\|parcelable' skills/compose-navigation/references/nav3-core.md   # expect 0
grep -oE '\]\([^)]+\.md[^)#]*' skills/compose-navigation/references/nav3-core.md | sed -E 's/\]\(//' \
  | grep -vE '^(scenes-animations|tabs-flows|results-scoping|deeplinks-platform|di-modularization|nav2-migration)\.md$' \
  || echo "ALL LINKS IN-SKILL"
```

- [ ] **Step 2: Write the file**

H1 `# Navigation 3 Core`.

Intro paragraph: Navigation 3 inverts Nav 2 — the app owns the back stack as Compose state and `NavDisplay` renders it. State ownership is explicit, which is why it fits the MVI stance of this library. Then a pointer line: "For scenes and transitions see [scenes-animations.md](scenes-animations.md); for tabs see [tabs-flows.md](tabs-flows.md); for deep links see [deeplinks-platform.md](deeplinks-platform.md)." Add official links: `https://developer.android.com/guide/navigation/navigation-3`, `https://kotlinlang.org/docs/multiplatform/compose-navigation-3.html`, and the two recipe repositories.

`## Building Blocks` — table:

| Type | Role |
|---|---|
| `NavKey` | Marker interface for a serializable destination key |
| `NavBackStack<NavKey>` | The `SnapshotStateList` your app owns and mutates |
| `NavEntry` | A key plus its composable content plus a metadata map |
| `NavDisplay` | Observes the back stack, resolves entries, picks a scene, renders |
| `Scene` / `SceneStrategy` | Decides the layout an entry set is rendered in |
| `NavEntryDecorator` | Wraps every entry with a cross-cutting concern |

Then the flow, as a fenced `text` block:

```text
event callback / effect handler
  -> backStack.add(key) or backStack.removeLastOrNull()
  -> NavDisplay observes the change
  -> entryProvider resolves key -> NavEntry
  -> SceneStrategy picks a Scene
  -> Scene renders the entry content
```

`## Dependencies` — lead with the coordinate warning, then the catalog:

> `androidx.navigation3:navigation3-ui` publishes Android plus `jvmstubs` and `linuxx64stubs` variants only — the stubs do not function. In a Compose Multiplatform project take the UI layer from `org.jetbrains.androidx.navigation3:navigation3-ui`. The package names are identical (`androidx.navigation3.ui.*`), so only the Gradle coordinate differs and the mistake compiles.

```toml
[versions]
nav3 = "1.1.1"              # verify latest: https://central.sonatype.com/artifact/org.jetbrains.androidx.navigation3/navigation3-ui
lifecycle = "2.11.0"        # verify latest
adaptive = "1.3.0-beta02"   # verify latest

[libraries]
nav3-ui = { module = "org.jetbrains.androidx.navigation3:navigation3-ui", version.ref = "nav3" }
lifecycle-viewmodel-nav3 = { module = "org.jetbrains.androidx.lifecycle:lifecycle-viewmodel-navigation3", version.ref = "lifecycle" }
lifecycle-viewmodel-compose = { module = "org.jetbrains.androidx.lifecycle:lifecycle-viewmodel-compose", version.ref = "lifecycle" }
adaptive-navigation3 = { module = "org.jetbrains.compose.material3.adaptive:adaptive-navigation3", version.ref = "adaptive" }
```

```kotlin
commonMain.dependencies {
    implementation(libs.nav3.ui)                    // brings navigation3-runtime transitively
    implementation(libs.lifecycle.viewmodel.compose)
    implementation(libs.lifecycle.viewmodel.nav3)   // rememberViewModelStoreNavEntryDecorator
    implementation(libs.adaptive.navigation3)       // only if you use Material adaptive scenes
}
```

Note that the `kotlinx-serialization` plugin is required because keys are `@Serializable`.

`## Route Keys` — the shared definitions verbatim from the Global Constraints block, then three rules: group routes under one `@Serializable sealed interface` so exhaustive `when` works and polymorphic registration is mechanical; keep key payloads small and primitive — a key is an address, not a data transfer object; on CMP prefer `String`/`Int` fields, and supply a `KSerializer` if a domain type must appear.

`## Creating the Back Stack` — three tiers with the tradeoff stated for each:

```kotlin
// 1. Prototyping only — lost on configuration change.
val backStack = remember { mutableStateListOf<NavKey>(Home) }

// 2. Android and desktop JVM — survives configuration change and process death.
val backStack = rememberNavBackStack(Home)

// 3. Compose Multiplatform including iOS, JS, and Wasm — REQUIRED on non-JVM targets.
val backStack = rememberNavBackStack(navConfig, Home)
```

Then the configuration, and the reason it is mandatory: saved-state serialization on non-JVM targets cannot discover `NavKey` subclasses reflectively, so each one must be registered.

```kotlin
val navConfig = SavedStateConfiguration {
    serializersModule = SerializersModule {
        polymorphic(NavKey::class) {
            subclass(Home::class, Home.serializer())
            subclass(Details::class, Details.serializer())
            subclass(Search::class, Search.serializer())
            subclass(Profile::class, Profile.serializer())
            subclass(Settings::class, Settings.serializer())
        }
    }
}
```

Add: forgetting one subclass fails at restore time, not at build time — a screen deep in the stack disappears after the app is killed and reopened. Register every key the moment you declare it.

`## NavDisplay` — the full configuration:

```kotlin
@Composable
fun AppNavDisplay() {
    val backStack = rememberNavBackStack(navConfig, Home)

    NavDisplay(
        backStack = backStack,
        onBack = { backStack.removeLastOrNull() },
        entryDecorators = listOf(
            rememberSaveableStateHolderNavEntryDecorator(),
            rememberViewModelStoreNavEntryDecorator(),
        ),
        entryProvider = entryProvider {
            entry<Home> {
                HomeRoute(onOpenDetails = { id -> backStack.add(Details(id)) })
            }
            entry<Details> { key ->
                DetailsRoute(id = key.id, onBack = { backStack.removeLastOrNull() })
            }
        },
    )
}
```

Note that `onBack` is not optional in practice — without it the system back gesture does nothing.

Then the manual entry provider form, and when to use it (a `when` gives you an `else` branch for keys contributed dynamically):

```kotlin
entryProvider = { key ->
    when (key) {
        is Home -> NavEntry(key) { HomeRoute(onOpenDetails = { id -> backStack.add(Details(id)) }) }
        is Details -> NavEntry(key) { DetailsRoute(id = key.id, onBack = { backStack.removeLastOrNull() }) }
        else -> error("Unknown route: $key")
    }
}
```

`## Entry Decorators` — a table of the two, what each preserves, and the failure you see without it:

| Decorator | Preserves | Symptom when missing |
|---|---|---|
| `rememberSaveableStateHolderNavEntryDecorator()` | `rememberSaveable` state per entry | Scroll position and form text reset when returning to a screen |
| `rememberViewModelStoreNavEntryDecorator()` | A `ViewModelStoreOwner` per entry | ViewModels are never cleared, or are shared across screens by accident |

Add: pass both, in this order, on every `NavDisplay`. They are cheap and their absence is silent.

`## The MVI Boundary` — the rule and the code:

```kotlin
sealed interface HomeEffect {
    data class NavigateToDetails(val id: String) : HomeEffect
    data object NavigateBack : HomeEffect
}

entry<Home> {
    val viewModel: HomeViewModel = koinViewModel()
    val state by viewModel.state.collectAsStateWithLifecycle()

    CollectEffect(viewModel.effect) { effect ->
        when (effect) {
            is HomeEffect.NavigateToDetails -> backStack.add(Details(effect.id))
            HomeEffect.NavigateBack -> backStack.removeLastOrNull()
        }
    }

    HomeScreen(state = state, onEvent = viewModel::onEvent)
}
```

Rules list: the ViewModel never receives the back stack; leaf composables never receive it either — they emit callbacks; navigation happens in an effect handler or an event callback, never in a composable body, because a composable body reruns on every recomposition; guard click handlers that navigate with `dropUnlessResumed { }` so a double tap cannot push two entries. `CollectEffect` and the ViewModel contract come from the compose-architecture skill — this reference assumes them.

```kotlin
Button(onClick = dropUnlessResumed { backStack.add(Details(id)) }) { Text("Open") }
```

`## Back Stack Cookbook` — one fenced block, each line commented:

```kotlin
backStack.add(Details("42"))                                  // forward
backStack.removeLastOrNull()                                  // back
backStack.removeAll { it is Details }                         // drop every Details…
backStack.add(Details(newId))                                 // …then push a fresh one
backStack.clear(); backStack.addAll(listOf(Home, Details(id))) // synthetic stack, e.g. a deep link
while (backStack.size > 1) backStack.removeLast()             // pop to root
```

Close with a pointer: multi-tab back stacks need a different structure — see [tabs-flows.md](tabs-flows.md).

- [ ] **Step 3: Run the acceptance checks**

Run every command from Step 1. Expected: H1 matches, each `grep -c` returns at least 1, the banned-terms grep returns 0, and the link check prints `ALL LINKS IN-SKILL`.

- [ ] **Step 4: Commit**

```bash
git add skills/compose-navigation/references/nav3-core.md
git commit -m "feat(compose-navigation): add Nav 3 core reference"
```

---

## Task 2: references/scenes-animations.md

**Files:**
- Create: `skills/compose-navigation/references/scenes-animations.md`

**Interfaces:**
- Consumes: `AppRoute`, `Home`, `Details`, `Settings`, `AppNavDisplay` from Task 1.
- Produces: `ConfirmDialog` and `FilterSheet` route keys used nowhere else, plus the `listDetailStrategy` value. Headings: `## What a Scene Decides`, `## Built-in Scenes`, `## Material Adaptive Scenes`, `## Custom Scenes`, `## Chaining Strategies`, `## Scene Decorators`, `## Transitions`.

- [ ] **Step 1: Acceptance checks for this task**

```bash
head -1 skills/compose-navigation/references/scenes-animations.md   # "# Scenes, Layouts, and Transitions"
grep -c 'SceneStrategy' skills/compose-navigation/references/scenes-animations.md   # >= 1
grep -c 'predictivePopTransitionSpec' skills/compose-navigation/references/scenes-animations.md  # >= 1
grep -c 'adaptive-navigation3' skills/compose-navigation/references/scenes-animations.md   # >= 1
grep -ic 'hilt\|fragment\|parcelable' skills/compose-navigation/references/scenes-animations.md   # expect 0
grep -oE '\]\([^)]+\.md[^)#]*' skills/compose-navigation/references/scenes-animations.md | sed -E 's/\]\(//' \
  | grep -vE '^(nav3-core|tabs-flows|results-scoping|deeplinks-platform|di-modularization|nav2-migration)\.md$' \
  || echo "ALL LINKS IN-SKILL"
```

- [ ] **Step 2: Write the file**

H1 `# Scenes, Layouts, and Transitions`.

Intro: a `Scene` decides how a set of entries is laid out — one pane, two panes, a dialog over the previous entry. A `SceneStrategy` inspects the back stack and claims entries it can render. When no strategy claims them, the implicit single-pane strategy renders the last entry. Pointer back to [nav3-core.md](nav3-core.md) for `NavDisplay` setup.

`## What a Scene Decides` — a strategy receives the entry list and returns a `Scene` (or null to decline). The scene decides which entries are visible simultaneously and how they are arranged; entries opt in through their metadata map, so the same screen can render as a full page or as a detail pane depending on the strategy in effect.

`## Built-in Scenes` — dialog first:

```kotlin
@Serializable data object ConfirmDialog : AppRoute

entry<ConfirmDialog>(metadata = DialogSceneStrategy.dialog()) {
    AlertDialog(
        onDismissRequest = { backStack.removeLastOrNull() },
        confirmButton = { TextButton(onClick = { backStack.removeLastOrNull() }) { Text("OK") } },
        text = { Text("Delete this item?") },
    )
}
```

with `sceneStrategy = DialogSceneStrategy()` on `NavDisplay`. Then bottom sheet:

```kotlin
@Serializable data object FilterSheet : AppRoute

entry<FilterSheet>(metadata = BottomSheetSceneStrategy.bottomSheet()) {
    FilterContent(onApply = { backStack.removeLastOrNull() })
}
```

**Verify before writing this block** whether the pinned Navigation 3 version ships `BottomSheetSceneStrategy` or whether the recipe supplies it as a custom strategy (`android-nav3/app/src/main/java/com/example/nav3recipes/bottomsheet/BottomSheetSceneStrategy.kt`). Write whichever is true for the pinned version and say so in one sentence; do not present both as if both exist.

`## Material Adaptive Scenes` — from `org.jetbrains.compose.material3.adaptive:adaptive-navigation3`:

```kotlin
val listDetailStrategy = rememberListDetailSceneStrategy<NavKey>()

NavDisplay(
    backStack = backStack,
    onBack = { backStack.removeLastOrNull() },
    sceneStrategy = listDetailStrategy,
    entryProvider = entryProvider {
        entry<Home>(
            metadata = ListDetailSceneStrategy.listPane(
                detailPlaceholder = { Text("Select an item") }
            )
        ) {
            HomeRoute(onOpenDetails = { id -> backStack.add(Details(id)) })
        }
        entry<Details>(metadata = ListDetailSceneStrategy.detailPane()) { key ->
            DetailsRoute(id = key.id, onBack = { backStack.removeLastOrNull() })
        }
    },
)
```

Explain the payoff: side by side on a wide window, single pane on a narrow one, with no branching in your screens. Mention the supporting-pane strategy as the second Material scene and what it is for (a persistent secondary pane such as a filter or a comment rail).

`## Custom Scenes` — describe the two pieces an implementer writes: a `Scene` that holds the entries it renders plus the content lambda, and a `SceneStrategy` that examines the entry list and either returns a scene or declines. Give the shape of the strategy as a fenced block with the parameter names the pinned version uses, and point at `android-nav3/app/src/main/java/com/example/nav3recipes/scenes/listdetail/ListDetailScene.kt` and `.../scenes/twopane/TwoPaneScene.kt` as worked examples. **Verify the strategy interface signature against the pinned version before writing it** — this API has changed between alpha releases.

Add the rule: a custom scene claims entries by reading metadata keys it defines itself, so a screen that knows nothing about the scene still renders correctly under the single-pane fallback.

`## Chaining Strategies`:

```kotlin
val strategy = dialogStrategy then bottomSheetStrategy then listDetailStrategy
```

First match wins; single pane is always the implicit final fallback, so you never need to add it.

`## Scene Decorators` — the problem they solve: a top app bar or a navigation bar belongs around the scene, not inside every screen, and it must be able to react to the window size. A scene decorator wraps the scene the strategy produced. Point at `android-nav3/app/src/main/java/com/example/nav3recipes/navscenedecorator/ResponsiveNavigationSceneDecorator.kt` and describe what it does: it renders a navigation rail on wide windows and a bottom bar on narrow ones, wrapping whatever scene is active. **Verify the decorator registration API against the pinned version.**

`## Transitions` — global first:

```kotlin
NavDisplay(
    backStack = backStack,
    onBack = { backStack.removeLastOrNull() },
    transitionSpec = {
        slideInHorizontally(initialOffsetX = { it }) togetherWith
            slideOutHorizontally(targetOffsetX = { -it })
    },
    popTransitionSpec = {
        slideInHorizontally(initialOffsetX = { -it }) togetherWith
            slideOutHorizontally(targetOffsetX = { it })
    },
    predictivePopTransitionSpec = {
        slideInHorizontally(initialOffsetX = { -it }) togetherWith
            slideOutHorizontally(targetOffsetX = { it })
    },
    entryProvider = entryProvider { /* … */ },
)
```

State what each is for: `transitionSpec` for forward navigation, `popTransitionSpec` for programmatic back, `predictivePopTransitionSpec` for the gesture-driven back preview. Omitting the third means the predictive back preview falls back to the pop spec and can look wrong mid-gesture.

Per-entry override, composed as metadata:

```kotlin
entry<Settings>(
    metadata = NavDisplay.transitionSpec {
        slideInVertically(initialOffsetY = { it }) togetherWith ExitTransition.KeepUntilTransitionsFinished
    } + NavDisplay.popTransitionSpec {
        EnterTransition.None togetherWith slideOutVertically(targetOffsetY = { it })
    }
) { SettingsRoute(onBack = { backStack.removeLastOrNull() }) }
```

Conditional transitions: pick the direction from the initial/target key pair rather than hardcoding one direction — the case is lateral movement between sibling screens, where a forward slide reads as wrong. Describe the shape (compare `initialState` and `targetState` keys inside `transitionSpec`) and point at `android-nav3/app/src/main/java/com/example/nav3recipes/conditionaltransitions/ConditionalTransitionsActivity.kt`.

Close with a short "keep animation out of state" note: a transition is a property of the display, not of screen state — do not add animation flags to your MVI state.

- [ ] **Step 3: Run the acceptance checks**

Run every command from Step 1. Expected: H1 matches, each `grep -c` at least 1, banned terms 0, link check prints `ALL LINKS IN-SKILL`.

- [ ] **Step 4: Commit**

```bash
git add skills/compose-navigation/references/scenes-animations.md
git commit -m "feat(compose-navigation): add scenes and transitions reference"
```

---

## Task 3: references/tabs-flows.md

**Files:**
- Create: `skills/compose-navigation/references/tabs-flows.md`

**Interfaces:**
- Consumes: `AppRoute`, `Home`, `Search`, `Profile`, `Details`, `navConfig` from Task 1.
- Produces: `rememberNavigationState(startRoute, topLevelRoutes)`, `class NavigationState(startRoute, topLevelRoute, backStacks)`, `NavigationState.toEntries(entryProvider)`, `class Navigator(state)` with `navigate(route)` and `goBack()`. Task 6 injects `Navigator`. Headings: `## Two Tab Models`, `## Root Swap`, `## Per-Tab Back Stacks`, `## Wiring the Navigation Bar`, `## Conditional Flows`.

- [ ] **Step 1: Acceptance checks for this task**

```bash
head -1 skills/compose-navigation/references/tabs-flows.md   # "# Tabs and Conditional Flows"
grep -c 'rememberDecoratedNavEntries' skills/compose-navigation/references/tabs-flows.md   # >= 1
grep -c 'class Navigator' skills/compose-navigation/references/tabs-flows.md   # >= 1
grep -c 'NavDisplay(' skills/compose-navigation/references/tabs-flows.md   # >= 1
grep -ic 'hilt\|fragment\|parcelable' skills/compose-navigation/references/tabs-flows.md   # expect 0
grep -oE '\]\([^)]+\.md[^)#]*' skills/compose-navigation/references/tabs-flows.md | sed -E 's/\]\(//' \
  | grep -vE '^(nav3-core|scenes-animations|results-scoping|deeplinks-platform|di-modularization|nav2-migration)\.md$' \
  || echo "ALL LINKS IN-SKILL"
```

- [ ] **Step 2: Write the file**

H1 `# Tabs and Conditional Flows`.

Intro: a tab is not a destination, it is a back stack. Deciding that up front determines whether switching away from a tab and back returns the user where they were. Pointer to [nav3-core.md](nav3-core.md) for single-stack basics.

`## Two Tab Models` — decision table:

| | Root swap | Per-tab back stacks |
|---|---|---|
| Structure | One back stack; switching a tab replaces the root | One `NavBackStack` per top-level route |
| Tab history | Lost on switch | Preserved |
| Back from a tab root | Exits the app | Returns to the start tab, then exits |
| Complexity | A few lines | A state holder plus a navigator |
| Use it when | Tabs are shallow — each is a single screen | Any tab can be navigated into |

`## Root Swap` — the minimal version, with its limitation stated in the same breath:

```kotlin
fun switchTab(backStack: NavBackStack<NavKey>, target: NavKey) {
    while (backStack.size > 1) backStack.removeLast()
    backStack[0] = target
}
```

`## Per-Tab Back Stacks` — the full pattern. Present the state holder first:

```kotlin
@Composable
fun rememberNavigationState(
    startRoute: NavKey,
    topLevelRoutes: Set<NavKey>,
): NavigationState {
    val topLevelRoute = rememberSerializable(
        startRoute, topLevelRoutes,
        configuration = navConfig,
        serializer = MutableStateSerializer(PolymorphicSerializer(NavKey::class)),
    ) { mutableStateOf(startRoute) }

    val backStacks = topLevelRoutes.associateWith { key -> rememberNavBackStack(navConfig, key) }

    return remember(startRoute, topLevelRoutes) {
        NavigationState(startRoute, topLevelRoute, backStacks)
    }
}

class NavigationState(
    val startRoute: NavKey,
    topLevelRoute: MutableState<NavKey>,
    val backStacks: Map<NavKey, NavBackStack<NavKey>>,
) {
    var topLevelRoute: NavKey by topLevelRoute

    val stacksInUse: List<NavKey>
        get() = if (topLevelRoute == startRoute) listOf(startRoute)
                else listOf(startRoute, topLevelRoute)
}
```

Explain `stacksInUse`: the start tab always stays underneath, so Back from another tab's root lands on the start tab rather than exiting. That is the behaviour users expect from a bottom bar, and it is a decision this structure makes explicit instead of leaving to `popUpTo` flags.

Then flattening the active stacks into entries:

```kotlin
@Composable
fun NavigationState.toEntries(
    entryProvider: (NavKey) -> NavEntry<NavKey>,
): SnapshotStateList<NavEntry<NavKey>> {
    val decoratedEntries = backStacks.mapValues { (_, stack) ->
        rememberDecoratedNavEntries(
            backStack = stack,
            entryDecorators = listOf(
                rememberSaveableStateHolderNavEntryDecorator(),
                rememberViewModelStoreNavEntryDecorator(),
            ),
            entryProvider = entryProvider,
        )
    }
    return stacksInUse
        .flatMap { decoratedEntries[it] ?: emptyList() }
        .toMutableStateList()
}
```

Note the shift: each stack is decorated separately, so a tab's ViewModels and saveable state live and die with that tab's stack rather than with the single global stack.

Then the navigator:

```kotlin
class Navigator(val state: NavigationState) {
    fun navigate(route: NavKey) {
        if (route in state.backStacks.keys) {
            state.topLevelRoute = route          // top-level: switch tabs, keep that tab's stack
        } else {
            state.backStacks[state.topLevelRoute]?.add(route)
        }
    }

    fun goBack() {
        val currentStack = state.backStacks[state.topLevelRoute]
            ?: error("No back stack for ${state.topLevelRoute}")
        if (currentStack.last() == state.topLevelRoute) {
            state.topLevelRoute = state.startRoute   // at a tab root: fall back to the start tab
        } else {
            currentStack.removeLastOrNull()
        }
    }
}
```

`## Wiring the Navigation Bar` — the `entries` form of `NavDisplay`:

```kotlin
@Composable
fun AppNavDisplay() {
    val navigationState = rememberNavigationState(
        startRoute = Home,
        topLevelRoutes = setOf(Home, Search, Profile),
    )
    val navigator = remember { Navigator(navigationState) }

    val entryProvider = entryProvider {
        entry<Home> { HomeRoute(onOpenDetails = { id -> navigator.navigate(Details(id)) }) }
        entry<Search> { SearchRoute(onOpenDetails = { id -> navigator.navigate(Details(id)) }) }
        entry<Profile> { ProfileRoute() }
        entry<Details> { key -> DetailsRoute(id = key.id, onBack = { navigator.goBack() }) }
    }

    Scaffold(
        bottomBar = {
            NavigationBar {
                setOf(Home, Search, Profile).forEach { route ->
                    NavigationBarItem(
                        selected = route == navigationState.topLevelRoute,
                        onClick = dropUnlessResumed { navigator.navigate(route) },
                        icon = { Icon(iconFor(route), contentDescription = labelFor(route)) },
                        label = { Text(labelFor(route)) },
                    )
                }
            }
        },
    ) { padding ->
        NavDisplay(
            entries = navigationState.toEntries(entryProvider),
            onBack = { navigator.goBack() },
            modifier = Modifier.padding(padding),
        )
    }
}
```

Note that `NavDisplay` takes `entries` here rather than `backStack`, because there is no longer a single stack to hand it. Also note: `iconFor` and `labelFor` stand in for whatever mapping the app keeps from a top-level route to its bar presentation — keep that mapping out of the routes themselves, since a route is an address, not a view model.

`## Conditional Flows` — auth and onboarding. The rule: a conditional flow is a different back stack, not a screen that redirects. Redirecting inside a screen means the user can see it for one frame and the back button can return to it.

```kotlin
@Composable
fun AppRoot(isSignedIn: Boolean) {
    if (!isSignedIn) {
        AuthNavDisplay()      // its own back stack, its own entry provider
    } else {
        AppNavDisplay()
    }
}
```

Then the in-stack variant, for when the condition appears mid-flow (a session expires, a step requires verification): swap the stack contents in the effect handler and drop the screen the user must not return to.

```kotlin
CollectEffect(viewModel.effect) { effect ->
    when (effect) {
        AuthEffect.SignedIn -> {
            backStack.clear()
            backStack.add(Home)      // Login is gone; Back cannot return to it
        }
    }
}
```

Point at `android-nav3/app/src/main/java/com/example/nav3recipes/conditional/ConditionalActivity.kt` as the worked example, and close with a pointer to [results-scoping.md](results-scoping.md) for handing a result back out of a conditional flow.

- [ ] **Step 3: Run the acceptance checks**

Run every command from Step 1. Expected as stated there.

- [ ] **Step 4: Commit**

```bash
git add skills/compose-navigation/references/tabs-flows.md
git commit -m "feat(compose-navigation): add tabs and conditional flows reference"
```

---

## Task 4: references/results-scoping.md

**Files:**
- Create: `skills/compose-navigation/references/results-scoping.md`

**Interfaces:**
- Consumes: `AppRoute`, `Home`, `Details`, `Settings` from Task 1.
- Produces: `ResultEventBus`, `LocalResultEventBus`, `ResultEffect`, `ResultStore`, `LocalResultStore`, `rememberResultStore`. Headings: `## The Rule`, `## Choosing a Result Channel`, `## Results as Events`, `## Results as State`, `## Results as Saved State`, `## Entry-Scoped ViewModels`, `## Sharing a ViewModel`, `## Retaining Values`.

- [ ] **Step 1: Acceptance checks for this task**

```bash
head -1 skills/compose-navigation/references/results-scoping.md   # "# Results and ViewModel Scoping"
grep -c 'ResultEventBus' skills/compose-navigation/references/results-scoping.md   # >= 1
grep -c 'rememberSaveable' skills/compose-navigation/references/results-scoping.md   # >= 1
grep -c 'parametersOf' skills/compose-navigation/references/results-scoping.md   # >= 1
grep -ic 'hilt\|fragment\|parcelable' skills/compose-navigation/references/results-scoping.md   # expect 0
grep -oE '\]\([^)]+\.md[^)#]*' skills/compose-navigation/references/results-scoping.md | sed -E 's/\]\(//' \
  | grep -vE '^(nav3-core|scenes-animations|tabs-flows|deeplinks-platform|di-modularization|nav2-migration)\.md$' \
  || echo "ALL LINKS IN-SKILL"
```

- [ ] **Step 2: Write the file**

H1 `# Results and ViewModel Scoping`.

`## The Rule` — a result does not travel in a route argument. Navigating back to the caller with a new key pushes a second copy of the caller onto the stack, or replaces the one the user was on and discards its state. A route key is an address; a result is a message. Navigation 3 ships no result API, so the app picks a channel — the three below differ only in what they survive.

`## Choosing a Result Channel` — table first, so the reader can stop reading early:

| Channel | Survives recomposition | Survives configuration change | Survives process death | Delivery |
|---|---|---|---|---|
| Event bus | yes | no | no | Once, to whoever is listening |
| Composition-local store | yes | yes | no | Read as state, repeatedly |
| Saved-state store | yes | yes | yes | Read as state, repeatedly |

Selection rule: a one-shot action ("item deleted, show a snackbar") wants the event channel; a value the caller renders ("selected filter") wants a state channel; a value the caller renders and must survive a killed app wants the saved-state channel. If unsure, take the saved-state channel — it costs a `@Serializable` annotation.

`## Results as Events` — a keyed channel map behind a composition local:

```kotlin
class ResultEventBus {
    val channelMap: MutableMap<String, Channel<Any?>> = mutableMapOf()

    inline fun <reified T> getResultFlow(resultKey: String = T::class.toString()) =
        channelMap[resultKey]?.receiveAsFlow()

    inline fun <reified T> sendResult(resultKey: String = T::class.toString(), result: T) {
        channelMap.getOrPut(resultKey) { Channel(capacity = Channel.BUFFERED) }.trySend(result)
    }
}

object LocalResultEventBus {
    private val local: ProvidableCompositionLocal<ResultEventBus?> = compositionLocalOf { null }
    val current: ResultEventBus
        @Composable get() = local.current ?: error("No ResultEventBus has been provided")
    infix fun provides(bus: ResultEventBus): ProvidedValue<ResultEventBus?> = local.provides(bus)
}

@Composable
inline fun <reified T> ResultEffect(
    resultEventBus: ResultEventBus = LocalResultEventBus.current,
    resultKey: String = T::class.toString(),
    crossinline onResult: suspend (T) -> Unit,
) {
    LaunchedEffect(resultKey, resultEventBus.channelMap[resultKey]) {
        resultEventBus.getResultFlow<T>(resultKey)?.collect { onResult(it as T) }
    }
}
```

Usage: the caller declares `ResultEffect<SelectedFilter> { … }`; the callee calls `sendResult(SelectedFilter(...))` then `backStack.removeLastOrNull()`. Note the channel is `BUFFERED` so a result sent before the caller resumes is not dropped — a rendezvous channel loses it. That reasoning belongs to the compose-async skill; this reference just states the requirement.

`## Results as State` — a keyed map of `MutableState` behind a composition local, provided high enough in the tree to outlive both screens:

```kotlin
class ResultStore {
    val resultStateMap: MutableMap<String, MutableState<Any?>> = mutableMapOf()

    inline fun <reified T> getResultState(resultKey: String = T::class.toString()): T? =
        resultStateMap[resultKey]?.value as T?

    inline fun <reified T> setResult(resultKey: String = T::class.toString(), result: T) {
        resultStateMap[resultKey] = mutableStateOf(result)
    }

    inline fun <reified T> removeResult(resultKey: String = T::class.toString()) {
        resultStateMap.remove(resultKey)
    }
}
```

State the leak: a result left in the store is still there the next time the caller opens. Clear it once consumed — `removeResult` exists for that.

`## Results as Saved State` — the same store, made durable with a `Saver` and `rememberSaveable`:

```kotlin
@Composable
fun rememberResultStore(): ResultStore =
    rememberSaveable(saver = ResultStoreSaver()) { ResultStore() }

private fun ResultStoreSaver(): Saver<ResultStore, *> = Saver(
    save = { it.resultStateMap },
    restore = { ResultStore().apply { resultStateMap.putAll(it) } },
)
```

Add the CMP caveat: on non-JVM targets the saved values must be serializable by the same configuration the back stack uses — see [nav3-core.md](nav3-core.md). Point at `android-nav3/app/src/main/java/com/example/nav3recipes/results/` for all three worked recipes.

`## Entry-Scoped ViewModels` — with `rememberViewModelStoreNavEntryDecorator()` installed, a ViewModel obtained inside an entry belongs to that entry: created when the entry is pushed, cleared when it is popped. That is the default and it is almost always what you want.

```kotlin
entry<Details> { key ->
    val viewModel: DetailsViewModel = koinViewModel { parametersOf(key.id) }
    val state by viewModel.state.collectAsStateWithLifecycle()
    DetailsScreen(state = state, onEvent = viewModel::onEvent)
}
```

Show the anti-pattern beside it: an app-scoped ViewModel holding per-screen data keeps the previous item's state when the user opens a different item.

`## Sharing a ViewModel` — when two adjacent entries genuinely form one flow (a multi-step checkout), a custom decorator can give them a common `ViewModelStoreOwner`. Describe what the decorator does and point at `android-nav3/app/src/main/java/com/example/nav3recipes/sharedviewmodel/SharedViewModelStoreNavEntryDecorator.kt`. **Verify the decorator API against the pinned version before writing the signature.** Then the caution: prefer hoisting the shared state into the flow's parent composable, or into a repository, before reaching for a shared owner — a shared owner makes the two screens' lifetimes implicit.

`## Retaining Values` — an entry that is on the back stack but not visible is not composed, so `remember` values are discarded. `retain` keeps a value alive for as long as its entry is on the stack. Describe the use case (an expensive computed value, a media player, an in-flight upload) and point at `android-nav3/app/src/main/java/com/example/nav3recipes/retain/RetainActivity.kt`, which also shows a custom `NavEntryDecorator`. **Verify the `retain` API against the pinned version** — say plainly in one sentence if it is not yet available in that version, rather than documenting an API that does not exist.

- [ ] **Step 3: Run the acceptance checks**

Run every command from Step 1. Expected as stated there.

- [ ] **Step 4: Commit**

```bash
git add skills/compose-navigation/references/results-scoping.md
git commit -m "feat(compose-navigation): add results and ViewModel scoping reference"
```

---

## Task 5: references/deeplinks-platform.md

**Files:**
- Create: `skills/compose-navigation/references/deeplinks-platform.md`

**Interfaces:**
- Consumes: `AppRoute`, `Home`, `Details`, `Profile` from Task 1.
- Produces: `parseDeepLink(uri: String): List<AppRoute>?`. Headings: `## Nav 3 Has No Deep Link API`, `## Matching a URI to Keys`, `## Building the Synthetic Back Stack`, `## Android`, `## iOS`, `## Desktop`, `## Web`, `## Cold Start and Warm Start`.

- [ ] **Step 1: Acceptance checks for this task**

```bash
head -1 skills/compose-navigation/references/deeplinks-platform.md   # "# Deep Links Across Targets"
grep -c 'parseDeepLink' skills/compose-navigation/references/deeplinks-platform.md   # >= 1
grep -c 'navigation3-browser' skills/compose-navigation/references/deeplinks-platform.md   # >= 1
grep -c 'third-party' skills/compose-navigation/references/deeplinks-platform.md   # >= 1
grep -ic 'hilt\|fragment\|parcelable' skills/compose-navigation/references/deeplinks-platform.md   # expect 0
grep -oE '\]\([^)]+\.md[^)#]*' skills/compose-navigation/references/deeplinks-platform.md | sed -E 's/\]\(//' \
  | grep -vE '^(nav3-core|scenes-animations|tabs-flows|results-scoping|di-modularization|nav2-migration)\.md$' \
  || echo "ALL LINKS IN-SKILL"
```

- [ ] **Step 2: Write the file**

H1 `# Deep Links Across Targets`.

`## Nav 3 Has No Deep Link API` — unlike Nav 2's `navDeepLink`, Navigation 3 does not parse URIs. The app owns matching and back stack construction. Link the official guide `https://developer.android.com/guide/navigation/navigation-3` and the recipes' deep link guide `https://github.com/android/nav3-recipes/blob/main/docs/deeplink-guide.md`. State the upside plainly: because you build the stack yourself, Up from a deep-linked screen behaves however you decide, instead of however the library inferred.

`## Matching a URI to Keys` — keep it in `commonMain` so every target shares one truth:

```kotlin
// commonMain
fun parseDeepLink(uri: String): List<AppRoute>? {
    val path = uri.substringAfter("://", missingDelimiterValue = "")
        .substringAfter('/', missingDelimiterValue = "")
        .substringBefore('?')

    val segments = path.split('/').filter { it.isNotEmpty() }
    return when {
        segments.isEmpty() -> listOf(Home)
        segments[0] == "item" && segments.size == 2 -> listOf(Home, Details(segments[1]))
        segments[0] == "profile" -> listOf(Home, Profile)
        else -> null   // unknown link: fall back to the default stack
    }
}
```

Say why the function returns a *list*: the return value is the whole back stack, not one destination. Returning `null` rather than throwing lets the caller fall back to `listOf(Home)` for a link a newer app version added.

`## Building the Synthetic Back Stack` — apply it before the first composition that matters:

```kotlin
@Composable
fun AppNavDisplay(initialUri: String?) {
    val backStack = rememberNavBackStack(navConfig, Home)

    LaunchedEffect(initialUri) {
        val stack = initialUri?.let(::parseDeepLink) ?: return@LaunchedEffect
        backStack.clear()
        backStack.addAll(stack)
    }

    NavDisplay(backStack = backStack, onBack = { backStack.removeLastOrNull() }, /* … */)
}
```

State the failure this avoids: pushing only `Details(id)` gives a deep-linked user a back button that exits the app.

`## Android` — the manifest filter and reading the URI:

```xml
<activity android:name=".MainActivity" android:exported="true">
    <intent-filter android:autoVerify="true">
        <action android:name="android.intent.action.VIEW" />
        <category android:name="android.intent.category.DEFAULT" />
        <category android:name="android.intent.category.BROWSABLE" />
        <data android:scheme="https" android:host="example.com" />
    </intent-filter>
</activity>
```

```kotlin
// androidMain
setContent { AppNavDisplay(initialUri = intent?.data?.toString()) }
```

Note `onNewIntent` for the warm-start case.

`## iOS` — register the scheme in `Info.plist` (`CFBundleURLTypes`) for custom schemes, or an associated domain for universal links; forward the URL from the app delegate or scene delegate into the shared entry point. Show the Swift side as a short fenced `swift` block calling a Kotlin function exported from the shared framework, and the Kotlin side receiving it.

`## Desktop` — the JVM launcher receives the URI as a process argument (or through a platform protocol handler registration). Show reading `args` in `main` and forwarding it, and note the single-instance concern: a second launch must forward its URI to the running instance rather than starting a new window.

`## Web` — the browser URL *is* the navigation state, so this target is different in kind: the back stack must stay synchronized with browser history in both directions. Describe the two directions explicitly — a `backStack` change should push or replace a history entry, and a browser back/forward should update the back stack. Name `com.github.terrakok:navigation3-browser` as a **third-party** library that implements this (it is not published by Google or JetBrains, so evaluate it before depending on it), and sketch the hand-written alternative: read `window.location` at startup through `parseDeepLink`, observe `popstate`, and call `pushState` on forward navigation.

`## Cold Start and Warm Start` — a table of where the URI arrives per target for each case, plus the rule that the parse function is shared and only the plumbing is per-target. Close with a pointer: a deep link that lands inside a tab must place the key in that tab's stack — see [tabs-flows.md](tabs-flows.md).

- [ ] **Step 3: Run the acceptance checks**

Run every command from Step 1. Expected as stated there.

- [ ] **Step 4: Commit**

```bash
git add skills/compose-navigation/references/deeplinks-platform.md
git commit -m "feat(compose-navigation): add deep links and platform entry points reference"
```

---

## Task 6: references/di-modularization.md

**Files:**
- Create: `skills/compose-navigation/references/di-modularization.md`

**Interfaces:**
- Consumes: `AppRoute`, `Home`, `Details`, `Profile` from Task 1; `Navigator` from Task 3.
- Produces: `EntryProviderScope<NavKey>.homeEntry(navigator)` style builders and the Koin `navigation<T>` module shape. Headings: `## The Problem`, `## api / impl Split`, `## Entry Builder Functions`, `## Koin Navigation DSL`, `## Metro`, `## Scoping the Navigator`.

- [ ] **Step 1: Acceptance checks for this task**

```bash
head -1 skills/compose-navigation/references/di-modularization.md   # "# Modularizing Navigation"
grep -c 'koinEntryProvider' skills/compose-navigation/references/di-modularization.md   # >= 1
grep -c 'EntryProviderScope' skills/compose-navigation/references/di-modularization.md   # >= 1
grep -ic 'metro' skills/compose-navigation/references/di-modularization.md   # >= 1
grep -ic 'hilt' skills/compose-navigation/references/di-modularization.md   # expect exactly 1
grep -ic 'fragment\|parcelable' skills/compose-navigation/references/di-modularization.md   # expect 0
grep -oE '\]\([^)]+\.md[^)#]*' skills/compose-navigation/references/di-modularization.md | sed -E 's/\]\(//' \
  | grep -vE '^(nav3-core|scenes-animations|tabs-flows|results-scoping|deeplinks-platform|nav2-migration)\.md$' \
  || echo "ALL LINKS IN-SKILL"
```

- [ ] **Step 2: Write the file**

H1 `# Modularizing Navigation`.

`## The Problem` — a single `entryProvider { }` in the app module has to reference every screen composable, so the app module depends on every feature's implementation and no feature can be built or tested alone. The fix is inversion: features contribute entries, the app module aggregates them without naming any screen.

`## api / impl Split`:

```text
feature-details/
  api/    DetailsRoute.kt      -- @Serializable data class Details(val id: String) : AppRoute
  impl/   DetailsScreen.kt     -- the composable
          DetailsViewModel.kt
          DetailsEntry.kt      -- the entry builder
```

Rule: `api` holds route keys and nothing else, so another feature can navigate to this one by depending on a module with no UI in it. `impl` depends on its own `api` plus other features' `api` modules — never another feature's `impl`. This matches the module rules in the compose-architecture skill.

`## Entry Builder Functions` — the framework-free pattern that works with any DI (or none):

```kotlin
// feature-details/impl
fun EntryProviderScope<NavKey>.detailsEntry(navigator: Navigator) {
    entry<Details> { key ->
        DetailsRoute(id = key.id, onBack = { navigator.goBack() })
    }
}

// app module
val entryProvider = entryProvider {
    homeEntry(navigator)
    detailsEntry(navigator)
    profileEntry(navigator)
}

NavDisplay(
    entries = navigationState.toEntries(entryProvider),
    onBack = { navigator.goBack() },
)
```

(`navigationState` and `navigator` are the values from [tabs-flows.md](tabs-flows.md).
A single-stack app passes `backStack = …` and `entryProvider = …` instead — see
[nav3-core.md](nav3-core.md).)

The app module still lists the features, but only their builder functions — it never sees a screen composable or a ViewModel. That is usually enough. The DI-aggregated variants below remove even that list, at the cost of a framework dependency.

`## Koin Navigation DSL` — this library's default DI framework (see the compose-di skill for Koin setup itself). Koin can hold the entries:

```kotlin
// feature-details/impl
@OptIn(KoinExperimentalAPI::class)
val detailsModule = module {
    navigation<Details> { key ->
        DetailsRoute(id = key.id, onBack = { get<Navigator>().goBack() })
    }
}

// app module — no feature is named here
NavDisplay(
    entries = navigationState.toEntries(koinEntryProvider()),
    onBack = { navigator.goBack() },
)
```

State the facts an implementer needs: the DSL comes from `org.koin.dsl.navigation3.navigation`, it is currently marked `@KoinExperimentalAPI`, and `koinEntryProvider()` is the multiplatform composable entry provider — Android additionally has an eager variant tied to its scope component. **Verify the artifact coordinate, package, and experimental status against the Koin release you pin** before writing this section; point at `https://insert-koin.io` and `android-nav3/app/src/main/java/com/example/nav3recipes/modular/koin/`.

`## Metro` — the compile-time alternative documented in the compose-di skill. Features contribute their entry builders into the graph, and the app module injects the aggregated set. Describe the shape in prose plus a short block, and point at `android-nav3/metroapp/src/main/java/com/example/nav3recipes/modular/metro/`. **Verify the contribution annotations against the Metro version you pin.**

Then the one Hilt line, exactly one occurrence in the file:

> Hilt is Android-only and is out of scope for this library; use Koin or Metro.

`## Scoping the Navigator` — the caution. The back stack is created by and lives in composition; a `Navigator` injected as a singleton must therefore receive the state rather than create it, or its stack outlives the composition that renders it. Two workable arrangements: create the state in composition and pass it into a locally-remembered `Navigator` (simplest, shown in [tabs-flows.md](tabs-flows.md)); or hold the `Navigator` in a retained scope and have the display read `navigator.backStack`, accepting that the stack now survives the composable. Say which to prefer by default: the first, unless something outside composition must navigate.

- [ ] **Step 3: Run the acceptance checks**

Run every command from Step 1. Note the Hilt check expects exactly `1`, not `0`.

- [ ] **Step 4: Commit**

```bash
git add skills/compose-navigation/references/di-modularization.md
git commit -m "feat(compose-navigation): add DI and modularization reference"
```

---

## Task 7: references/nav2-migration.md

**Files:**
- Create: `skills/compose-navigation/references/nav2-migration.md`

**Interfaces:**
- Consumes: `Home`, `Details` from Task 1 (reused as plain `@Serializable` types without `NavKey` in the Nav 2 examples, which the file must call out).
- Produces: nothing later tasks depend on. Headings: `## When This File Applies`, `## Dependency`, `## The Nav 2 Working Set`, `## Concept Mapping`, `## Migration Steps`, `## Coexistence`.

- [ ] **Step 1: Acceptance checks for this task**

```bash
head -1 skills/compose-navigation/references/nav2-migration.md   # "# Nav 2 and Migration to Nav 3"
grep -c 'org.jetbrains.androidx.navigation:navigation-compose' skills/compose-navigation/references/nav2-migration.md  # >= 1
grep -c 'not deprecated' skills/compose-navigation/references/nav2-migration.md   # >= 1
grep -c 'toRoute' skills/compose-navigation/references/nav2-migration.md   # >= 1
grep -ic 'hilt\|fragment\|parcelable' skills/compose-navigation/references/nav2-migration.md   # expect 0
grep -oE '\]\([^)]+\.md[^)#]*' skills/compose-navigation/references/nav2-migration.md | sed -E 's/\]\(//' \
  | grep -vE '^(nav3-core|scenes-animations|tabs-flows|results-scoping|deeplinks-platform|di-modularization)\.md$' \
  || echo "ALL LINKS IN-SKILL"
```

- [ ] **Step 2: Write the file**

H1 `# Nav 2 and Migration to Nav 3`.

`## When This File Applies` — you are working in a codebase already built on `NavHost`/`NavController`. Nav 2 is **not deprecated**, migration is optional, and forcing one on a working codebase is out of scope for a feature request. For new Compose Multiplatform code, start at [nav3-core.md](nav3-core.md) instead.

`## Dependency` — on CMP the artifact is `org.jetbrains.androidx.navigation:navigation-compose` (version `2.9.2`, `// verify latest`), not the androidx coordinate. Same package names, different publisher — the same asymmetry [nav3-core.md](nav3-core.md) describes for Nav 3.

`## The Nav 2 Working Set` — the minimum needed to work in an existing graph, all type-safe (string routes are legacy; say so once):

```kotlin
@Serializable data object Home
@Serializable data class Details(val id: String)

@Composable
fun AppNavHost() {
    val navController = rememberNavController()

    NavHost(navController = navController, startDestination = Home) {
        composable<Home> {
            HomeRoute(onOpenDetails = { id -> navController.navigate(Details(id)) })
        }
        composable<Details> { entry ->
            val details: Details = entry.toRoute()
            DetailsRoute(id = details.id, onBack = { navController.navigateUp() })
        }
    }
}
```

Note that these keys do **not** implement `NavKey` — that interface is Nav 3's.

Then, compactly: navigation options (`popUpTo`, `launchSingleTop`, `inclusive`); `navigateUp` versus `popBackStack`; nested graphs with `navigation<Graph>(startDestination = …)`; tab selection via `currentBackStackEntryAsState()` with `saveState`/`restoreState`; results through `previousBackStackEntry?.savedStateHandle`; deep links through `navDeepLink<Details>(basePath = …)`. Each gets a two-to-four-line code block — enough to work with, not a full tutorial.

`## Concept Mapping` — table:

| Nav 2 | Nav 3 |
|---|---|
| `NavController` owns the back stack | Your app owns a `NavBackStack` |
| `NavHost` renders destinations | `NavDisplay` renders entries from the back stack |
| `composable<T> { }` | `entry<T> { }` in an `entryProvider` |
| `navController.navigate(Details(id))` | `backStack.add(Details(id))` |
| `navigateUp()` / `popBackStack()` | `backStack.removeLastOrNull()` |
| `popUpTo(Home) { inclusive = true }` | List operations on the back stack |
| Nested `navigation<Graph>` | No graph type — entries resolve through the provider |
| `navDeepLink` parses URIs | You parse URIs and build the stack — see [deeplinks-platform.md](deeplinks-platform.md) |
| Graph-scoped VM via `getBackStackEntry()` | Entry-scoped VM via the decorator — see [results-scoping.md](results-scoping.md) |
| `saveState`/`restoreState` for tabs | Per-tab back stacks — see [tabs-flows.md](tabs-flows.md) |
| `savedStateHandle` for results | A result channel — see [results-scoping.md](results-scoping.md) |

`## Migration Steps` — numbered, each with the reason:

1. Make route types implement `NavKey` and register them polymorphically. Nothing breaks yet; Nav 2 ignores the interface.
2. Convert leaf screens first — they have the fewest navigation dependencies, so a mistake is contained.
3. Replace `NavHost` with `NavDisplay` for the converted subtree, and install both entry decorators.
4. Convert effect handlers screen by screen: `navController.navigate(...)` becomes `backStack.add(...)`.
5. Move graph-scoped ViewModels last — they need the most restructuring, since entry scoping replaces graph scoping.
6. Replace deep links only after the stack shape is settled, because a deep link builds a whole stack.

`## Coexistence` — the two libraries can run in the same app during a migration: use Nav 3 for new feature subtrees while the existing graph stays on Nav 2, and bridge at the host boundary. State the constraint honestly — a single screen cannot be half-migrated, so the boundary must fall between screens. Link the official migration guide `https://developer.android.com/guide/navigation/migrate-to-nav3` and `https://github.com/android/nav3-recipes/blob/main/docs/migration-guide.md`.

- [ ] **Step 3: Run the acceptance checks**

Run every command from Step 1. Expected as stated there.

- [ ] **Step 4: Commit**

```bash
git add skills/compose-navigation/references/nav2-migration.md
git commit -m "feat(compose-navigation): add Nav 2 and migration reference"
```

---

## Task 8: SKILL.md

**Files:**
- Create: `skills/compose-navigation/SKILL.md`

**Interfaces:**
- Consumes: all seven references from Tasks 1–7. Every `→` pointer must name a file that exists.
- Produces: the router. No later task depends on its contents beyond the README row.

- [ ] **Step 1: Acceptance checks for this task**

```bash
head -1 skills/compose-navigation/SKILL.md    # after frontmatter: "# Compose Multiplatform Navigation (Nav 3)"
grep -c 'HARD-GATE' skills/compose-navigation/SKILL.md      # expect 2
grep -c '## Checklist' skills/compose-navigation/SKILL.md   # expect 1
grep -c '## Core Rules' skills/compose-navigation/SKILL.md  # expect 1
grep -c '## Red Flags' skills/compose-navigation/SKILL.md   # expect 1
grep -c 'Quick Routing' skills/compose-navigation/SKILL.md  # expect 0
grep -ic 'hilt\|fragment\|parcelable' skills/compose-navigation/SKILL.md   # expect 0
grep -c 'name: compose-navigation' skills/compose-navigation/SKILL.md      # expect 1
grep -c 'description: Use when' skills/compose-navigation/SKILL.md         # expect 1
grep -oE '\]\(references/[^)]+\.md' skills/compose-navigation/SKILL.md | sort -u | wc -l   # expect 7
```

- [ ] **Step 2: Write the file**

Frontmatter:

```yaml
---
name: compose-navigation
description: Use when adding or reviewing navigation in a Compose Multiplatform app — defining Nav 3 route keys and back stack, configuring NavDisplay, scenes and adaptive layouts, tabs with multiple back stacks, returning results between screens, deep links per platform, wiring navigation with Koin or Metro, or working in an existing Nav 2 codebase.
---
```

H1 `# Compose Multiplatform Navigation (Nav 3)`, then two or three sentences: Navigation 3 is the default for new CMP code. The back stack is Compose state the route layer owns; `NavDisplay` renders it. ViewModels emit semantic effects and never touch the stack. Nav 2 is covered only for work inside an existing codebase.

`<HARD-GATE>` — exactly these six, wording final:

```
<HARD-GATE>
- CMP: NavDisplay comes from org.jetbrains.androidx.navigation3:navigation3-ui.
  NEVER put androidx.navigation3:navigation3-ui in commonMain — its non-Android targets are stubs.
- NEVER pass the back stack (or a NavController) into a ViewModel or a leaf composable.
- NEVER navigate from a composable body — navigate from an effect handler or an event callback.
- ALWAYS pass onBack, AND both entry decorators (saveable state holder + ViewModel store).
- Persisted back stacks on non-JVM targets REQUIRE SavedStateConfiguration with every NavKey subclass registered polymorphically.
- Respect an existing Nav 2 codebase — do NOT force a migration.
</HARD-GATE>
```

`## Checklist` — opening line "Create a todo for each item and complete them in order.", then six numbered items: read the existing navigation code (which library, where the back stack lives, how effects reach it); identify the concern — core setup, scenes, tabs, results, deep links, modularization, or Nav 2; apply the Core Rules below; load the relevant reference for depth; check the work against the Red Flags table; confirm every back stack mutation sits in an effect handler or an event callback.

`## Core Rules` — eight subsections, each two or three sentences ending in an inline pointer. Use exactly these pointers:

- Route keys and back stack ownership → `[references/nav3-core.md](references/nav3-core.md)`
- The MVI boundary → `[references/nav3-core.md](references/nav3-core.md)`
- Scenes decide layout → `[references/scenes-animations.md](references/scenes-animations.md)`
- A tab is a back stack → `[references/tabs-flows.md](references/tabs-flows.md)`
- Results do not travel in route arguments → `[references/results-scoping.md](references/results-scoping.md)`
- Deep links are parsed in commonMain, registered per target → `[references/deeplinks-platform.md](references/deeplinks-platform.md)`
- Features contribute their entries → `[references/di-modularization.md](references/di-modularization.md)`
- Nav 2 is for existing codebases → `[references/nav2-migration.md](references/nav2-migration.md)`

`## Red Flags — STOP` — this table, verbatim:

| Smell | Fix |
|---|---|
| `androidx.navigation3:navigation3-ui` in `commonMain` | Use `org.jetbrains.androidx.navigation3:navigation3-ui` — the androidx variants for non-Android targets are stubs |
| Back stack or `NavController` held by a ViewModel | ViewModel emits an `Effect`; the route layer navigates |
| `backStack.add(...)` in a composable body | Move it into an effect handler or an event callback |
| `NavDisplay` without `onBack` | System back does nothing — always provide it |
| Missing entry decorators | Install both the saveable-state and ViewModel-store decorators |
| Persisted back stack on iOS/JS/Wasm without `SavedStateConfiguration` | Register every `NavKey` subclass polymorphically |
| String routes | `@Serializable` key types implementing `NavKey` |
| Tab switch rebuilds that tab's stack | One `NavBackStack` per top-level route |
| Result handed back by navigating to the caller with new arguments | Pick a result channel — event, state, or saved state |
| Deep link pushes a single destination | Build the whole synthetic back stack so Up works |
| App module enumerates every `entry<...>` | Feature-contributed entry builders |
| Nav 2 chosen for new CMP code | Nav 3, unless the codebase is already Nav 2 |

- [ ] **Step 3: Run the acceptance checks**

Run every command from Step 1. Expected: the pointer-count check returns exactly `7` (each reference is pointed at from at least one Core Rule and `nav3-core.md` deduplicates to one). All markers return their stated counts.

- [ ] **Step 4: Commit**

```bash
git add skills/compose-navigation/SKILL.md
git commit -m "feat(compose-navigation): add SKILL.md router"
```

---

## Task 9: README and repository-wide link sweep

**Files:**
- Modify: `README.md`

- [ ] **Step 1: Add the skill row**

In the `## Skills` table, after the `compose-networking` row:

```markdown
| [compose-navigation](skills/compose-navigation/SKILL.md) | Navigation 3: route keys, back stack, scenes, tabs, results, deep links, modularization |
```

- [ ] **Step 2: Trim the roadmap**

Remove `navigation` from the Roadmap sentence, leaving: "Additional domains will be added as separate skills: persistence, UI, animation, cross-platform, performance, testing, and build."

- [ ] **Step 3: Repository-wide cross-link resolution**

Every markdown link in the repository must resolve to an existing file.

```bash
fail=0
while IFS= read -r src; do
  dir=$(dirname "$src")
  grep -oE '\]\([^)]+\.md[^)#]*' "$src" | sed -E 's/^\]\(//' | while read -r target; do
    case "$target" in http*) continue ;; esac
    [ -f "$dir/$target" ] || { echo "BROKEN: $src -> $target"; fail=1; }
  done
done < <(find . -name '*.md' -not -path './.git/*')
[ "$fail" -eq 0 ] && echo "ALL LINKS RESOLVE"
```

Expected: `ALL LINKS RESOLVE` and no `BROKEN:` lines.

- [ ] **Step 4: Whole-skill invariant sweep**

```bash
grep -ic 'hilt' skills/compose-navigation/SKILL.md skills/compose-navigation/references/*.md
# expect 0 for every file except di-modularization.md, which must be 1

grep -rniE 'fragment|parcelable|dynamic feature' skills/compose-navigation/   # expect no output
grep -rniE 'TBD|TODO|similar to (the )?above' skills/compose-navigation/      # expect no output
grep -c 'Quick Routing' skills/compose-navigation/SKILL.md                    # expect 0

# the coordinate trap must never appear inside a commonMain dependency block
grep -rn 'androidx.navigation3:navigation3-ui' skills/compose-navigation/
# expect: occurrences only in warning prose, never inside a commonMain { } block

ls skills/compose-navigation/references/ | wc -l   # expect 7
wc -l skills/compose-navigation/references/*.md    # each between 150 and 260
```

- [ ] **Step 5: Commit**

```bash
git add README.md
git commit -m "docs: add compose-navigation to skills index"
```

---

## Final Review

After Task 9, run a whole-branch review before opening the pull request. Verify against the spec at `docs/superpowers/specs/2026-07-31-compose-navigation-skill-design.md`:

- All seven references exist, each 150–260 lines.
- The `navigation3-ui` publisher correction appears in the HARD-GATE, in the Red Flags table, and in `nav3-core.md`.
- Shared example names are identical across files — `AppRoute`, `Home`, `Details(val id: String)`, `Search`, `Profile`, `Settings`, `navConfig`, `HomeEffect`, `NavigationState`, `Navigator`, `parseDeepLink`, `AppNavDisplay`.
- Every API written is one that exists in the pinned versions. Where the plan says "verify against the pinned version", confirm what was written matches reality and that anything unavailable was stated as unavailable rather than documented.
- No file mentions Hilt, Fragments, `Parcelable`, or dynamic features except the single sanctioned Hilt line.
- Every `.md` link resolves inside the skill; cross-skill references are prose.

Then:

```bash
git push -u origin compose-navigation-skill
gh pr create --title "Add compose-navigation skill" --body "$(cat <<'EOF'
Fifth skill in the library: Navigation 3 for Compose Multiplatform.

Nav 3 is the committed default; Nav 2 is kept to one reference for existing
codebases plus the migration path. Seven references split by task: core,
scenes and transitions, tabs and conditional flows, results and ViewModel
scoping, deep links across targets, DI and modularization, Nav 2 and migration.

Carries a correction neither upstream source has: androidx.navigation3:
navigation3-ui publishes only Android plus stub variants, so CMP projects must
take NavDisplay from org.jetbrains.androidx.navigation3:navigation3-ui.

Spec: docs/superpowers/specs/2026-07-31-compose-navigation-skill-design.md
Plan: docs/superpowers/plans/2026-07-31-compose-navigation-skill.md

🤖 Generated with [Claude Code](https://claude.com/claude-code)
EOF
)"
```
