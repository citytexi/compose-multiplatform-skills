# Corrections to the upstream source

Read this before porting or reviewing code that involves coroutines,
dispatchers, Ktor, Room, DataStore, Paging, or exceptions in shared code.

The Meet-Miyani source contains each defect below. Every one was caught in
review after being copied into a draft, so keep these corrections in place when
adapting nearby material. The rule behind most of them: every type named in
`commonMain` must exist on every target the skill claims.

## Coroutines

- **`Dispatchers.IO` is JVM + Kotlin/Native only (since coroutines 1.7.0), not
  Kotlin/JS or Wasm.** The source claims "all targets since 1.7"; that is wrong
  (kotlinx.coroutines issue #3205). In `commonMain` that targets JS/Wasm,
  inject the dispatcher or use `expect/actual`, falling back to
  `Dispatchers.Default` / `limitedParallelism(n)`.
- **`Dispatchers.Main` artifacts:** Android needs `kotlinx-coroutines-android`;
  Darwin/iOS is included; desktop JVM needs `kotlinx-coroutines-swing` or
  `kotlinx-coroutines-javafx`.
- **`async` exceptions:** "deferred until `await()`" holds for a top-level
  `async` in a `CoroutineScope`/`supervisorScope`. A structured child `async`
  propagates to the parent `Job` immediately.

## Exceptions in shared code

- **`IOException` in shared code is `kotlinx.io.IOException`** (expect/actual,
  every target; Ktor 3 is built on kotlinx-io). `java.io.IOException` and
  `java.nio.channels.UnresolvedAddressException` are JVM-only. The source
  matches the latter in `classifyException`, which breaks the iOS/JS/Wasm
  build.

## Ktor

- **`markAsRefreshTokenRequest()` goes inside the refresh request's builder
  lambda.** It is an `HttpRequestBuilder` extension that tags one request. The
  source calls it bare in the `refreshTokens { }` scope, where it does not
  compile and would not stop the refresh loop.
- **`ContentType.withCharsetIfNeeded` appends a charset only for `text/*`**, so
  `application/json` stays bare. Still assert on the media type, not the full
  header string, in sample tests.

## Room, DataStore, Paging

- **`setQueryCoroutineContext(Dispatchers.IO)` breaks a Room build that reaches
  JS or Wasm.** `room3-runtime` publishes `js` and `wasmJs`, so the
  `commonMain` builder is compiled for targets where `Dispatchers.IO` does not
  exist. Corollary: a repository does not wrap a DAO call in
  `withContext(ioDispatcher)`. Room already dispatches its own queries, so the
  wrapper is redundant and reintroduces the non-portable dispatcher.
- **A typed `DataStore<T>` serializer in `commonMain` is okio-based, not
  `java.io`.** The source's serializer takes `InputStream`/`OutputStream` and
  creates its file with `File(context.filesDir, …)` — three JVM-only types, and
  a `context` not in scope, inside a section presented as multiplatform.
  Re-derive from the official KMP guide rather than porting the JVM shape.
- **The upstream Paging files do not compile in `commonMain`.** The
  `RemoteMediator` uses `java.util.concurrent.TimeUnit` and
  `System.currentTimeMillis()` — twice in `load`/`initialize`, and again as a
  remote-key property default that is easy to miss. It wraps its writes in
  Android-only `withTransaction`, which the source's own Room file already calls
  unavailable in KMP, and catches Retrofit's `HttpException`, a type this
  library has no import for. The plain `PagingSource` catches `HttpException`
  too, and the testing file constructs a bare `IOException`.
