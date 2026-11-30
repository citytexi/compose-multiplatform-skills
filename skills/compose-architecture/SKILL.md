---
name: compose-architecture
description: Use when designing or refactoring Compose Multiplatform (CMP) screen architecture, modeling MVI state, choosing a state owner, or fixing architecture anti-patterns. Covers Event/State/Effect, domain layer, module rules, and overengineering avoidance.
---

# Compose Multiplatform Architecture (MVI)

Screen architecture and state management for Compose Multiplatform using MVI (Model-View-Intent).
MVI is the default pattern for CMP — a single `onEvent()` entry point, immutable state, and
one-shot effects — because its parts (`StateFlow`, `Channel`, a `data class`) are plain
multiplatform Kotlin, so a screen's whole contract lives in `commonMain`.

<non-negotiables>
- Keep business logic — validation, calculations, data loading, submit enablement — in the
  ViewModel or domain layer, never inside a composable body, because there it forks the source of
  truth, hurts testability, and reruns during composition.
- Decide the state owner before writing screen code, because the owner decides where every other
  piece of state and logic lives.
- Follow an existing project's MVI conventions and base classes, never forcing a migration or
  introducing a competing base class, because a forced migration is churn without value and
  creates team friction.
- Keep canonical values in state and derive display values at the UI boundary, never storing
  duplicated derived data, because stored copies drift from the canonical value and pre-baked
  display strings lock the state to one locale.
</non-negotiables>

## Checklist

Create a todo for each item and complete them in order:

1. Read the existing code first — conventions, base classes, file layout. For a
   small ask, read only the relevant files.
2. Identify the concern — state owner, MVI contract, state shape, or an
   anti-pattern.
3. Apply the Core Rules below.
4. Before writing or reviewing code from a rule, open the reference its pointer names.
5. Write the minimal correct solution — no overengineering.
6. Check the work against the non-negotiables and the Red Flags table.

## Core Rules

### Source of truth
One screen state holder owns `StateFlow<State>`, visual-only concerns stay in local Compose state,
and persisted data lives in the repository. Do not mix them: the ViewModel brings lifecycle
integration, while local state keeps the smallest scope and the easiest reuse.
→ When choosing a state owner or deciding where logic and state live, read [references/architecture.md](references/architecture.md) — state owner selection, where logic belongs, and state slicing.

### Domain layer
The domain layer is pure business logic with zero platform imports, so it runs in `commonTest`.
Repository interfaces live in domain and implementations in data, because the domain declares the
interfaces and the data layer implements them (dependency inversion).
→ When writing a domain model, a repository interface, or a mapper, read [references/architecture.md](references/architecture.md) — the domain layer rules and an example.

### Use cases
Write a use case only for multi-step orchestration, never as a pass-through around a single
repository call, because a wrapper that only forwards one call is ceremony.
→ When deciding whether logic earns a use case, read [references/clean-code.md](references/clean-code.md) — when a use case is useful and when it is ceremony.

### Module dependencies
Organize by feature. `feature:impl` never depends on another `feature:impl`, because that risks a
cycle, and `core:*` never depends on features, because core cannot depend on its consumers.
→ When adding a module or a dependency between modules, read [references/architecture.md](references/architecture.md) — the module dependency rules and the forbidden edges.

### Inter-feature communication
Cross-feature contact goes through an `:api` module or a shared `core` repository, never another
feature's ViewModel, because the `:api` contract stays a leaf dependency with no impl dependency.
→ When one feature must navigate to, react to, or read data from another, read [references/architecture.md](references/architecture.md) — inter-feature communication patterns and anti-patterns.

### MVI contract
`Event` is the only input, processed by a single `onEvent()`, and `State` is an immutable
`data class` fully describing the render, because `onEvent()` is then the single decision point
for every event and the same state always renders the same screen.
→ When defining a screen's contract or ViewModel, read [references/mvi.md](references/mvi.md) — the full pattern, event naming, and examples.

### Effects
Deliver a one-off command (navigate, snackbar) as an `Effect` over a `Channel`, never stored as
consumable state, because a state flag needs consume logic to flip it back, a classic bug source.
→ When sending navigation, a snackbar, or another one-off command, read [references/mvi.md](references/mvi.md) — effects and effect delivery.

### Orbit MVI
Orbit is one implementation of this MVI pattern, not a competitor: it supplies the container, the
state stream and the side-effect stream, so the same rules still apply.
→ When using the Orbit MVI library, read [references/orbit-mvi.md](references/orbit-mvi.md) — container, `intent`, `reduce`, and when to reach for Orbit.

### State shape
Model state as an immutable `data class` with immutable collections, with trivial derivations as
computed properties, because mutable collections and lambdas in state defeat Compose skipping.
→ When shaping state for a form or calculator, read [references/state-modeling.md](references/state-modeling.md) — forms, calculators, and the four-bucket model.

### One ViewModel per feature
One feature ViewModel, one state, one `onEvent()`, because a god-ViewModel's blast radius is too
large and its ownership hard to trace.
→ When a screen's ViewModel or event model grows, read [references/clean-code.md](references/clean-code.md) — decision rules, naming, and import hygiene.

### Three types, not four
Use 3-type MVI, not 4-type, because for most screens `onEvent()` updating state directly is simpler
and more readable than a separate `Result` type.
→ When tempted to add a `Result`/`PartialState` type, read [references/clean-code.md](references/clean-code.md) — the rare case that earns a fourth type, with bad-versus-good code.

### Base classes
Add no base class until 10+ features share real boilerplate, because an early base abstraction
replaces feature code.
→ When considering a shared base ViewModel, read [references/clean-code.md](references/clean-code.md) — when a generic base ViewModel helps.

## Red Flags

| Smell | Do instead | Why |
|---|---|---|
| Business logic in a composable body | Move to ViewModel/domain; composable only renders | Non-negotiable 1. |
| One-off event stored as `showX: Boolean` in state | Deliver via `Effect` over a `Channel` | Event replay on config change, stale effects. |
| Duplicated derived data (`total` + `formattedTotal` stored) | Keep canonical value; derive via computed property | Non-negotiable 4. |
| ViewModel doing platform work (share, nav, analytics) | Emit an `Effect`; handle in the Route composable | Breaks testability, couples the ViewModel to the platform. |
| Pre-baked display strings in state | Keep canonical values until the presentation boundary | Non-negotiable 4. |
| Forcing MVI onto an existing codebase | Respect existing patterns; new features only | Non-negotiable 3. |

→ When a smell needs a worked fix, read [references/anti-patterns.md](references/anti-patterns.md) — the full table and bad-versus-good examples.
