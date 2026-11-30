# compose-di Skill Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Author the second skill of the Compose Multiplatform skills library — `compose-di` — a dependency-injection skill covering Koin, Koin Annotations, and Metro, in the same superpowers multi-skill format as `compose-architecture`.

**Architecture:** One skill folder `skills/compose-di/` with a strong-enforcement `SKILL.md` router (including a framework decision table) plus four focused references. Content adapted from the Meet-Miyani sources (`dependency-injection.md`, `koin.md`) with Hilt removed and versions refreshed; `metro.md` authored fresh from Metro docs. Koin is the default recommendation.

**Tech Stack:** Markdown only. Kotlin/Gradle appear in fenced code blocks as illustrative content. Verification is structural (frontmatter validity, grep assertions, cross-link resolution) — no code tests.

## Global Constraints

- Skill folder: `skills/compose-di/`. References: `skills/compose-di/references/`.
- Exactly four references: `di-concepts.md`, `koin.md`, `koin-annotations.md`, `metro.md`.
- **No Hilt.** Zero occurrences of `Hilt`/`hilt` (case-insensitive) in any file. No "Hilt vs Koin" content — the decision table is Koin vs Koin Annotations vs Metro.
- **Koin is the default recommendation.** State this explicitly in SKILL.md and di-concepts.md.
- Auto-triggering: frontmatter `description` starts with "Use when ...".
- SKILL.md strong enforcement: `<HARD-GATE>`, Checklist ("create a todo per item"), a framework decision table, Red Flags table.
- Reference links are inline contextual pointers (`→ references/<file>.md`). No Quick Routing table.
- **All markdown `.md` links must resolve to one of the four in-skill files.** No cross-skill `.md` links. Where source referenced `architecture.md`/`testing.md`/`navigation-*.md`/`hilt.md`, replace with prose (e.g. "see the compose-architecture skill", "navigation DI belongs to a future compose-navigation skill") — NO link.
- `name` frontmatter must equal folder name: `compose-di`.
- Library versions (verify on Maven Central during authoring; add `// verify latest` comment): Koin `koin-bom` **4.2.2**, group `io.insert-koin`; Koin Annotations **2.3.0** (`koin-annotations` + `koin-ksp-compiler`); Metro **1.3.2** (Gradle plugin `dev.zacsweers.metro`).

---

## File Structure

- `skills/compose-di/SKILL.md` — router: HARD-GATE, checklist, framework decision table, core rules with inline pointers, Red Flags.
- `skills/compose-di/references/di-concepts.md` — framework-agnostic: constructor injection, interface binding, scope lifecycle, feature-first module organization, testing principle.
- `skills/compose-di/references/koin.md` — runtime DSL, package selection (CMP-first), startKoin/KoinApplication, modules, injection in Compose, scopes, verify() testing, anti-patterns.
- `skills/compose-di/references/koin-annotations.md` — KSP annotations, Gradle/KSP setup, generated modules, compile-time verification.
- `skills/compose-di/references/metro.md` — compile-time graph DI: plugin, @DependencyGraph, @Inject, @Provides/@BindingContainer, @Binds, @ContributesTo/@ContributesBinding, @SingleIn scoping, createGraph, testing.
- `README.md` — add the compose-di row (modify).

Order: references first (Tasks 1-4), then SKILL.md (Task 5), then README (Task 6).

---

## Task 1: references/di-concepts.md

**Files:**
- Create: `skills/compose-di/references/di-concepts.md`

**Interfaces:**
- Produces headings: `## Constructor Injection`, `## Interface-Based Design`, `## Scope Lifecycle`, `## Module Organization`, `## Testing Principle`.

- [ ] **Step 1: Acceptance checks**

Start with `# Dependency Injection Concepts`; zero `hilt`/`Hilt`; no `.md` link outside the four in-skill files; includes the scope-lifecycle table and the interface-binding Kotlin snippet; states Koin as the default.

- [ ] **Step 2: Write the file**

Adapt from the "Shared DI Concepts" section of source `dependency-injection.md`, Hilt removed:

- Intro: "Framework-agnostic DI principles for Compose Multiplatform. For framework specifics, see [koin.md](koin.md) (default), [koin-annotations.md](koin-annotations.md), or [metro.md](metro.md). **Koin is the default DI for CMP; Metro is the compile-time alternative.**"
- `## Constructor Injection`: always inject via constructor; field injection (`@Inject lateinit var`) couples the class to the framework and hurts testing.
- `## Interface-Based Design`: bind interfaces to implementations. Include the snippet, with Hilt line removed and Metro added:

  ```kotlin
  interface UserRepository {
      suspend fun getUser(id: String): User
  }

  // Bind implementation via DI:
  // Koin DSL:          single<UserRepository> { UserRepositoryImpl(get()) }
  // Koin Annotations:  @Single class UserRepositoryImpl(...) : UserRepository
  // Metro:             @ContributesBinding(AppScope::class) @Inject class UserRepositoryImpl(...) : UserRepository
  ```
- `## Scope Lifecycle`: the table (Scope | When to use | Examples) — Singleton, Activity-retained, ViewModel-scoped, Factory. Follow with "Over-scoping wastes memory; under-scoping creates redundant instances."
- `## Module Organization`: organize by feature, not by type. Include the `feature-product / feature-settings / core` text tree. Platform-specific bindings go in platform source sets (`androidMain`, `iosMain`).
- `## Testing Principle`: swap real implementations with fakes via DI configuration — don't mock the framework. Note per-framework: Koin `verify()` + module overrides; Koin Annotations `KOIN_CONFIG_CHECK`; Metro compile-time graph validation + `createDynamicGraph` for fakes. Replace the source's `[testing.md]` link with prose "(for ViewModel unit testing, see the compose-architecture skill)".

- [ ] **Step 3: Create the file with the Write tool**

- [ ] **Step 4: Run acceptance checks**

```bash
cd skills/compose-di/references
head -1 di-concepts.md                                   # Expect: # Dependency Injection Concepts
grep -ic 'hilt' di-concepts.md                           # Expect: 0
grep -oE '\]\([^)]+\.md[^)#]*' di-concepts.md | sed -E 's/\]\(//' \
  | grep -vE '^(di-concepts|koin|koin-annotations|metro)\.md' || echo "ALL LINKS IN-SKILL"
grep -c '## Scope Lifecycle' di-concepts.md              # Expect: 1
```
Expected: header matches, hilt 0, "ALL LINKS IN-SKILL", scope section present.

- [ ] **Step 5: Commit**

```bash
git add skills/compose-di/references/di-concepts.md
git commit -m "feat(compose-di): add framework-agnostic DI concepts reference"
```

---

## Task 2: references/koin.md

**Files:**
- Create: `skills/compose-di/references/koin.md`

**Interfaces:**
- Produces headings: `## Package Selection`, `## Setting Up Koin`, `## Defining Modules`, `## Injection in Compose`, `## Scopes`, `## Testing`, `## Anti-Patterns`.

- [ ] **Step 1: Acceptance checks**

Start with `# Dependency Injection with Koin`; zero `hilt`/`Hilt`; no foreign `.md` links; Koin version placeholder shown as `4.2.2`; includes the CMP `commonMain` dependency block, the module DSL table, the Compose injection table, and the `verify()` test example.

- [ ] **Step 2: Write the file**

Adapt from source `koin.md`. Changes: remove the two intro cross-links to `dependency-injection.md`/`hilt.md` (replace first with `[di-concepts.md](di-concepts.md)`, drop Hilt); pin versions to 4.2.2; strip navigation sections down to a brief pointer-in-prose (navigation DI is out of scope); remove all `architecture.md`/`testing.md`/`navigation-*.md` links.

- Intro: "Runtime DSL multiplatform DI — the default for Compose Multiplatform. For framework-agnostic principles see [di-concepts.md](di-concepts.md); for compile-time safety see [koin-annotations.md](koin-annotations.md)."
- `## Package Selection`:
  - CMP (recommended) `commonMain` block — use `implementation(platform("io.insert-koin:koin-bom:4.2.2"))` then `koin-core`, `koin-compose`, `koin-compose-viewmodel`. Add `// verify latest on Maven Central` comment. Drop the `koin-compose-viewmodel-navigation` line's Nav emphasis (keep the artifact in the table but note navigation is covered by a future skill).
  - Package table (Package | Purpose): `koin-core`, `koin-compose` (`koinInject`), `koin-compose-viewmodel` (`koinViewModel`), `koin-android`/`koin-androidx-compose` (Android convenience). Note platform support: Android/iOS/Desktop full, Web experimental.
- `## Setting Up Koin`: the `initKoin(config)` + `startKoin { modules(...) }` commonMain example; the Android `Application` example (`androidContext`, `androidLogger`); the iOS Swift `doInitKoin` snippet; the Compose-managed `KoinApplication(configuration = koinConfiguration { ... })` alternative.
- `## Defining Modules`: the `module { }` example showing classic DSL (`single<UserRepository> { UserRepositoryImpl() }`, `factory { ProductValidator() }`, `viewModelOf(::ProductViewModel)`) and the compiler-plugin auto-wiring DSL (`single<ProductCalculator>()`, `single<UserRepositoryImpl>() bind UserRepository::class`, `viewModel<ProductViewModel>()`). Include the DSL lifecycle table (`single`/`factory`/`scoped`/`viewModelOf`). Feature-first organization example (`productModule`, `includes(...)`). Platform-specific `expect/actual` module example (`platformModule`). Note: mention the Koin Compiler Plugin gives compile-safe checks; full annotation workflow → [koin-annotations.md](koin-annotations.md).
- `## Injection in Compose`: the `koinInject()`, `koinViewModel<T>()`, `koinViewModel { parametersOf(itemId) }`, keyed `koinViewModel(key = ...)` examples. Injection-as-default-parameter tip. The function table (`koinInject`, `koinViewModel`, `koinActivityViewModel`, `parametersOf`, `get`) — drop the `koinEntryProvider` Nav 3 row or keep it with prose "(Nav 3 wiring — future compose-navigation skill)".
- `## Scopes`: the `scope<CheckoutFlow> { scoped { }; viewModel<...>() }` example; note `activityRetainedScope` on Android.
- `## Koin with MVI`: brief — constructor injection + `koinViewModel()`; replace `[architecture.md]` link with prose "(see the compose-architecture skill for the MVI pattern)".
- `## Testing`: the `verify()` example (`appModule.verify(extraTypes = listOf(SavedStateHandle::class))`); note `io.insert-koin:koin-test:4.2.2` in `commonTest`.
- `## Anti-Patterns`: the table (factory for ViewModels; missing `parametersOf`; `koin-compose` without `koin-compose-viewmodel`; multiple `startKoin`; Android `Context` in `commonMain`). Remove any Hilt mention.
- **Remove** the standalone "Navigation 3 Integration" section (out of scope); fold one sentence into Injection: "Navigation-specific DI (`koinEntryProvider`, `navigation<T>`) is covered by the future compose-navigation skill."

- [ ] **Step 3: Create the file with the Write tool**

- [ ] **Step 4: Run acceptance checks**

```bash
cd skills/compose-di/references
head -1 koin.md                                    # Expect: # Dependency Injection with Koin
grep -ic 'hilt' koin.md                            # Expect: 0
grep -oE '\]\([^)]+\.md[^)#]*' koin.md | sed -E 's/\]\(//' \
  | grep -vE '^(di-concepts|koin|koin-annotations|metro)\.md' || echo "ALL LINKS IN-SKILL"
grep -c '4.2.2' koin.md                            # Expect: >= 1
grep -c 'koinViewModel' koin.md                    # Expect: >= 1
```
Expected: header matches, hilt 0, "ALL LINKS IN-SKILL", version present, koinViewModel present.

- [ ] **Step 5: Commit**

```bash
git add skills/compose-di/references/koin.md
git commit -m "feat(compose-di): add Koin runtime DSL reference"
```

---

## Task 3: references/koin-annotations.md

**Files:**
- Create: `skills/compose-di/references/koin-annotations.md`

**Interfaces:**
- Produces headings: `## Setup (KSP)`, `## Annotations`, `## Generated Modules`, `## Compile-Time Verification`.

- [ ] **Step 1: Acceptance checks**

Start with `# Koin Annotations (KSP)`; zero `hilt`/`Hilt`; no foreign `.md` links; version `2.3.0` present; includes the KSP Gradle setup, the annotation-to-DSL table, and the generated-module usage.

- [ ] **Step 2: Write the file**

Expand from the "Annotations (KSP)" section of source `koin.md`, refreshed to 2.3.0:

- Intro: "Compile-time-safe Koin via KSP code generation. Layer this on top of [koin.md](koin.md) when you want the graph verified at build time. Multiplatform-capable."
- `## Setup (KSP)`: the Gradle block — `plugins { id("com.google.devtools.ksp") }`; `commonMain` dep `io.insert-koin:koin-annotations:2.3.0` (`// verify latest`); the generated-source `kotlin.srcDir("build/generated/ksp/metadata/commonMain/kotlin")`; per-target compiler deps `add("kspCommonMainMetadata", "io.insert-koin:koin-ksp-compiler:2.3.0")` and `add("kspAndroid", ...)` etc.; the `ksp { arg("KOIN_USE_COMPOSE_VIEWMODEL", "true"); arg("KOIN_CONFIG_CHECK", "true") }` args.
- `## Annotations`: the table (Annotation | Equivalent DSL | Purpose): `@Single`, `@Factory`, `@KoinViewModel`, `@InjectedParam`, `@Module` + `@ComponentScan`. Add `@Named` (qualifier) and `@Provided` rows. Show a small example:

  ```kotlin
  @Single
  class UserRepositoryImpl(private val api: Api) : UserRepository

  @KoinViewModel
  class ProductViewModel(private val repository: ProductRepository) : ViewModel()

  @Module
  @ComponentScan("com.example.feature.product")
  class ProductModule
  ```
- `## Generated Modules`: use the generated `.module` extension — `startKoin { modules(ProductModule().module) }`. Combine with hand-written DSL modules via `includes(...)`.
- `## Compile-Time Verification`: `KOIN_CONFIG_CHECK=true` makes missing bindings fail the build (the compile-time analogue of runtime `verify()` in [koin.md](koin.md)). Note this is how Koin Annotations closes the gap with compile-time frameworks like [metro.md](metro.md).

- [ ] **Step 3: Create the file with the Write tool**

- [ ] **Step 4: Run acceptance checks**

```bash
cd skills/compose-di/references
head -1 koin-annotations.md                                    # Expect: # Koin Annotations (KSP)
grep -ic 'hilt' koin-annotations.md                            # Expect: 0
grep -oE '\]\([^)]+\.md[^)#]*' koin-annotations.md | sed -E 's/\]\(//' \
  | grep -vE '^(di-concepts|koin|koin-annotations|metro)\.md' || echo "ALL LINKS IN-SKILL"
grep -c '2.3.0' koin-annotations.md                            # Expect: >= 1
grep -c '@KoinViewModel' koin-annotations.md                   # Expect: >= 1
```
Expected: header matches, hilt 0, "ALL LINKS IN-SKILL", version present, annotation present.

- [ ] **Step 5: Commit**

```bash
git add skills/compose-di/references/koin-annotations.md
git commit -m "feat(compose-di): add Koin Annotations (KSP) reference"
```

---

## Task 4: references/metro.md

**Files:**
- Create: `skills/compose-di/references/metro.md`

**Interfaces:**
- Produces headings: `## Setup`, `## Dependency Graph`, `## Constructor Injection`, `## Providing Bindings`, `## Contributions`, `## Scoping`, `## Testing`.

- [ ] **Step 1: Acceptance checks**

Start with `# Dependency Injection with Metro`; zero `hilt`/`Hilt`; no foreign `.md` links; version `1.3.2` and plugin id `dev.zacsweers.metro` present; includes `@DependencyGraph`, `@Inject`, `@Binds`, `@ContributesBinding`, `@SingleIn`, and `createGraph` examples.

- [ ] **Step 2: Write the file**

Author fresh from Metro documentation (v1.3.2). All annotations import from `dev.zacsweers.metro.*`.

- Intro: "Metro is a compile-time dependency-injection framework for Kotlin Multiplatform — a Kotlin compiler plugin that validates the dependency graph at build time (no KAPT/KSP). It draws on Dagger, Anvil, and kotlin-inject. Reach for Metro when you want full build-time graph validation or are migrating from Dagger/Anvil/kotlin-inject. For the default runtime approach see [koin.md](koin.md); for framework-agnostic principles see [di-concepts.md](di-concepts.md)."
- `## Setup`: the Gradle plugin block:

  ```kotlin
  plugins {
      kotlin("multiplatform")
      id("dev.zacsweers.metro") version "1.3.2"   // verify latest
  }
  ```
  Note: applying the plugin adds the runtime; targets JVM/Android/iOS/JS/Wasm/Native.
- `## Dependency Graph`: the graph interface with a scope + accessor:

  ```kotlin
  import dev.zacsweers.metro.AppScope
  import dev.zacsweers.metro.DependencyGraph
  import dev.zacsweers.metro.createGraph

  @DependencyGraph(AppScope::class)
  interface AppGraph {
      val repository: Repository
  }

  val appGraph = createGraph<AppGraph>()
  val repository = appGraph.repository
  ```
  Explain the graph factory pattern for runtime seeds (verify signature against docs):

  ```kotlin
  import dev.zacsweers.metro.Provides
  import dev.zacsweers.metro.createGraphFactory

  @DependencyGraph(AppScope::class)
  interface AppGraph {
      val repository: Repository
      @DependencyGraph.Factory
      interface Factory {
          fun create(@Provides config: AppConfig): AppGraph
      }
  }

  val appGraph = createGraphFactory<AppGraph.Factory>().create(config)
  ```
- `## Constructor Injection`: `@Inject class Repository(private val apiClient: ApiClient)` — annotate the class; Metro wires constructor params.
- `## Providing Bindings`:
  - `@Binds` for interface→impl inside a graph: `@Binds val RepositoryImpl.bind: Repository`.
  - `@Provides` inside a `@BindingContainer` for values you construct manually:

    ```kotlin
    import dev.zacsweers.metro.BindingContainer
    import dev.zacsweers.metro.ContributesTo
    import dev.zacsweers.metro.Provides

    @ContributesTo(AppScope::class)
    @BindingContainer
    object NetworkBindings {
        @Provides fun provideHttpClient(): HttpClient = HttpClient()
    }
    ```
- `## Contributions`: `@ContributesTo(scope)` aggregates a binding container into any graph of that scope across modules; `@ContributesBinding(scope)` contributes an implementation as its supertype:

  ```kotlin
  import dev.zacsweers.metro.ContributesBinding
  import dev.zacsweers.metro.Inject

  @ContributesBinding(AppScope::class)
  @Inject
  class RepositoryImpl(private val apiClient: ApiClient) : Repository
  ```
  This is the multi-module story — feature modules contribute; the app graph aggregates without explicit wiring.
- `## Scoping`: `@SingleIn(AppScope::class)` makes a binding a singleton within that scope:

  ```kotlin
  import dev.zacsweers.metro.SingleIn

  @SingleIn(AppScope::class)
  @ContributesBinding(AppScope::class)
  @Inject
  class DatabaseImpl : Database
  ```
  Custom scopes are declared as scope marker classes/annotations (verify exact declaration syntax against the Metro docs for your version).
- `## Testing`: replace real bindings with fakes via a dynamic graph:

  ```kotlin
  import dev.zacsweers.metro.createDynamicGraph

  @BindingContainer
  object FakeBindings {
      @Provides fun provideRepository(): Repository = FakeRepository()
  }

  val testGraph = createDynamicGraph<AppGraph>(FakeBindings)
  ```
  Because the graph is validated at compile time, most wiring errors surface at build rather than in tests.
- `## Metro vs Koin`: one short paragraph — Metro validates at compile time with no runtime container and no KSP; Koin (default, [koin.md](koin.md)) is runtime DSL with optional KSP compile-checks ([koin-annotations.md](koin-annotations.md)). Choose Metro for build-time guarantees / Dagger-style migration; choose Koin for lower ceremony and the broadest CMP ecosystem.
- Add a top note: "API verified against Metro 1.3.2 docs; re-verify `@DependencyGraph.Factory` and assisted-injection signatures against the current Metro documentation before use."

- [ ] **Step 3: Create the file with the Write tool**

- [ ] **Step 4: Run acceptance checks**

```bash
cd skills/compose-di/references
head -1 metro.md                                   # Expect: # Dependency Injection with Metro
grep -ic 'hilt' metro.md                           # Expect: 0
grep -oE '\]\([^)]+\.md[^)#]*' metro.md | sed -E 's/\]\(//' \
  | grep -vE '^(di-concepts|koin|koin-annotations|metro)\.md' || echo "ALL LINKS IN-SKILL"
grep -c 'dev.zacsweers.metro' metro.md             # Expect: >= 1
grep -c '@DependencyGraph' metro.md                # Expect: >= 1
grep -c '1.3.2' metro.md                           # Expect: >= 1
```
Expected: header matches, hilt 0, "ALL LINKS IN-SKILL", plugin id present, graph annotation present, version present.

- [ ] **Step 5: Commit**

```bash
git add skills/compose-di/references/metro.md
git commit -m "feat(compose-di): add Metro compile-time DI reference"
```

---

## Task 5: SKILL.md (router)

**Files:**
- Create: `skills/compose-di/SKILL.md`

**Interfaces:**
- Consumes: the four reference filenames from Tasks 1-4.

- [ ] **Step 1: Acceptance checks**

Valid YAML frontmatter with `name: compose-di` and `description` starting with `Use when`; a `<HARD-GATE>`; a `## Checklist` instructing a todo per item; a framework decision table naming Koin, Koin Annotations, Metro; `## Core Rules` with `→ references/<file>.md` pointers to all four references; a `## Red Flags` table; zero `hilt`/`Hilt`; NO `Quick Routing`; every `references/*.md` pointer resolves.

- [ ] **Step 2: Write the file**

```markdown
---
name: compose-di
description: Use when setting up or refactoring dependency injection in a Compose Multiplatform app — choosing between Koin, Koin Annotations, and Metro; writing modules or graphs; injecting ViewModels; or scoping dependencies. Koin is the default.
---

# Compose Multiplatform Dependency Injection

Dependency injection for Compose Multiplatform. **Koin is the default** — mature,
low-ceremony, first-class on every CMP target. Add **Koin Annotations** for
compile-time safety, or choose **Metro** when you want full build-time graph
validation without KSP.

<HARD-GATE>
- Inject through constructors. NEVER field injection (`lateinit var` + framework annotation).
- Depend on interfaces, not concrete implementations, at module boundaries.
- Call `startKoin` exactly once, at the app entry point.
- NEVER leak DI-framework types (Koin `Module`, Metro graph) into the domain layer.
- Android `Context` must never appear in a `commonMain` Koin module — use `expect/actual` platform modules.
</HARD-GATE>

## Checklist

Create a todo for each item and complete them in order:

1. Read the existing DI setup — which framework, where `startKoin`/the graph lives, module layout.
2. Pick the framework per the decision table (default: Koin). Respect an existing choice.
3. Apply the Core Rules — constructor injection, interface binding, correct scope.
4. Load the relevant reference for framework specifics.
5. Check the work against the Red Flags table.
6. Add graph verification (Koin `verify()` / `KOIN_CONFIG_CHECK` / Metro build-time check).

## Framework Decision

| | Koin (default) | Koin Annotations | Metro |
|---|---|---|---|
| Resolution | Runtime DSL | KSP codegen on Koin | Compile-time graph |
| Error detection | Runtime (`verify()` in tests) | Build-time (`KOIN_CONFIG_CHECK`) | Build-time (compiler plugin) |
| Setup | Lowest (DSL modules) | + KSP config | Gradle compiler plugin |
| CMP targets | All (Web experimental) | All | JVM/Android/iOS/JS/Wasm/Native |
| Reach for it when | Default; broad ecosystem, least ceremony | You want Koin + compile-time checks | Build-time guarantees; Dagger/Anvil migration |

## Core Rules

### Constructor injection + interface binding
Inject via constructor; bind interfaces to implementations at module/graph
boundaries so tests can swap fakes without mocking the framework.
→ principles, scope lifecycle, module organization: [references/di-concepts.md](references/di-concepts.md)

### Koin runtime DSL (default)
`module { single<Repo> { RepoImpl(get()) }; viewModelOf(::ScreenViewModel) }`,
`startKoin { modules(...) }` once, `koinViewModel()` / `koinInject()` in Compose.
→ packages, setup, modules, Compose injection, scopes, testing: [references/koin.md](references/koin.md)

### Compile-time safety on Koin
Adopt Koin Annotations (`@Single`, `@KoinViewModel`, `@Module` + `@ComponentScan`)
with KSP and `KOIN_CONFIG_CHECK` to verify the graph at build time.
→ KSP setup and annotations: [references/koin-annotations.md](references/koin-annotations.md)

### Metro compile-time graph
`@DependencyGraph(AppScope::class)`, `@Inject` constructors,
`@ContributesBinding`, `@SingleIn` — validated by the compiler plugin.
→ graph, bindings, contributions, scoping: [references/metro.md](references/metro.md)

## Red Flags — STOP

| Smell | Fix |
|---|---|
| Field injection (`lateinit var` + annotation) | Constructor injection |
| Depending on a concrete class across a boundary | Bind and depend on an interface |
| God-module: everything a `single` | Feature-first modules; `factory`/`scoped` per real lifetime |
| `startKoin` called more than once | Call once at app entry; `loadKoinModules` for dynamic additions |
| `factory { MyViewModel() }` for a ViewModel | `viewModelOf(::MyViewModel)` — lifecycle-aware |
| Android `Context` in a `commonMain` module | `expect/actual` platform modules |
| No graph verification | Koin `verify()` / `KOIN_CONFIG_CHECK` / Metro build check |
| DI-framework types in the domain layer | Keep DI at the composition root; domain stays framework-free |
```

- [ ] **Step 3: Create the file with the Write tool**

- [ ] **Step 4: Run acceptance checks**

```bash
cd skills/compose-di
sed -n '1,5p' SKILL.md
grep -c '^name: compose-di$' SKILL.md              # Expect: 1
grep -c '^description: Use when' SKILL.md          # Expect: 1
grep -c '<HARD-GATE>' SKILL.md                     # Expect: 1
grep -c '## Checklist' SKILL.md                    # Expect: 1
grep -c '## Red Flags' SKILL.md                    # Expect: 1
grep -c 'Quick Routing' SKILL.md                   # Expect: 0
grep -ic 'hilt' SKILL.md                           # Expect: 0
for f in $(grep -oE 'references/[a-z-]+\.md' SKILL.md | sort -u); do
  test -f "$f" && echo "OK $f" || echo "MISSING $f"
done                                               # Expect: OK for all four
```
Expected: frontmatter greps 1, HARD-GATE/Checklist/Red Flags each 1, Quick Routing 0, hilt 0, all four references OK.

- [ ] **Step 5: Commit**

```bash
git add skills/compose-di/SKILL.md
git commit -m "feat(compose-di): add SKILL.md router with framework decision table"
```

---

## Task 6: README + cross-link verification

**Files:**
- Modify: `README.md`

- [ ] **Step 1: Acceptance checks**

README Skills table lists `compose-di`; roadmap no longer lists DI as pending; repo-wide cross-link check for the compose-di skill passes.

- [ ] **Step 2: Edit the README**

Add a row to the Skills table (after the compose-architecture row):

```markdown
| [compose-di](skills/compose-di/SKILL.md) | Dependency injection: Koin, Koin Annotations, Metro |
```

In the Roadmap paragraph, remove "dependency injection," from the pending list (it now ships).

- [ ] **Step 3: Apply the edit with the Edit tool**

- [ ] **Step 4: Run cross-link check for compose-di**

```bash
cd skills/compose-di
fail=0
for src in SKILL.md references/*.md; do
  dir=$(dirname "$src")
  for link in $(grep -oE '\]\(([^)]+\.md)' "$src" | sed -E 's/\]\(//;s/#.*//'); do
    case "$link" in
      references/*) target="$link" ;;
      *) target="$dir/$link" ;;
    esac
    [ -f "$target" ] || { echo "BROKEN: $src -> $link"; fail=1; }
  done
done
[ $fail -eq 0 ] && echo "ALL CROSS-LINKS RESOLVE"
```
Expected: "ALL CROSS-LINKS RESOLVE", no BROKEN lines.

- [ ] **Step 5: Commit**

```bash
git add README.md
git commit -m "docs: add compose-di to skills index"
```

---

## Self-Review

**Spec coverage:**
- Structure mirrors compose-architecture (skills/ only, no plugin) → Tasks 1-6 + Global Constraints. ✓
- Hilt excluded → every task checks `grep -ic hilt` = 0. ✓
- Four references (di-concepts, koin, koin-annotations, metro) → Tasks 1-4. ✓
- Koin as default → stated in di-concepts, koin, SKILL.md decision table + intro. ✓
- Auto-trigger description → Task 5 frontmatter check. ✓
- Current versions (Koin 4.2.2, Koin Annotations 2.3.0, Metro 1.3.2) → grep checks in Tasks 2/3/4 + `// verify latest` comments. ✓
- Strong-enforcement SKILL.md + framework decision table → Task 5. ✓
- Inline pointers, no Quick Routing → Task 5 (`grep Quick Routing` = 0). ✓
- In-skill links only (no cross-skill .md) → link-filter check in every reference task; architecture/testing/nav references converted to prose. ✓

**Placeholder scan:** No "TBD"/"similar to". All Kotlin/Gradle blocks are concrete. Metro `@DependencyGraph.Factory`/scope-declaration carry explicit "verify against docs" notes rather than being left blank (dependency-verification rule, not a placeholder). ✓

**Type/name consistency:** `UserRepository`/`UserRepositoryImpl` used across di-concepts, koin-annotations, metro. `Repository`/`RepositoryImpl`, `ApiClient`, `AppGraph`, `AppScope` consistent within metro.md. `ProductViewModel`/`ProductRepository` consistent across koin.md and koin-annotations.md. SKILL.md pointers match the four filenames created in Tasks 1-4. ✓
