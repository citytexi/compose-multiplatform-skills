# compose-architecture Skill Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Author the first skill of the Compose Multiplatform skills library — `compose-architecture` — an MVI-only architecture and state-management skill in superpowers multi-skill format.

**Architecture:** A flat skills repository (no plugin packaging). One skill folder `skills/compose-architecture/` holds a strong-enforcement `SKILL.md` router plus five focused reference files under `references/`. Content is adapted from the Meet-Miyani/compose-skill knowledge base, stripped of all MVVM material. The SKILL.md links each reference with inline contextual pointers (no centralized routing table).

**Tech Stack:** Markdown only. Kotlin appears inside fenced code blocks as illustrative content. No build system, no tests-as-code — verification is structural (frontmatter validity, grep assertions, cross-link resolution).

## Global Constraints

- Skill folder: `skills/compose-architecture/`. Reference subfolder: `skills/compose-architecture/references/`.
- Exactly five references: `architecture.md`, `mvi.md`, `state-modeling.md`, `clean-code.md`, `anti-patterns.md`.
- **MVI-only.** No MVVM anywhere — no `mvvm.md`, no "MVI vs MVVM" tables, no "Choose MVVM when" guidance. Where source content branched to MVVM, keep only the MVI path.
- No `.claude-plugin/`, `plugin.json`, or `marketplace.json`.
- Activation is auto-triggering: frontmatter `description` starts with "Use when ...".
- SKILL.md uses strong enforcement: `<HARD-GATE>`, a Checklist ("create a todo per item"), and a Red Flags table.
- Reference links are inline contextual pointers placed at the relevant rule (`→ references/<file>.md`). No Quick Routing table.
- Cross-links between reference files must point only to files that exist in this skill (the five above). Remove any source link to a non-existent file (`performance.md`, `ui-ux.md`, `networking-ktor.md`, `navigation-*`, `lists-grids.md`, `compose-essentials.md`, `animations.md`, `cross-platform.md`, etc.). Replace with inline prose or drop the pointer.
- Skill `name` frontmatter field must equal the folder name: `compose-architecture`.

---

## File Structure

- `skills/compose-architecture/SKILL.md` — router: HARD-GATE, checklist, core rules with inline pointers, Red Flags table.
- `skills/compose-architecture/references/architecture.md` — state owner selection, domain layer, module rules, effect delivery, state collection/slicing, adapting to existing projects (MVI-only).
- `skills/compose-architecture/references/mvi.md` — Event/State/Effect 3-type pattern, event naming, event processing flow, screen state holder anatomy, UI rendering boundary, code examples.
- `skills/compose-architecture/references/state-modeling.md` — forms/calculators four-bucket model, computed properties, avoiding duplicated state.
- `skills/compose-architecture/references/clean-code.md` — disciplined vs bloated vs overengineered MVI, decision rules, comparison table, feature-first org, naming, import hygiene.
- `skills/compose-architecture/references/anti-patterns.md` — cross-cutting anti-patterns table + BAD/GOOD examples (self-contained links only).
- `README.md` — repository overview (modify existing stub).

Order of implementation: references first (Tasks 1-5) so their section headings are known, then SKILL.md (Task 6) whose inline pointers reference those headings, then README (Task 7).

---

## Task 1: references/architecture.md

**Files:**
- Create: `skills/compose-architecture/references/architecture.md`

**Interfaces:**
- Produces: section headings other files link to — `## Choosing a State Owner`, `## Domain Layer`, `## Module Dependency Rules`, `## Effect Delivery`, `## State Collection and Slicing`, `## Where Logic Belongs`, `## Adapting to Existing Projects`.

- [ ] **Step 1: Define acceptance checks (write them into the task, verify at Step 4)**

The file must:
1. Start with `# Architecture & State Management (MVI)`.
2. Contain zero occurrences of `MVVM` / `mvvm` (case-insensitive).
3. Contain no markdown link to any file other than `mvi.md`, `state-modeling.md`, `clean-code.md`, `anti-patterns.md`.
4. Include the "Choosing a State Owner" table, Domain Layer table + Kotlin example, Module Dependency Rules block, Effect Delivery guidance, State Collection and Slicing, Where Logic Belongs table, Adapting to Existing Projects table.

- [ ] **Step 2: Write the file**

Author `skills/compose-architecture/references/architecture.md` with this content (adapted from source, MVVM removed):

- Intro line: "Shared architecture concepts for MVI screens. See [mvi.md](mvi.md) for the Event/State/Effect pattern and [state-modeling.md](state-modeling.md) for form/derived state."
- **Preservation rule** paragraph: preserve an existing coherent MVI (or variant) pattern unless the user asks to migrate or it cannot satisfy a required constraint.
- `## Source of Truth`: Screen behavior = `StateFlow<ScreenState>` owned by the screen state holder (often a ViewModel); Persisted data = repository/database/remote; Local visual-only = local Compose state. "Do not mix them."
- `## Choosing a State Owner` table:

  | Situation | Default owner | Why |
  |---|---|---|
  | Visual state for one composable subtree | Local Compose state | Smallest scope, easiest reuse |
  | Complex UI logic, no business/data responsibilities | Plain state holder class | Testable without ViewModel |
  | Screen-level business rules, async, persistence, effects | ViewModel | Lifecycle integration, screen state ownership |

  Follow with: "A ViewModel is one implementation of a screen state holder, not a requirement for every composable."
- `## When to Use Lighter Patterns`: presentational leaf composables; small screens with trivial local state and no async/persistence; prototypes; do not invent reducers/result types/global frameworks unless they earn their keep.
- `## Domain Layer` table (Rule | Rationale): zero platform imports; domain models ≠ DTOs/entities; repository interfaces in domain, impls in data; mappers at data boundary; use cases only for multi-step orchestration. Include the Kotlin example (`Item`, `ItemRepository`, `CreateItemUseCase`) verbatim from source. Change the mappers-row rationale link "(see networking-ktor.md)" to plain text "(mappers live at the data boundary)".
- `## Inter-Feature Communication` table (Need | Pattern | Why): event bus (`SharedFlow`); feature API contract (`:api` module); feature API + callback; shared repository in `core`. List anti-patterns: importing another feature's ViewModel, god event bus, cross-feature data via `CompositionLocal`. Remove the source's link to `navigation-3-di.md`; replace with plain prose "(split features into `:api` and `:impl` modules)".
- `## Module Dependency Rules`: include the `app -> ...` dependency text block and the Forbidden table verbatim.
- `## Effect Delivery`: `Channel<Effect>(Channel.BUFFERED)` with `receiveAsFlow()` as default; `SharedFlow(replay=0)` acceptable for fire-and-forget; preserve existing `SharedFlow` mechanism when consistent.
- `## Reactive Data Collection`: include the `collectData()` Kotlin example verbatim; note Room/DataStore Flow queries auto-re-emit; map data-layer types to domain models at the repository boundary.
- `## State Collection and Slicing`: Route collects `StateFlow<ScreenState>`, Screen receives state, leaves receive only what they need, leaves do not observe the ViewModel. Callbacks at boundaries: `onEvent(Event)` at route/screen boundary; leaves prefer specific callbacks; reusable components must not know the event contract or ViewModel type. (Drop the MVVM callback bullet.)
- `## Where Logic Belongs` table (Logic | Where): validation, calculations, async orchestration, side effects, local UI state. End: "Not acceptable in composables: validation, derived totals, data loading, submit enablement, business decisions."
- `## Adapting to Existing Projects` table (Project has | Action) — keep only MVI-relevant rows: MVI with base class → use it (link `[mvi.md](mvi.md)`); plain state holder classes → valid, move to ViewModel only when async/persistence/lifecycle needed; 4-type MVI (Event, Result, State, Effect) → use `Result` as the project expects, don't strip out; no architecture → choose MVI, trivial screens can use local state. **Remove the MVVM row.**
- `## Scaling Notes`: small screens one file for contract + ViewModel; medium split contract/ViewModel/screen/route; large extract calculation/validation/formatting; do not create nested state holders per card/section by default.

- [ ] **Step 3: Create the file with the Write tool**

- [ ] **Step 4: Run acceptance checks**

```bash
cd skills/compose-architecture/references
head -1 architecture.md                                   # Expect: # Architecture & State Management (MVI)
grep -ic 'mvvm' architecture.md                            # Expect: 0
grep -oE '\]\([^)]+\.md[^)]*\)' architecture.md | sort -u  # Expect: only (mvi.md) (state-modeling.md) (clean-code.md) (anti-patterns.md), each optionally with #anchor
grep -c '## Choosing a State Owner' architecture.md        # Expect: 1
grep -c '## Module Dependency Rules' architecture.md       # Expect: 1
```
Expected: header matches, MVVM count 0, no foreign `.md` links, both section greps return 1.

- [ ] **Step 5: Commit**

```bash
git add skills/compose-architecture/references/architecture.md
git commit -m "feat(compose-architecture): add architecture reference (MVI-only)"
```

---

## Task 2: references/mvi.md

**Files:**
- Create: `skills/compose-architecture/references/mvi.md`

**Interfaces:**
- Consumes: links to `architecture.md` headings from Task 1 (`#choosing-a-state-owner`, `#effect-delivery`, `#state-collection-and-slicing`, `#domain-layer`, `#where-logic-belongs`).
- Produces: headings `## The 3 MVI Types`, `## Event Naming`, `## Event Processing Flow`, `## Screen State Holder Anatomy`, `## UI Rendering Boundary`, `## Code Examples`.

- [ ] **Step 1: Define acceptance checks**

The file must: start with `# MVI (Event/State/Effect)`; contain zero `MVVM`/`mvvm`; contain no `.md` link outside the five in-skill files; include the Event Naming table, the Event Processing Flow text block, and the three GOOD Kotlin examples (contract; ViewModel with `onEvent`; Route/Screen split).

- [ ] **Step 2: Write the file**

Author with content adapted from source `mvi.md`, MVVM references removed:

- Intro: "MVI pattern: a sealed `Event` contract processed by a single `onEvent()` entry point. For shared architecture concepts, see [architecture.md](architecture.md)."
- `## The 3 MVI Types`: **Event** (only input from UI, processed by single `onEvent()`); **State** (immutable `data class` fully describing render; one per screen via `StateFlow<State>`; equality-friendly; computed properties OK for trivial derivations; store canonical values, derive at UI boundary); **Effect** (one-off UI commands: navigate, snackbar, haptic, share, open browser; why effects are not state — the boolean "consume" bug).
- `## Event Naming` table (Good | Bad): `OnSaveClick`/`SaveCategory`, `OnTitleChanged`/`UpdateTitle`, `OnRetryClick`/`RetryRequest`, `OnBackClick`/`NavigateBack`. Note: name from the user's perspective; ViewModel decides handling.
- `## State Modeling` (short): immutable `data class` + computed properties; "For forms, calculators, and avoiding duplicated state, see [state-modeling.md](state-modeling.md)."
- `## Effect Delivery` (short): default `Channel<Effect>(Channel.BUFFERED)` + `receiveAsFlow()`; "For Channel vs SharedFlow guidance, see [architecture.md](architecture.md#effect-delivery)."
- `## Event Processing Flow`: include the text flow block (UI gesture → `onEvent()` → `when` → updateState / sendEffect / launch). Add the "Key insight" paragraph: `onEvent()` is the single decision point.
- `## Screen State Holder Anatomy`: three responsibilities — state ownership (`MutableStateFlow` → `StateFlow`), effect delivery (`Channel` → `Flow`), event processing (`onEvent()`). Note thread-safe `update { it.copy(...) }` and `channel.trySend(effect)`.
- `## UI Rendering Boundary`: Route composable (obtains state holder via `koinViewModel()`/`hiltViewModel()`/manual, collects state once with lifecycle-aware collector, collects effects, binds nav/snackbar/platform); Screen composable (stateless, receives state + `onEvent: (Event) -> Unit`); Leaf composables (render sub-state, specific callbacks, tiny visual-local state, do not receive `onEvent`). For layering link `[architecture.md](architecture.md#state-collection-and-slicing)`.
- `## When MVI Is Appropriate`: project already uses MVI; many user actions to enumerate; team values explicit event contracts for debugging/analytics; need exhaustive `when`; complex interrelated state transitions.
- `## Code Examples`:
  - **BAD: business logic inside composables** — the `LoanCalculatorScreen` example.
  - **GOOD: MVI contract** — the `CreateItemEvent` / `CreateItemState` / `CreateItemEffect` example.
  - **GOOD: ViewModel with onEvent** — the full `CreateItemViewModel` example. Replace the source's cross-reference to mvvm.md for `save()` with an inline concrete body:

    ```kotlin
    private fun save() {
        val errors = buildMap {
            if (_state.value.title.isBlank()) put("title", "Required")
            if (_state.value.amount.isBlank()) put("amount", "Required")
        }
        if (errors.isNotEmpty()) { _state.update { it.copy(errors = errors) }; return }
        viewModelScope.launch {
            _state.update { it.copy(isSaving = true) }
            val result = repository.runCatching { save(_state.value.toItem()) }
            _state.update { it.copy(isSaving = false) }
            result
                .onSuccess { _effect.trySend(CreateItemEffect.NavigateBack) }
                .onFailure { _effect.trySend(CreateItemEffect.ShowMessage(it.message ?: "Save failed")) }
        }
    }
    ```
  - **GOOD: base class variant** — one sentence: `class CreateItemViewModel(...) : ViewModel(), MviHost<Event, State, Effect>` keeps the same `onEvent`/`save()` shape with `updateState`/`sendEffect` from the host. Link `[clean-code.md](clean-code.md)` for when a base class earns its keep.
  - **GOOD: Route/Screen split** — include the `CreateItemRoute` + `CreateItemScreen` example verbatim (already MVI). Remove the mvvm.md cross-reference line.
  - **GOOD: form-heavy event model** — the `FormField` enum + `FormEvent` sealed interface example, with the "pragmatic default for large forms" note.

- [ ] **Step 3: Create the file with the Write tool**

- [ ] **Step 4: Run acceptance checks**

```bash
cd skills/compose-architecture/references
head -1 mvi.md                                     # Expect: # MVI (Event/State/Effect)
grep -ic 'mvvm' mvi.md                             # Expect: 0
grep -oE '\]\([^)]+\.md[^)]*\)' mvi.md | sort -u    # Expect: only in-skill files
grep -c 'fun onEvent' mvi.md                       # Expect: >= 1
grep -c '## Event Naming' mvi.md                   # Expect: 1
```
Expected: header matches, MVVM 0, links in-skill only, `onEvent` present, Event Naming section present.

- [ ] **Step 5: Commit**

```bash
git add skills/compose-architecture/references/mvi.md
git commit -m "feat(compose-architecture): add MVI reference"
```

---

## Task 3: references/state-modeling.md

**Files:**
- Create: `skills/compose-architecture/references/state-modeling.md`

**Interfaces:**
- Produces: heading `## State Modeling for Forms and Calculators` (linked from `mvi.md` and SKILL.md).

- [ ] **Step 1: Define acceptance checks**

Start with `# State Modeling for Forms and Calculators`; zero `MVVM`/`mvvm`; no foreign `.md` links; include the four-bucket list, the concern-mapping table, and the `CreateItemState` computed-property Kotlin example.

- [ ] **Step 2: Write the file**

Content adapted from the "State Modeling for Forms and Calculators" section of source `architecture.md`:

- Intro: "How to shape screen state for forms and calculators. For the MVI State type in general, see [mvi.md](mvi.md)."
- Four buckets: editable input (raw text/choice as user edits); derived/computed (parsed, validated, calculated); persisted snapshot (existing saved entity for dirty tracking); transient UI-only (purely visual, not business-significant).
- Concern-mapping table (Concern | Where | Example): raw field text → `state`; parsed value → computed property or `state`; validation → `state.errors`; calculated totals → `state` or computed; loading/refresh → `state` flags; one-off commands → `Effect` via Channel; scroll/focus/animation → local Compose state.
- Kotlin example: the `CreateItemState` data class with `canSave` and `hasErrors` computed properties (verbatim from source).
- "Avoid duplicated state": don't store `total` + `formattedTotal` + `totalText`, or `showErrorDialog` + `pendingError` when one implies the other.

- [ ] **Step 3: Create the file with the Write tool**

- [ ] **Step 4: Run acceptance checks**

```bash
cd skills/compose-architecture/references
head -1 state-modeling.md                                   # Expect: # State Modeling for Forms and Calculators
grep -ic 'mvvm' state-modeling.md                           # Expect: 0
grep -oE '\]\([^)]+\.md[^)]*\)' state-modeling.md | sort -u  # Expect: in-skill files only
grep -c 'canSave' state-modeling.md                         # Expect: >= 1
```
Expected: header matches, MVVM 0, links in-skill only, example present.

- [ ] **Step 5: Commit**

```bash
git add skills/compose-architecture/references/state-modeling.md
git commit -m "feat(compose-architecture): add state-modeling reference"
```

---

## Task 4: references/clean-code.md

**Files:**
- Create: `skills/compose-architecture/references/clean-code.md`

**Interfaces:**
- Produces: headings `## Decision Rules`, `## Comparison Table`, `## Naming Conventions`, `## Import Hygiene` (linked from SKILL.md and mvi.md).

- [ ] **Step 1: Define acceptance checks**

Start with `# Clean Code & Avoiding Overengineering`; zero `MVVM`/`mvvm`; no foreign `.md` links; include the disciplined/bloated/overengineered sections, the Decision Rules, the Comparison Table, the feature-first org blocks, the Naming Conventions table, and the Import Hygiene BAD/GOOD examples.

- [ ] **Step 2: Write the file**

Content adapted from source `clean-code.md` (already MVI-focused — verify no MVVM slips in):

- `## Disciplined vs Bloated vs Overengineered MVI` — the three definitions verbatim.
- `## Decision Rules` — all subsections: when a single Event sealed class is enough; when event hierarchies become excessive; when to model effects separately; when you need a Result/PartialState 4th type (rarely); when a generic base ViewModel helps (10+ features); when a screen should have a dedicated ViewModel; when a lighter state holder is enough; when to extract reusable UI; when not to extract; when a use case is useful; when a use case is ceremony (include the `GetSettingsUseCase` example).
- `## Comparison Table` (Area | Good architecture | Overengineering) — verbatim; keep the "(see Module Dependency Rules in architecture.md)" reference as a link to `[architecture.md](architecture.md#module-dependency-rules)`. In the Naming row, keep `ProductState`, `ProductEvent` vs `FeatureContract.State` (no MVVM).
- `### Feature-first organization` — the Good/Bad directory tree blocks verbatim.
- `## Naming Conventions` table (Concept | Recommended | Avoid) — verbatim (Event/State/Effect/Contract file/ViewModel/Route/Screen/Leaf). No MVVM entries.
- `## Import Hygiene` — the strict rule, BAD inline FQN example, GOOD import example, GOOD import-alias example, alias naming guidance.
- `## Code Examples` — **BAD: 4-type MVI forced on every screen** (`CurrencyViewModel` with `handleEvent`/`reduce`) and **GOOD: same screen with 3-type MVI** (`CurrencyViewModel` with `onEvent`). Replace the trailing "see architecture.md Code Examples" line with a link to `[mvi.md](mvi.md#code-examples)`.

- [ ] **Step 3: Create the file with the Write tool**

- [ ] **Step 4: Run acceptance checks**

```bash
cd skills/compose-architecture/references
head -1 clean-code.md                                   # Expect: # Clean Code & Avoiding Overengineering
grep -ic 'mvvm' clean-code.md                           # Expect: 0
grep -oE '\]\([^)]+\.md[^)]*\)' clean-code.md | sort -u  # Expect: (architecture.md#...) (mvi.md#...) only
grep -c '## Decision Rules' clean-code.md               # Expect: 1
grep -c '## Naming Conventions' clean-code.md           # Expect: 1
```
Expected: header matches, MVVM 0, links in-skill only, sections present.

- [ ] **Step 5: Commit**

```bash
git add skills/compose-architecture/references/clean-code.md
git commit -m "feat(compose-architecture): add clean-code reference"
```

---

## Task 5: references/anti-patterns.md

**Files:**
- Create: `skills/compose-architecture/references/anti-patterns.md`

**Interfaces:**
- Produces: heading `## Cross-Cutting Anti-Patterns` (linked from SKILL.md Red Flags).

- [ ] **Step 1: Define acceptance checks**

Start with `# Anti-Patterns`; zero `MVVM`/`mvvm`; **every** markdown link resolves to one of the five in-skill files (the source table links to many non-existent files — all must be delinked or repointed); include the cross-cutting table and both BAD/GOOD code examples.

- [ ] **Step 2: Write the file**

Content adapted from source `anti-patterns.md`. The source's "Detailed in" column and "Domain-Specific Anti-Patterns" table link to ~25 files that do NOT exist in this skill. Handle as follows:

- Intro: "Cross-cutting patterns that hurt MVI Compose Multiplatform codebases. For overengineering patterns, see [clean-code.md](clean-code.md)."
- `## Cross-Cutting Anti-Patterns` table (Anti-pattern | Why harmful | Better replacement | Detailed in). Keep all rows, but the "Detailed in" column may only link to the five in-skill files. Rows whose source pointed to `architecture.md`, `clean-code.md` keep those links. Rows that pointed to non-existent files (`performance.md`, `ui-ux.md`, `compose-essentials.md`, `lists-grids.md`, `animations.md`, `cross-platform.md`) — replace the cell with plain text describing where the concern lives conceptually (e.g. "performance/stability", "UI/UX", "list keys") with NO link, or point to the nearest in-skill file when genuinely relevant (stability/state-shape rows → `state-modeling.md`; god-ViewModel/derived-data/effect-as-state rows → `architecture.md`; scattered-onEvent/trivial-composables/forced-migration/inline-FQN rows → `clean-code.md`).
- Keep these rows (repoint per above): business logic in composables; god-ViewModel; scattered updateState/sendEffect; unstable state models; duplicated derived data; broad state reads; mutable state passed deep; one-off events as consumable state; no-op state emissions; ViewModel doing platform work; display strings stored too early; too many trivial composables; forcing MVI migration; inline fully qualified package paths. (Drop rows that are purely about out-of-scope domains if they cannot be sensibly repointed: full-screen loading/UX, poor lazy list keys, animation state in ViewModel, platform abstraction too early — keep only if repointed to a real in-skill concept; otherwise omit.)
- `## Examples`: include **Business logic inside composables** BAD/GOOD (the `CheckoutScreen` example) and **One-off events as consumable state booleans** BAD/GOOD (the `showSnackbar` example) verbatim.
- **Delete** the entire "Domain-Specific Anti-Patterns" table (all its links are out of scope).

- [ ] **Step 3: Create the file with the Write tool**

- [ ] **Step 4: Run acceptance checks**

```bash
cd skills/compose-architecture/references
head -1 anti-patterns.md          # Expect: # Anti-Patterns
grep -ic 'mvvm' anti-patterns.md   # Expect: 0
# Assert every .md link is in-skill; the following must print nothing:
grep -oE '\]\([^)]+\.md[^)#]*' anti-patterns.md | sed -E 's/\]\(//' \
  | grep -vE '^(architecture|mvi|state-modeling|clean-code|anti-patterns)\.md' || echo "ALL LINKS IN-SKILL"
grep -c 'Domain-Specific Anti-Patterns' anti-patterns.md   # Expect: 0
```
Expected: header matches, MVVM 0, "ALL LINKS IN-SKILL" printed (no foreign links), domain-specific table gone.

- [ ] **Step 5: Commit**

```bash
git add skills/compose-architecture/references/anti-patterns.md
git commit -m "feat(compose-architecture): add anti-patterns reference"
```

---

## Task 6: SKILL.md (router)

**Files:**
- Create: `skills/compose-architecture/SKILL.md`

**Interfaces:**
- Consumes: reference filenames and section anchors produced by Tasks 1-5.

- [ ] **Step 1: Define acceptance checks**

The file must: have valid YAML frontmatter with `name: compose-architecture` and a `description` starting with `Use when`; contain a `<HARD-GATE>` block; contain a `## Checklist` with the instruction to create a todo per item; contain `## Core Rules` with at least four `→ references/<file>.md` inline pointers covering all five references; contain a `## Red Flags` table; contain zero `MVVM`/`mvvm`; contain NO `## Quick Routing` section; every `references/*.md` pointer must resolve to an existing file.

- [ ] **Step 2: Write the file**

```markdown
---
name: compose-architecture
description: Use when designing or refactoring Compose Multiplatform (CMP) screen architecture, modeling MVI state, choosing a state owner, or fixing architecture anti-patterns. Covers Event/State/Effect, domain layer, module rules, and overengineering avoidance.
---

# Compose Multiplatform Architecture (MVI)

Screen architecture and state management for Compose Multiplatform using MVI
(Model-View-Intent). MVI is the default pattern for CMP: a single `onEvent()`
entry point, immutable state, and one-shot effects.

<HARD-GATE>
- NEVER put business logic (validation, calculations, data loading, submit
  enablement) inside a composable body.
- Decide the state owner BEFORE writing screen code.
- Respect an existing project's MVI conventions and base classes — do NOT force
  a migration or introduce a competing base class.
- Keep canonical values in state; derive display values at the UI boundary.
</HARD-GATE>

## Checklist

Create a todo for each item and complete them in order:

1. Read the existing code first — conventions, base classes, file layout. For a
   small ask, read only the relevant files.
2. Identify the concern — state owner, MVI contract, state shape, or an
   anti-pattern.
3. Apply the Core Rules below.
4. Load the relevant reference only when deeper guidance is needed.
5. Check the work against the Red Flags table.
6. Write the minimal correct solution — no overengineering.

## Core Rules

### Source of truth and state owner
One screen state holder owns `StateFlow<State>`. Visual-only concerns stay in
local Compose state; persisted data lives in the repository. Do not mix them.
→ state owner selection, domain layer, module rules: [references/architecture.md](references/architecture.md)

### MVI 3-type contract
`Event` is the only input, processed by a single `onEvent()`. `State` is an
immutable `data class` fully describing the render. `Effect` is a one-off command
(navigate, snackbar) delivered via `Channel`, never stored as consumable state.
→ full pattern, naming, and examples: [references/mvi.md](references/mvi.md)

### State shape
Immutable `data class` + immutable collections to preserve Compose skipping.
Store canonical values; use computed properties for trivial derivations; never
duplicate derived data.
→ forms, calculators, four-bucket model: [references/state-modeling.md](references/state-modeling.md)

### Avoid overengineering
One feature ViewModel, one state, one `onEvent()`. No 4-type MVI, no use-case
wrappers around single repository calls, no base class until 10+ features share
real boilerplate.
→ decision rules, naming, import hygiene: [references/clean-code.md](references/clean-code.md)

## Red Flags — STOP

| Smell | Fix |
|---|---|
| Business logic in a composable body | Move to ViewModel/domain; composable only renders |
| Giant god-ViewModel | One ViewModel per screen or independent flow |
| One-off event stored as `showX: Boolean` in state | Deliver via `Effect` over a `Channel` |
| Duplicated derived data (`total` + `formattedTotal` stored) | Keep canonical value; derive via computed property |
| Mutable collections / lambdas in state | Immutable `data class` + immutable collections |
| ViewModel doing platform work (share, nav, analytics) | Emit an `Effect`; handle in the Route composable |
| Pre-baked display strings in state | Keep canonical values until the presentation boundary |
| 4-type MVI / base class on a trivial screen | 3-type MVI with inline `updateState { copy(...) }` |
| Forcing MVI onto an existing codebase | Respect existing patterns; new features only |

→ full table and BAD/GOOD examples: [references/anti-patterns.md](references/anti-patterns.md)
```

- [ ] **Step 3: Create the file with the Write tool**

- [ ] **Step 4: Run acceptance checks**

```bash
cd skills/compose-architecture
# Frontmatter: name and description
sed -n '1,6p' SKILL.md
grep -c '^name: compose-architecture$' SKILL.md   # Expect: 1
grep -c '^description: Use when' SKILL.md          # Expect: 1
grep -c '<HARD-GATE>' SKILL.md                     # Expect: 1
grep -c '## Checklist' SKILL.md                    # Expect: 1
grep -c '## Red Flags' SKILL.md                    # Expect: 1
grep -c 'Quick Routing' SKILL.md                   # Expect: 0
grep -ic 'mvvm' SKILL.md                           # Expect: 0
# Every referenced file exists:
for f in $(grep -oE 'references/[a-z-]+\.md' SKILL.md | sort -u); do
  test -f "$f" && echo "OK $f" || echo "MISSING $f"
done                                               # Expect: OK for all five
```
Expected: frontmatter greps 1, HARD-GATE/Checklist/Red Flags each 1, Quick Routing 0, MVVM 0, all five references print OK.

- [ ] **Step 5: Commit**

```bash
git add skills/compose-architecture/SKILL.md
git commit -m "feat(compose-architecture): add SKILL.md router"
```

---

## Task 7: README + cross-link verification

**Files:**
- Modify: `README.md`

**Interfaces:**
- Consumes: the finished skill folder.

- [ ] **Step 1: Define acceptance checks**

README describes the library purpose, lists the `compose-architecture` skill, and states the roadmap (more CMP domains as separate skills). A repo-wide link check finds no reference pointer to a non-existent file.

- [ ] **Step 2: Write the README**

Replace `README.md` content with:

```markdown
# compose-multiplatform-skills

Agent skills for building Compose Multiplatform (CMP) apps. Each skill is a
focused, independently-triggering module under `skills/`, following the
multi-skill structure of the Superpowers library. Knowledge base adapted from
the Compose Multiplatform community reference set; MVI is the default
architecture.

## Skills

| Skill | Purpose |
|---|---|
| [compose-architecture](skills/compose-architecture/SKILL.md) | MVI screen architecture and state management |

## Roadmap

Additional domains will be added as separate skills: navigation, networking,
persistence, dependency injection, async/Flow, UI, animation, cross-platform,
performance, testing, and build.
```

- [ ] **Step 3: Apply the edit with the Write/Edit tool**

- [ ] **Step 4: Run repo-wide cross-link check**

```bash
cd skills/compose-architecture
# Collect every referenced .md target and confirm each exists relative to its file:
fail=0
for src in SKILL.md references/*.md; do
  dir=$(dirname "$src")
  for link in $(grep -oE '\]\(([^)]+\.md)' "$src" | sed -E 's/\]\(//;s/#.*//'); do
    case "$link" in
      references/*) target="$link" ;;   # from SKILL.md
      *) target="$dir/$link" ;;         # relative from a reference file
    esac
    if [ ! -f "$target" ]; then echo "BROKEN: $src -> $link"; fail=1; fi
  done
done
[ $fail -eq 0 ] && echo "ALL CROSS-LINKS RESOLVE"
```
Expected: "ALL CROSS-LINKS RESOLVE" and no BROKEN lines.

- [ ] **Step 5: Commit**

```bash
git add README.md
git commit -m "docs: repository overview and compose-architecture entry"
```

---

## Self-Review

**Spec coverage:**
- Repo structure (skills/ only, no plugin) → Task 6/7 + Global Constraints. ✓
- MVI-only, MVVM excluded → enforced in every task's acceptance check (`grep -ic mvvm` = 0) and the dropped `mvvm.md`. ✓
- Five references → Tasks 1-5. ✓
- Auto-trigger description → Task 6 frontmatter check. ✓
- Adapted (not verbatim) content, MVVM branches stripped, foreign links removed → Tasks 1-5 rewrite instructions + link checks. ✓
- Strong enforcement SKILL.md (HARD-GATE, checklist, Red Flags) → Task 6. ✓
- Inline contextual pointers, no Quick Routing → Task 6 (`grep Quick Routing` = 0, `→ references/` pointers). ✓

**Placeholder scan:** All Kotlin that source deferred via cross-reference (the `save()` body) is written out inline in Task 2. No "TBD"/"similar to". ✓

**Type consistency:** Example type names consistent across tasks — `CreateItemEvent`/`CreateItemState`/`CreateItemEffect`/`CreateItemViewModel` (mvi.md), `CurrencyViewModel` (clean-code.md), `CheckoutState` (anti-patterns.md). Section anchors referenced from SKILL.md and mvi.md match headings produced in Tasks 1-5. ✓
