# compose-async Skill Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Author the third skill of the Compose Multiplatform skills library — `compose-async` — covering Kotlin Coroutines and Flow, in the same superpowers multi-skill format as `compose-architecture` and `compose-di`.

**Architecture:** One skill folder `skills/compose-async/` with a strong-enforcement `SKILL.md` router plus five topic references. Content adapted from the two Meet-Miyani sources (`coroutines-flow.md`, `coroutines-flow-advanced.md`) and refreshed against the official kotlinx.coroutines docs (v1.11.0). Opinionated defaults: structured concurrency always, no `GlobalScope`, `WhileSubscribed(5000)`, Turbine for tests.

**Tech Stack:** Markdown only. Kotlin appears in fenced code blocks. Verification is structural (frontmatter, grep, cross-link resolution).

## Global Constraints

- Skill folder: `skills/compose-async/`. References: `skills/compose-async/references/`.
- Exactly five references: `hot-streams.md`, `flow-operators.md`, `dispatchers-scopes.md`, `statein-sharein.md`, `advanced.md`.
- Auto-triggering: frontmatter `description` starts with "Use when ...".
- SKILL.md strong enforcement: `<HARD-GATE>`, Checklist ("create a todo per item"), Core Rules with inline `→ references/<file>.md` pointers, Red Flags table. No Quick Routing.
- **All markdown `.md` links must resolve to one of the five in-skill files.** External `http(s)` links are allowed (real docs). Source `.md` links to non-existent files (`testing.md`, and the two sources' mutual links) must be repointed to in-skill files or converted to prose (e.g. "see the compose-architecture skill").
- `name` frontmatter equals folder name: `compose-async`.
- **`Dispatchers.IO` accuracy (critical):** state that `Dispatchers.IO` exists on **JVM and Kotlin/Native (since coroutines 1.7.0) but NOT on Kotlin/JS or Wasm.** Do NOT repeat the source's inaccurate "all targets since 1.7". For JS/Wasm-targeting `commonMain`, inject the dispatcher or use `expect/actual`; fall back to `Dispatchers.Default`/`limitedParallelism`.
- Versions (verify on Maven Central; add `// verify latest`): `org.jetbrains.kotlinx:kotlinx-coroutines-core:1.11.0`, `kotlinx-coroutines-android:1.11.0`, `kotlinx-coroutines-test:1.11.0`, `app.cash.turbine:turbine` (verify latest, ~1.2.x).

---

## File Structure

- `skills/compose-async/SKILL.md` — router.
- `references/hot-streams.md` — StateFlow vs SharedFlow vs Channel selection.
- `references/flow-operators.md` — operator quick reference.
- `references/dispatchers-scopes.md` — dispatchers (+ CMP caveat), structured concurrency scopes, exception handling, `flowOn`.
- `references/statein-sharein.md` — cold→hot conversion.
- `references/advanced.md` — backpressure, callbackFlow/channelFlow, concurrency primitives, Turbine testing.

Order: references first (Tasks 1-5), then SKILL.md (Task 6), then README (Task 7).

---

## Task 1: references/hot-streams.md

**Files:**
- Create: `skills/compose-async/references/hot-streams.md`

**Interfaces:**
- Produces headings: `## StateFlow vs SharedFlow vs Channel`, `## When to Use Which`, `## Common Mistakes`.

- [ ] **Step 1: Acceptance checks**

Start with `# Hot Streams: StateFlow, SharedFlow, Channel`; no foreign `.md` link (in-skill or http only); includes the comparison table and the MVI-mapping Kotlin snippet.

- [ ] **Step 2: Write the file**

Adapt from the "StateFlow vs SharedFlow vs Channel" section of source `coroutines-flow.md`:

- Intro: "Choosing the right hot stream. For how these map onto an MVI screen (state owner, effect delivery), see the compose-architecture skill — this file covers the coroutine mechanics."
- `## StateFlow vs SharedFlow vs Channel` comparison table (rows: Holds current value; New collector gets; Delivery; Duplicate filtering; Use for) — verbatim from source.
- `### MVI mapping` Kotlin snippet (`ProductViewModel` with `MutableStateFlow` + `Channel(Channel.BUFFERED)` + `receiveAsFlow()`) verbatim.
- `## When to Use Which`: screen state → `StateFlow`; one-off effects → `Channel(BUFFERED)`; broadcast → `SharedFlow` with replay; hot data streams → cold Flow via `stateIn` (link `[statein-sharein.md](statein-sharein.md)`).
- `## Common Mistakes`: StateFlow for one-off events (shows twice on config change); `SharedFlow(replay=0)` for mandatory effects (lost when detached); `Channel()` default RENDEZVOUS suspends sender → use `Channel.BUFFERED`.

- [ ] **Step 3: Create the file with the Write tool**

- [ ] **Step 4: Run acceptance checks**

```bash
cd skills/compose-async/references
head -1 hot-streams.md                                   # Expect: # Hot Streams: StateFlow, SharedFlow, Channel
grep -oE '\]\([^)]+\.md[^)#]*' hot-streams.md | sed -E 's/\]\(//' \
  | grep -vE '^(hot-streams|flow-operators|dispatchers-scopes|statein-sharein|advanced)\.md' || echo "ALL LINKS IN-SKILL"
grep -c 'StateFlow' hot-streams.md                       # Expect: >= 1
grep -c 'Channel.BUFFERED' hot-streams.md                # Expect: >= 1
```
Expected: header matches, "ALL LINKS IN-SKILL", table/snippet present.

- [ ] **Step 5: Commit**

```bash
git add skills/compose-async/references/hot-streams.md
git commit -m "feat(compose-async): add hot-streams reference"
```

---

## Task 2: references/flow-operators.md

**Files:**
- Create: `skills/compose-async/references/flow-operators.md`

**Interfaces:**
- Produces headings: `## Transforming`, `## Flattening`, `## Combining`, `## Timing, Error, Side Effects`, `## Terminal Operators`.

- [ ] **Step 1: Acceptance checks**

Start with `# Flow Operators`; no foreign `.md` links; includes the flattening table (`flatMapLatest`/`flatMapConcat`/`flatMapMerge`) and the combine gotcha.

- [ ] **Step 2: Write the file**

Adapt from the "Flow Operators Quick Reference" section of source `coroutines-flow.md`:

- Intro: "Prefer declarative operators over manual collection and mutable accumulation."
- `## Transforming` table: `map`, `mapNotNull`, `filter`, `take(n)`/`drop(n)`.
- `## Flattening` table (Operator | Behavior | Use when): `flatMapLatest` (cancel previous — search), `flatMapConcat` (sequential — order matters), `flatMapMerge` (concurrent — order irrelevant).
- `## Combining` table: `combine` (emit when ANY emits, latest from each), `zip` (paired only), `merge` (interleave). Include the gotcha: "`combine` waits until every upstream emits at least once before producing output" and cross-link the fix (`onStart { emit(default) }`).
- `## Timing, Error, Side Effects` table: `debounce(300)`, `sample(1000)`, `distinctUntilChanged()`, `catch { }` (can `emit()` fallback), `retry(3)`/`retryWhen`, `onEach`/`onStart`/`onCompletion`.
- `## Terminal Operators` table: `collect`/`collectLatest`, `first()`/`toList()`, `launchIn(scope)`, `stateIn`/`shareIn` (link `[statein-sharein.md](statein-sharein.md)`). Note backpressure operators `buffer`/`conflate`/`collectLatest` are detailed in `[advanced.md](advanced.md)`.

- [ ] **Step 3: Create the file with the Write tool**

- [ ] **Step 4: Run acceptance checks**

```bash
cd skills/compose-async/references
head -1 flow-operators.md                                # Expect: # Flow Operators
grep -oE '\]\([^)]+\.md[^)#]*' flow-operators.md | sed -E 's/\]\(//' \
  | grep -vE '^(hot-streams|flow-operators|dispatchers-scopes|statein-sharein|advanced)\.md' || echo "ALL LINKS IN-SKILL"
grep -c 'flatMapLatest' flow-operators.md                # Expect: >= 1
```
Expected: header matches, "ALL LINKS IN-SKILL", flattening present.

- [ ] **Step 5: Commit**

```bash
git add skills/compose-async/references/flow-operators.md
git commit -m "feat(compose-async): add flow-operators reference"
```

---

## Task 3: references/dispatchers-scopes.md

**Files:**
- Create: `skills/compose-async/references/dispatchers-scopes.md`

**Interfaces:**
- Produces headings: `## Dispatchers`, `## Main-Safe Rule`, `## flowOn`, `## Structured Concurrency and Scopes`, `## Exception Handling`.

- [ ] **Step 1: Acceptance checks**

Start with `# Dispatchers, Scopes, and Exception Handling`; no foreign `.md` links; the Dispatchers table states the **accurate** `Dispatchers.IO` support (JVM + Native, not JS/Wasm); includes the main-safe `withContext(ioDispatcher)` example, the scopes table, and the `CancellationException` rethrow example; contains zero occurrences of the string "All targets (since 1.7+)".

- [ ] **Step 2: Write the file**

Adapt from the "Dispatchers", "Structured Concurrency and Scopes", and "Exception Handling" sections of source `coroutines-flow.md`, plus `flowOn` from the advanced source:

- Intro: "Where coroutines run, how their lifecycles nest, and how failures propagate."
- `## Dispatchers` table (Dispatcher | Use for | CMP support) — **corrected**:

  | Dispatcher | Use for | CMP support |
  |---|---|---|
  | `Dispatchers.Main` | UI state updates, composable callbacks | All targets (needs `kotlinx-coroutines-android` on Android; included on Darwin) |
  | `Dispatchers.Default` | CPU-heavy work — sorting, parsing | All targets |
  | `Dispatchers.IO` | Network, database, file I/O | **JVM + Kotlin/Native (since 1.7.0); NOT Kotlin/JS or Wasm** |

  Add a note: "In `commonMain` that must compile for JS/Wasm, do not reference `Dispatchers.IO` directly — inject the dispatcher or provide it via `expect/actual`; fall back to `Dispatchers.Default` or `Dispatchers.Default.limitedParallelism(n)`."
- `## Main-Safe Rule`: "the callee switches dispatchers, not the caller." Include the `ProductRepository` example with `withContext(ioDispatcher)` and an injected `ioDispatcher: CoroutineDispatcher = Dispatchers.IO` constructor param. Note: inject dispatchers for testability and platform-safety.
- `## flowOn`: `flowOn` changes the dispatcher for upstream operators and buffers at the switch. Include the `observeProducts().map{}.flowOn(Dispatchers.IO).collect{}` example. Note it affects upstream only.
- `## Structured Concurrency and Scopes` table (Scope | Lifecycle | Use for): `viewModelScope` (CMP `commonMain` since lifecycle 2.8+), `lifecycleScope` (Android only), `rememberCoroutineScope()` (Compose event handlers), `coroutineScope { }` (all children complete; one fails → all cancel), `supervisorScope { }` (child failure independent). Add: "Never use `GlobalScope` — no lifecycle, memory leak. Never create an unbound `CoroutineScope(Job())` without lifecycle management."
- `## Exception Handling`:
  - `### launch vs async`: `launch` propagates immediately; `async` defers until `await()`. Include the `viewModelScope.launch { try { ... } catch (e: IOException) { ... } }` example.
  - `### CancellationException — never swallow`: the BAD/GOOD block (rethrow `CancellationException` before the general `catch`).
  - Note `SupervisorJob`/`CoroutineExceptionHandler` for scope-level handling of independent children.

- [ ] **Step 3: Create the file with the Write tool**

- [ ] **Step 4: Run acceptance checks**

```bash
cd skills/compose-async/references
head -1 dispatchers-scopes.md                            # Expect: # Dispatchers, Scopes, and Exception Handling
grep -oE '\]\([^)]+\.md[^)#]*' dispatchers-scopes.md | sed -E 's/\]\(//' \
  | grep -vE '^(hot-streams|flow-operators|dispatchers-scopes|statein-sharein|advanced)\.md' || echo "ALL LINKS IN-SKILL"
grep -c 'All targets (since 1.7' dispatchers-scopes.md   # Expect: 0 (inaccurate claim must be absent)
grep -c 'NOT Kotlin/JS' dispatchers-scopes.md            # Expect: >= 1
grep -c 'CancellationException' dispatchers-scopes.md    # Expect: >= 1
grep -c 'GlobalScope' dispatchers-scopes.md              # Expect: >= 1
```
Expected: header matches, "ALL LINKS IN-SKILL", inaccurate claim absent (0), accurate caveat present, cancellation + GlobalScope present.

- [ ] **Step 5: Commit**

```bash
git add skills/compose-async/references/dispatchers-scopes.md
git commit -m "feat(compose-async): add dispatchers-scopes reference"
```

---

## Task 4: references/statein-sharein.md

**Files:**
- Create: `skills/compose-async/references/statein-sharein.md`

**Interfaces:**
- Produces heading: `## SharingStarted Strategies`.

- [ ] **Step 1: Acceptance checks**

Start with `# stateIn and shareIn`; no foreign `.md` links; includes the `stateIn(viewModelScope, SharingStarted.WhileSubscribed(5_000), emptyList())` example and the strategy table.

- [ ] **Step 2: Write the file**

Adapt from the "stateIn and shareIn" section of source `coroutines-flow.md`:

- Intro: "Convert a cold `Flow` to a hot `StateFlow`/`SharedFlow`. Always declare the result as a `val` created once — never inside a function that runs per call (that leaks hot flows)."
- The default example:

  ```kotlin
  val products: StateFlow<List<Product>> = repository.observeProducts()
      .stateIn(viewModelScope, SharingStarted.WhileSubscribed(5_000), emptyList())
  ```
- `## SharingStarted Strategies` table (Strategy | Starts | Stops | Use for): `WhileSubscribed(5000)` (first collector / 5s after last gone / ViewModel state — the default), `Lazily` (first collector / never — expensive-to-restart shared resources), `Eagerly` (immediately / never — data needed before first collector).
- Note the `5_000` ms grace window survives configuration changes / brief unsubscription (Android rotation, screen-off) without restarting upstream. For hot data feeding a screen, prefer `WhileSubscribed`; reserve `Eagerly`/`Lazily` for the specific cases above.

- [ ] **Step 3: Create the file with the Write tool**

- [ ] **Step 4: Run acceptance checks**

```bash
cd skills/compose-async/references
head -1 statein-sharein.md                               # Expect: # stateIn and shareIn
grep -oE '\]\([^)]+\.md[^)#]*' statein-sharein.md | sed -E 's/\]\(//' \
  | grep -vE '^(hot-streams|flow-operators|dispatchers-scopes|statein-sharein|advanced)\.md' || echo "ALL LINKS IN-SKILL"
grep -c 'WhileSubscribed' statein-sharein.md             # Expect: >= 1
```
Expected: header matches, "ALL LINKS IN-SKILL", WhileSubscribed present.

- [ ] **Step 5: Commit**

```bash
git add skills/compose-async/references/statein-sharein.md
git commit -m "feat(compose-async): add stateIn/shareIn reference"
```

---

## Task 5: references/advanced.md

**Files:**
- Create: `skills/compose-async/references/advanced.md`

**Interfaces:**
- Produces headings: `## Backpressure`, `## callbackFlow and channelFlow`, `## Concurrency Primitives`, `## Testing with Turbine`.

- [ ] **Step 1: Acceptance checks**

Start with `# Advanced Coroutines & Flow`; no foreign `.md` links; includes the backpressure table, the `callbackFlow` example with `awaitClose`, the `Mutex`/`Semaphore` examples, and the Turbine API table. Turbine and coroutines-test coordinates present.

- [ ] **Step 2: Write the file**

Adapt from source `coroutines-flow-advanced.md`. Replace the intro cross-link to `coroutines-flow.md` with prose pointing at the other in-skill files. Replace the trailing `[testing.md]` link with prose "(for full ViewModel event→state→effect testing, see the compose-architecture skill)".

- Intro: "Backpressure, bridging callback APIs, concurrency primitives, and testing. For core patterns see the other references in this skill."
- `## Backpressure` table (Strategy | Behavior | Use when): default (no buffer), `buffer(capacity)`, `conflate()`, `collectLatest { }`. Include the search `collectLatest` example (`queryFlow.debounce(300).distinctUntilChanged().collectLatest { ... }`). (Note: `flowOn` is documented in `[dispatchers-scopes.md](dispatchers-scopes.md)`.)
- `## callbackFlow and channelFlow`:
  - `### callbackFlow` — the `LocationManager.locationUpdates()` example with `trySend`, `awaitClose { removeUpdates(listener) }`. Rules: use `trySend()` not `send()` from callbacks; `awaitClose {}` is mandatory (omitting throws `IllegalStateException`); place platform wrappers in `expect/actual` or platform source sets.
  - `### channelFlow` — the `loadDashboard()` example with concurrent `launch { send(...) }`. Use `channelFlow` for concurrent production; `callbackFlow` for wrapping callback APIs.
- `## Concurrency Primitives`:
  - `### Mutex` — the `getToken()` example with `mutex.withLock { }`.
  - `### Semaphore` — the `downloadFile()` example with `Semaphore(3)` + `withPermit { }`.
  - `### Why not synchronized?` — `synchronized` blocks the thread; coroutines suspend; use `Mutex.withLock`.
- `## Testing with Turbine`: the Turbine API table (`flow.test { }`, `awaitItem()`, `awaitComplete()`, `awaitError()`, `expectNoEvents()`, `cancelAndIgnoreRemainingEvents()`, `cancelAndConsumeRemainingEvents()`). Note `runTest` from `kotlinx-coroutines-test:1.11.0` skips delays; `advanceUntilIdle()` processes pending coroutines. Dependencies block:

  ```kotlin
  // commonTest
  implementation("org.jetbrains.kotlinx:kotlinx-coroutines-test:1.11.0")  // verify latest
  implementation("app.cash.turbine:turbine:1.2.0")                         // verify latest
  ```

- [ ] **Step 3: Create the file with the Write tool**

- [ ] **Step 4: Run acceptance checks**

```bash
cd skills/compose-async/references
head -1 advanced.md                                      # Expect: # Advanced Coroutines & Flow
grep -oE '\]\([^)]+\.md[^)#]*' advanced.md | sed -E 's/\]\(//' \
  | grep -vE '^(hot-streams|flow-operators|dispatchers-scopes|statein-sharein|advanced)\.md' || echo "ALL LINKS IN-SKILL"
grep -c 'awaitClose' advanced.md                         # Expect: >= 1
grep -c 'turbine' advanced.md                            # Expect: >= 1
```
Expected: header matches, "ALL LINKS IN-SKILL", callbackFlow + turbine present.

- [ ] **Step 5: Commit**

```bash
git add skills/compose-async/references/advanced.md
git commit -m "feat(compose-async): add advanced patterns + Turbine testing reference"
```

---

## Task 6: SKILL.md (router)

**Files:**
- Create: `skills/compose-async/SKILL.md`

**Interfaces:**
- Consumes: the five reference filenames from Tasks 1-5.

- [ ] **Step 1: Acceptance checks**

Valid YAML frontmatter with `name: compose-async` and `description` starting with `Use when`; a `<HARD-GATE>`; a `## Checklist` instructing a todo per item; `## Core Rules` with `→ references/<file>.md` pointers to all five references; a `## Red Flags` table; NO `Quick Routing`; every `references/*.md` pointer resolves.

- [ ] **Step 2: Write the file**

```markdown
---
name: compose-async
description: Use when writing or reviewing Kotlin Coroutines and Flow in a Compose Multiplatform app — choosing StateFlow/SharedFlow/Channel, applying Flow operators, picking dispatchers, structuring concurrency and exception handling, converting cold flows to hot with stateIn/shareIn, or testing flows.
---

# Compose Multiplatform Coroutines & Flow

Asynchronous programming for Compose Multiplatform with Kotlin Coroutines and
Flow. Works across all CMP targets — mind the platform caveats (notably
`Dispatchers.IO`).

<HARD-GATE>
- NEVER launch from `GlobalScope` — use `viewModelScope` or a structured scope tied to a lifecycle.
- NEVER swallow `CancellationException` — rethrow it before handling other exceptions.
- NEVER hardcode `Dispatchers.IO` in `commonMain` that targets JS/Wasm — inject the dispatcher or use `expect/actual`.
- Expose cold flows as hot with `stateIn`/`shareIn` declared ONCE as a `val`, never per function call.
</HARD-GATE>

## Checklist

Create a todo for each item and complete them in order:

1. Read the existing async code — scopes in use, dispatcher choices, how flows are collected.
2. Identify the concern — hot-stream choice, operator, dispatcher/scope, cold→hot, or advanced/testing.
3. Apply the Core Rules below.
4. Load the relevant reference for depth.
5. Check the work against the Red Flags table.
6. Ensure structured concurrency: every coroutine has a lifecycle-bound scope; cancellation is respected.

## Core Rules

### Hot-stream selection
`StateFlow` for UI state (holds latest, conflated), `Channel(BUFFERED)` for
one-off effects (single consumer), `SharedFlow` for fan-out broadcasts.
→ comparison, MVI mapping, common mistakes: [references/hot-streams.md](references/hot-streams.md)

### Flow operators
Prefer declarative operators over manual collection. `flatMapLatest` for
restartable work (search); `combine` for multiple state sources (seed with
`onStart` so it emits before all upstreams do).
→ transform / flatten / combine / timing / terminal: [references/flow-operators.md](references/flow-operators.md)

### Dispatchers, scopes, exceptions
Inject dispatchers; the callee switches with `withContext`, not the caller.
`Dispatchers.IO` is JVM + Native only (not JS/Wasm). Structured concurrency
always; rethrow `CancellationException`.
→ dispatchers (+ CMP caveats), scopes, exception handling, flowOn: [references/dispatchers-scopes.md](references/dispatchers-scopes.md)

### Cold to hot
Expose repository flows to the UI with
`stateIn(scope, SharingStarted.WhileSubscribed(5_000), initial)` — declared once.
→ stateIn/shareIn, SharingStarted policies: [references/statein-sharein.md](references/statein-sharein.md)

### Advanced + testing
Backpressure (`buffer`/`conflate`/`collectLatest`), `callbackFlow`/`channelFlow`,
`Mutex`/`Semaphore`, and Turbine for Flow tests.
→ advanced patterns and testing: [references/advanced.md](references/advanced.md)

## Red Flags — STOP

| Smell | Fix |
|---|---|
| `GlobalScope.launch { }` | `viewModelScope` or a structured, lifecycle-bound scope |
| `catch (e: Exception)` swallowing `CancellationException` | Rethrow `CancellationException` first |
| Hardcoded `Dispatchers.IO` in JS/Wasm `commonMain` | Inject dispatcher / `expect/actual`; `Dispatchers.Default` fallback |
| `StateFlow` used for one-off events | `Channel(BUFFERED)` — StateFlow replays latest to new collectors |
| `Channel()` default (RENDEZVOUS) for effects | `Channel(Channel.BUFFERED)` |
| `SharingStarted.Eagerly`/`Lazily` where UI state belongs | `WhileSubscribed(5_000)` |
| `stateIn`/`shareIn` created inside a per-call function | Declare once as a `val` |
| `runBlocking` on the main thread | `launch`/`async` from a coroutine scope |
| Blocking I/O on `Dispatchers.Default` | `Dispatchers.IO` (JVM/Native) or an injected IO dispatcher |
| `synchronized` in coroutine code | `Mutex.withLock` |
| `callbackFlow` without `awaitClose { }` | Add `awaitClose` cleanup (mandatory) |
```

- [ ] **Step 3: Create the file with the Write tool**

- [ ] **Step 4: Run acceptance checks**

```bash
cd skills/compose-async
sed -n '1,5p' SKILL.md
grep -c '^name: compose-async$' SKILL.md           # Expect: 1
grep -c '^description: Use when' SKILL.md          # Expect: 1
grep -c '<HARD-GATE>' SKILL.md                     # Expect: 1
grep -c '## Checklist' SKILL.md                    # Expect: 1
grep -c '## Red Flags' SKILL.md                    # Expect: 1
grep -c 'Quick Routing' SKILL.md                   # Expect: 0
for f in $(grep -oE 'references/[a-z-]+\.md' SKILL.md | sort -u); do
  test -f "$f" && echo "OK $f" || echo "MISSING $f"
done                                               # Expect: OK for all five
```
Expected: frontmatter greps 1, HARD-GATE/Checklist/Red Flags each 1, Quick Routing 0, all five references OK.

- [ ] **Step 5: Commit**

```bash
git add skills/compose-async/SKILL.md
git commit -m "feat(compose-async): add SKILL.md router"
```

---

## Task 7: README + cross-link verification

**Files:**
- Modify: `README.md`

- [ ] **Step 1: Acceptance checks**

README Skills table lists `compose-async`; roadmap no longer lists async/Flow as pending; the compose-async cross-link check passes.

- [ ] **Step 2: Edit the README**

Add a row to the Skills table (after the compose-di row):

```markdown
| [compose-async](skills/compose-async/SKILL.md) | Kotlin Coroutines & Flow: hot streams, operators, dispatchers, stateIn, testing |
```

In the Roadmap paragraph, remove "async/Flow," (and any equivalent phrasing) from the pending list.

- [ ] **Step 3: Apply the edit with the Edit tool** (read README first)

- [ ] **Step 4: Run cross-link check for compose-async**

```bash
cd skills/compose-async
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
git commit -m "docs: add compose-async to skills index"
```

---

## Self-Review

**Spec coverage:**
- Structure mirrors prior skills (skills/ only, no plugin) → Tasks 1-7 + Global Constraints. ✓
- Five topic references → Tasks 1-5. ✓
- Opinionated defaults (no GlobalScope, WhileSubscribed(5000), Turbine, structured concurrency) → HARD-GATE + Red Flags in Task 6; WhileSubscribed in Task 4; Turbine in Task 5. ✓
- `Dispatchers.IO` accuracy (JVM+Native, not JS/Wasm; source's claim corrected) → Task 3 explicit checks (`All targets (since 1.7` = 0, `NOT Kotlin/JS` >= 1). ✓
- Auto-trigger description → Task 6 frontmatter check. ✓
- Versions 1.11.0 + Turbine → Task 5 dependency block + `// verify latest`. ✓
- In-skill links only; testing.md / cross-source links → prose or in-skill → link-filter check in every reference task. ✓
- Complementary to compose-architecture (prose cross-ref, no cross-skill .md link). ✓

**Placeholder scan:** No "TBD"/"similar to". All code blocks concrete. Turbine `1.2.0` carries `// verify latest`. ✓

**Type/name consistency:** `ProductViewModel`/`ProductState`/`ProductEffect` (hot-streams), `ProductRepository`/`ioDispatcher` (dispatchers-scopes), `observeProducts()`/`products` (statein-sharein, flow-operators, dispatchers-scopes), `queryFlow`/`loadDashboard`/`getToken`/`downloadFile` (advanced). SKILL.md pointers match the five filenames from Tasks 1-5. ✓
