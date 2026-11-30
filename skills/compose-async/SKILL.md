---
name: compose-async
description: Use when writing or reviewing Kotlin Coroutines and Flow in a Compose Multiplatform app — choosing StateFlow/SharedFlow/Channel, applying Flow operators, picking dispatchers, structuring concurrency and exception handling, converting cold flows to hot with stateIn/shareIn, or testing flows.
---

# Compose Multiplatform Coroutines & Flow

Asynchronous programming for Compose Multiplatform with Kotlin Coroutines and Flow. The default is
structured concurrency: every coroutine has an owner that cancels it, so no work outlives the
screen or class that started it. Works across all CMP targets — mind the platform caveats
(notably `Dispatchers.IO`).

<non-negotiables>
- Launch every coroutine in `viewModelScope` or a structured scope tied to a lifecycle, never from
  `GlobalScope`, because `GlobalScope` has no lifecycle and its coroutines leak.
- Rethrow `CancellationException` before handling other exceptions, never swallow it, because a
  coroutine that catches its own cancellation keeps running as a zombie.
- Inject the dispatcher or use `expect/actual` in `commonMain` that targets JS/Wasm, never
  hardcode `Dispatchers.IO` there, because `Dispatchers.IO` exists only on JVM and Kotlin/Native
  (since coroutines 1.7.0), not on JS or Wasm.
- Expose cold flows as hot with `stateIn`/`shareIn` declared once as a `val`, never per function
  call, because a hot flow created on every call leaks.
</non-negotiables>

## Checklist

Create a todo for each item and complete them in order:

1. Read the existing async code — scopes in use, dispatcher choices, how flows are collected.
2. Identify the concern — hot-stream choice, operator, dispatcher/scope, cold→hot, or
   advanced/testing.
3. Apply the Core Rules below.
4. Before writing or reviewing code from a rule, open the reference its pointer names.
5. Check the work against the non-negotiables and the Red Flags table.

## Core Rules

### Hot-stream selection
`StateFlow` for UI state (holds latest, conflated), `Channel(BUFFERED)` for one-off effects
(single consumer), `SharedFlow` for fan-out broadcasts. Each delivers differently, so the wrong
one replays or drops events.
→ When choosing between `StateFlow`, `SharedFlow`, and `Channel`, read [references/hot-streams.md](references/hot-streams.md) — the comparison, the MVI mapping, and common mistakes.

### Flow operators
Prefer declarative operators over manual collection. `flatMapLatest` for restartable work
(search), because it cancels the previous inner flow; `combine` for multiple state sources, seeded
with `onStart` so it emits before all upstreams do, because `combine` waits for every upstream.
→ When building a pipeline such as search-as-you-type or state merged from several sources, read [references/flow-operators.md](references/flow-operators.md) — transform, flatten, combine, timing, and terminal operators.

### Main-safe dispatchers
Inject dispatchers; the callee switches with `withContext`, not the caller, so a caller can invoke
a repository safely from `Dispatchers.Main` and a test can substitute a test dispatcher.
→ When picking a dispatcher, a scope, or an error-handling shape, read [references/dispatchers-scopes.md](references/dispatchers-scopes.md) — dispatchers with CMP caveats, scopes, exception handling, `flowOn`, and common mistakes.

### Cold to hot
Expose repository flows to the UI with
`stateIn(scope, SharingStarted.WhileSubscribed(5_000), initial)`. The 5-second window keeps the
upstream alive across configuration changes and brief unsubscription instead of restarting it.
→ When exposing a repository flow to the UI, read [references/statein-sharein.md](references/statein-sharein.md) — `stateIn`/`shareIn`, the `SharingStarted` policies, and common mistakes.

### Backpressure
Pick the strategy by what the consumer needs — `buffer` to process every item, `conflate` to keep
only the latest, `collectLatest` to cancel stale work — because by default a fast producer
suspends until the consumer has processed each value.
→ When a producer emits faster than its consumer, read [references/advanced.md](references/advanced.md) — backpressure strategies.

### Callback and concurrent producers
Bridge an external callback API with `callbackFlow`, and produce from several coroutines with
`channelFlow`, because `emit` is `suspend` and will not compile in a plain callback, and `flow { }`
emitting from another coroutine throws `IllegalStateException` ("Flow invariant is violated").
→ When wrapping a callback API or producing values concurrently, read [references/advanced.md](references/advanced.md) — `callbackFlow` and `channelFlow` rules and common mistakes.

### Shared mutable state
Guard shared mutable state with `Mutex` and cap parallel work with `Semaphore`, because both
suspend the waiting coroutine instead of blocking its thread.
→ When guarding shared state or limiting concurrency, read [references/advanced.md](references/advanced.md) — `Mutex`, `Semaphore`, and why not `synchronized`.

### Testing flows
Test flows with Turbine inside `runTest`, because `runTest` skips delays and runs coroutines
deterministically.
→ When testing a flow, read [references/advanced.md](references/advanced.md) — the Turbine API and the test dependencies.

## Red Flags

| Smell | Do instead | Why |
|---|---|---|
| `GlobalScope.launch { }` | `viewModelScope` or a structured, lifecycle-bound scope | Non-negotiable 1. |
| `catch (e: Exception)` swallowing `CancellationException` | Rethrow `CancellationException` first | Non-negotiable 2. |
| Hardcoded `Dispatchers.IO` in JS/Wasm `commonMain` | Inject dispatcher / `expect/actual`; `Dispatchers.Default` fallback | Non-negotiable 3. |
| `stateIn`/`shareIn` created inside a per-call function | Declare once as a `val` | Non-negotiable 4. |
| `runBlocking` on the main thread | `launch`/`async` from a coroutine scope | `runBlocking` blocks the current thread until it completes — here, the main thread. |
