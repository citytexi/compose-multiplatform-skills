---
name: compose-di
description: Use when setting up or refactoring dependency injection in a Compose Multiplatform app — choosing between Koin, Koin Annotations, and Metro; writing modules or graphs; injecting ViewModels; or scoping dependencies. Koin is the default.
---

# Compose Multiplatform Dependency Injection

Dependency injection for Compose Multiplatform. Koin is the default, because it is mature,
low-ceremony, and first-class on every CMP target. Add Koin Annotations for compile-time safety,
or choose Metro when you want full build-time graph validation without KSP.

<non-negotiables>
- Inject dependencies through the constructor, never by field injection (`lateinit var` +
  framework annotation), because field injection couples the class to the framework and hides
  its dependencies from the type signature.
- Depend on interfaces, not concrete implementations, at module and graph boundaries, because
  tests can then swap in fakes without mocking the DI framework.
- Call `startKoin` exactly once, at the app entry point, because a second call throws
  "A Koin Application has already been started".
- Keep DI-framework types (Koin `Module`, Metro graph) at the composition root, never in the
  domain layer, because a domain coupled to the framework can no longer be built and tested
  without it.
- Bind Android `Context` through `expect/actual` platform modules, never in a `commonMain` Koin
  module, because `Context` is Android-only and breaks the multiplatform build.
</non-negotiables>

## Checklist

Create a todo for each item and complete them in order:

1. Read the existing DI setup — which framework, where `startKoin`/the graph lives, module layout.
2. Pick the framework per the decision table (default: Koin). Respect an existing choice.
3. Apply the Core Rules below.
4. Before writing or reviewing code from a rule, open the reference its pointer names.
5. Add graph verification (Koin `verify()` / `KOIN_CONFIG_CHECK` / Metro build-time check).
6. Check the work against the non-negotiables and the Red Flags table.

## Core Rules

### Framework choice
Keep the framework the project already uses; for a new graph, pick from the decision table with
Koin as the default, because the three differ in when wiring errors surface.
→ When choosing between Koin, Koin Annotations, and Metro, read [references/di-concepts.md](references/di-concepts.md) — the framework decision table: resolution, error detection, setup, CMP targets, and when to reach for each.

### Scope by lifetime
Give each binding the scope of its real lifetime — `single<Repo> { RepoImpl(get()) }` app-wide,
`factory`/`scoped` for shorter lives — in feature modules passed to `startKoin { modules(...) }`,
because over-scoping wastes memory and under-scoping creates redundant instances.
→ When writing modules or choosing a scope, read [references/di-concepts.md](references/di-concepts.md) — principles, scope lifecycle, and module organization; and [references/koin.md](references/koin.md) — packages, setup, module DSL, platform modules, and scopes.

### ViewModels in Compose
Declare ViewModels with `viewModelOf(::ScreenViewModel)` and resolve them with `koinViewModel()`,
other dependencies with `koinInject()`, because the ViewModel declaration is lifecycle-aware.
→ When injecting into a composable or a ViewModel, read [references/koin.md](references/koin.md) — Compose injection, runtime parameters, testing with `verify()`, and common mistakes.

### Compile-time safety on Koin
Adopt Koin Annotations (`@Single`, `@KoinViewModel`, `@Module` + `@ComponentScan`) with KSP and
`KOIN_CONFIG_CHECK` when Koin needs build-time checks, because missing bindings then fail the
build while Koin's runtime DSL and ecosystem stay.
→ When adding compile-time checks to Koin, read [references/koin-annotations.md](references/koin-annotations.md) — KSP setup, the annotations, and generated modules.

### Metro compile-time graph
Build a Metro graph with `@DependencyGraph(AppScope::class)`, `@Inject` constructors,
`@ContributesBinding`, and `@SingleIn`, because the compiler plugin validates the whole graph and
wiring errors fail the build.
→ When the project uses or adopts Metro, read [references/metro.md](references/metro.md) — graph, bindings, contributions, scoping, and testing.

## Red Flags

| Smell | Do instead | Why |
|---|---|---|
| Field injection (`lateinit var` + annotation) | Constructor injection | Non-negotiable 1. |
| Depending on a concrete class across a boundary | Bind and depend on an interface | Non-negotiable 2. |
| `startKoin` called more than once | Call once at app entry; `loadKoinModules` for dynamic additions | Non-negotiable 3. |
| Android `Context` in a `commonMain` module | `expect/actual` platform modules | Non-negotiable 5. |
| No graph verification | Koin `verify()` / `KOIN_CONFIG_CHECK` / Metro build check | Missing declarations then surface only at runtime. |
| DI-framework types in the domain layer | Keep DI at the composition root; domain stays framework-free | Non-negotiable 4. |
