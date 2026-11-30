# compose-networking Skill Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Author the fourth skill of the Compose Multiplatform skills library — `compose-networking` — covering the Ktor client, in the same superpowers multi-skill format as `compose-architecture`, `compose-di`, and `compose-async`.

**Architecture:** One skill folder `skills/compose-networking/` with a strong-enforcement `SKILL.md` router plus five topic references. Content adapted from four Meet-Miyani sources (`networking-ktor.md`, `networking-ktor-architecture.md`, `networking-ktor-auth.md`, `networking-ktor-testing.md`), refreshed to Ktor 3.5.1 and rewritten to commit to this skill's stances instead of presenting open choices.

**Tech Stack:** Markdown only. Kotlin/Gradle/TOML appear in fenced code blocks. Verification is structural (frontmatter, grep, cross-link resolution) — no code tests.

## Global Constraints

- Skill folder: `skills/compose-networking/`. References: `skills/compose-networking/references/`.
- Exactly five references: `client-setup.md`, `data-layer.md`, `error-handling.md`, `auth-realtime.md`, `testing-di.md`.
- **No Retrofit.** Zero occurrences of `Retrofit`/`retrofit` (case-insensitive) in any file.
- **No Hilt.** Zero occurrences of `Hilt`/`hilt` (case-insensitive) in any file — the sources mention it; strip it. DI content refers to Koin, and cross-references the `compose-di` skill in prose.
- **All markdown `.md` links must resolve to one of the five in-skill files.** External `http(s)` links to ktor.io are encouraged. The sources link to each other and to `koin.md`/`hilt.md` — repoint to in-skill files or convert to prose ("see the compose-di skill", "see the compose-architecture skill", "see the compose-async skill").
- Auto-triggering: frontmatter `description` starts with "Use when ...".
- SKILL.md strong enforcement: `<HARD-GATE>`, `## Checklist` ("Create a todo for each item and complete them in order."), `## Core Rules` with inline `→ references/<file>.md` pointers, `## Red Flags — STOP` table. **No Quick Routing.**
- `name` frontmatter equals folder name: `compose-networking`.
- **Ktor version 3.5.1**, group `io.ktor`. Every dependency block carries a `// verify latest` comment. In a KMP version catalog use base artifact ids (`io.ktor:ktor-client-okhttp`), never platform-suffixed ones (`…-jvm`) — Gradle resolves the target variant.
- **Stance: the result model is a sealed `NetworkResult<T>`.** The sources call it `ApiResult` and present a "`Result<T>` vs custom sealed class" decision table. Rename to `NetworkResult<T>` everywhere and **delete the decision table**; Kotlin's `Result<T>` may be mentioned in at most one sentence as the lighter alternative. Also **delete the source anti-pattern row "Forced specific result wrapper"** — it contradicts this skill's stance.
- **Stance: `expectSuccess = false`** paired with `safeRequest`, which inspects status codes itself.
- Example names are shared across files and must match exactly: `ItemDto`, `ItemListDto`, `CreateItemRequest`, `ErrorDto`, `Item`, `ItemStatus`, `ItemApi`, `ItemRepository`, `ItemRepositoryImpl`, `createHttpClient(engine, baseUrl)`, `NetworkResult<T>`, `safeRequest`, `TokenStorage`, `AuthTokens`.

---

## File Structure

- `skills/compose-networking/SKILL.md` — router.
- `references/client-setup.md` — version catalog, per-platform engines, `createHttpClient` with ContentNegotiation/HttpTimeout/Logging/defaultRequest, `expectSuccess` stance.
- `references/data-layer.md` — `@Serializable` DTOs, DTO→domain mappers, API service, repository, type-safe Resources.
- `references/error-handling.md` — sealed `NetworkResult`, `safeRequest`, exception/status classification, server error envelope, plugin composition and install order, debug vs production logging.
- `references/auth-realtime.md` — bearer auth with `refreshTokens` + `markAsRefreshTokenRequest()`, `TokenStorage`, isolated refresh client alternative, WebSockets, SSE.
- `references/testing-di.md` — `MockEngine` patterns, request assertions, engine injection, Koin wiring.
- `README.md` — add the compose-networking row, trim the roadmap (modify).

Order: references first (Tasks 1-5), then SKILL.md (Task 6), then README (Task 7).

---

## Task 1: references/client-setup.md

**Files:**
- Create: `skills/compose-networking/references/client-setup.md`

**Interfaces:**
- Produces: `createHttpClient(engine: HttpClientEngine, baseUrl: String): HttpClient` — the factory every later reference calls. Headings `## Dependencies`, `## Platform Engines`, `## HttpClient Configuration`.

- [ ] **Step 1: Acceptance checks**

Start with `# Ktor Client Setup`; zero `retrofit`; zero `hilt`; no `.md` link outside the five in-skill files; contains `3.5.1`; contains `createHttpClient`; contains `expectSuccess = false`.

- [ ] **Step 2: Write the file**

Adapt the "Dependencies and Platform Engines" and "HttpClient Configuration" sections of source `networking-ktor.md`.

- Intro: "Dependencies, per-platform engines, and the single shared `HttpClient`. For DTOs and the repository layer see [data-layer.md](data-layer.md); for the `safeRequest` wrapper see [error-handling.md](error-handling.md)." Add: official docs link https://ktor.io/docs/client-engines.html
- `## Dependencies` — version catalog pinned to Ktor 3.5.1:

```toml
[versions]
ktor = "3.5.1"   # verify latest: https://ktor.io/docs/releases.html

[libraries]
ktor-client-core = { module = "io.ktor:ktor-client-core", version.ref = "ktor" }
ktor-client-content-negotiation = { module = "io.ktor:ktor-client-content-negotiation", version.ref = "ktor" }
ktor-serialization-kotlinx-json = { module = "io.ktor:ktor-serialization-kotlinx-json", version.ref = "ktor" }
ktor-client-logging = { module = "io.ktor:ktor-client-logging", version.ref = "ktor" }
ktor-client-auth = { module = "io.ktor:ktor-client-auth", version.ref = "ktor" }
ktor-client-websockets = { module = "io.ktor:ktor-client-websockets", version.ref = "ktor" }
ktor-client-okhttp = { module = "io.ktor:ktor-client-okhttp", version.ref = "ktor" }
ktor-client-darwin = { module = "io.ktor:ktor-client-darwin", version.ref = "ktor" }
ktor-client-cio = { module = "io.ktor:ktor-client-cio", version.ref = "ktor" }
ktor-client-js = { module = "io.ktor:ktor-client-js", version.ref = "ktor" }
ktor-client-mock = { module = "io.ktor:ktor-client-mock", version.ref = "ktor" }
```

  Note: use these base module ids in KMP — Gradle resolves the per-target variant. Do not write platform-suffixed ids such as `ktor-client-okhttp-jvm`.

  Then the source-set wiring:

```kotlin
commonMain.dependencies {
    implementation(libs.ktor.client.core)
    implementation(libs.ktor.client.content.negotiation)
    implementation(libs.ktor.serialization.kotlinx.json)
    implementation(libs.ktor.client.logging)
}

androidMain.dependencies { implementation(libs.ktor.client.okhttp) }
iosMain.dependencies { implementation(libs.ktor.client.darwin) }
jvmMain.dependencies { implementation(libs.ktor.client.cio) }
jsMain.dependencies { implementation(libs.ktor.client.js) }

commonTest.dependencies { implementation(libs.ktor.client.mock) }
```

- `## Platform Engines` table (Target | Engine class | Artifact):

  | Target | Engine class | Artifact |
  |---|---|---|
  | Android | `OkHttp` (or `Android`) | `ktor-client-okhttp` / `ktor-client-android` |
  | JVM / desktop | `CIO` (or `OkHttp`, `Java`, `Apache5`) | `ktor-client-cio` / `ktor-client-okhttp` |
  | iOS / macOS | `Darwin` | `ktor-client-darwin` |
  | JS / Wasm-JS | `Js` | `ktor-client-js` |
  | Any (tests) | `MockEngine` | `ktor-client-mock` |

  Add: "Select the engine in the platform source set and pass it into `createHttpClient` — `commonMain` code never names an engine. Verify engine availability for your exact targets at https://ktor.io/docs/client-engines.html"

- `## HttpClient Configuration` — the single factory (note it is created once and injected; see `testing-di.md` for the DI wiring):

```kotlin
fun createHttpClient(engine: HttpClientEngine, baseUrl: String): HttpClient =
    HttpClient(engine) {
        expectSuccess = false   // safeRequest inspects status itself — see error-handling.md

        install(ContentNegotiation) {
            json(Json {
                ignoreUnknownKeys = true    // tolerate new server fields
                coerceInputValues = true    // null -> declared defaults
                encodeDefaults = true
            })
        }

        defaultRequest {
            url(baseUrl)
            headers.append("Accept", "application/json")
        }

        install(HttpTimeout) {
            connectTimeoutMillis = 15_000
            requestTimeoutMillis = 30_000
            socketTimeoutMillis = 15_000
        }

        install(Logging) {
            logger = Logger.DEFAULT
            level = LogLevel.HEADERS
            sanitizeHeader { it == "Authorization" }
        }
    }
```

  Follow with: one `HttpClient` per app, created once and injected — never per request or per repository. `ignoreUnknownKeys = true` is mandatory; set `isLenient = true` only for non-standard APIs, since it accepts malformed JSON and hides data problems.

- `## expectSuccess` — this skill sets `expectSuccess = false` so `safeRequest` inspects `response.status` and returns a typed `NetworkResult`. State the rule: never mix `expectSuccess = true` with manual status inspection. Plugin install order lives in [error-handling.md](error-handling.md).

- [ ] **Step 3: Create the file with the Write tool**

- [ ] **Step 4: Run acceptance checks**

```bash
cd skills/compose-networking/references
head -1 client-setup.md                                   # Expect: # Ktor Client Setup
grep -ic 'retrofit' client-setup.md                       # Expect: 0
grep -ic 'hilt' client-setup.md                           # Expect: 0
grep -oE '\]\([^)]+\.md[^)#]*' client-setup.md | sed -E 's/\]\(//' \
  | grep -vE '^(client-setup|data-layer|error-handling|auth-realtime|testing-di)\.md' || echo "ALL LINKS IN-SKILL"
grep -c '3\.5\.1' client-setup.md                          # Expect: >= 1
grep -c 'createHttpClient' client-setup.md                 # Expect: >= 1
grep -c 'expectSuccess = false' client-setup.md            # Expect: >= 1
```
Expected: header matches, retrofit/hilt 0, "ALL LINKS IN-SKILL", version + factory + stance present.

- [ ] **Step 5: Commit**

```bash
git add skills/compose-networking/references/client-setup.md
git commit -m "feat(compose-networking): add Ktor client setup reference"
```

---

## Task 2: references/data-layer.md

**Files:**
- Create: `skills/compose-networking/references/data-layer.md`

**Interfaces:**
- Consumes: `createHttpClient(engine, baseUrl)` from Task 1.
- Produces: `ItemDto`, `ItemListDto`, `CreateItemRequest`, `Item`, `ItemStatus`, `ItemApi(client)`, `ItemRepository`/`ItemRepositoryImpl` — used by Tasks 3 and 5. Headings `## DTOs`, `## Mappers`, `## API Service`, `## Repository`, `## Type-Safe Resources`.

- [ ] **Step 1: Acceptance checks**

Start with `# Data Layer: DTOs, Mappers, Services, Repositories`; zero `retrofit`; zero `hilt`; no foreign `.md` links; contains `@Serializable`; contains `toDomain`; contains `ItemApi`.

- [ ] **Step 2: Write the file**

Adapt the "DTO Models and Serialization", "DTO-to-Domain Mappers", "API Service Layer", "Repository Pattern", and "Type-Safe Resources" sections of source `networking-ktor.md`.

- Intro: "How network data becomes domain data. Client construction is in [client-setup.md](client-setup.md); error wrapping is in [error-handling.md](error-handling.md)."
- `## DTOs` — the `ItemListDto` / `ItemDto` / `StatusDto` example verbatim from source (with `@SerialName` for snake_case keys and defaults for optional fields). Rule: DTOs mirror the API contract exactly and hold no business logic.
- `## Mappers` — the `Item` / `ItemStatus` domain models plus `fun ItemDto.toDomain()` and `fun List<ItemDto>.toDomain()`. Rule: **domain models carry no serialization annotations**; mapping happens at the repository boundary, so nothing above the data layer ever sees a DTO.
- `## API Service` — the `ItemApi` class verbatim (`getItems(page, limit)`, `getItem(id)`, `createItem(request)`, `deleteItem(id)`) plus `CreateItemRequest`. Rule: the service returns DTOs and does no mapping; the repository maps.
- `## Repository` — returns domain types wrapped in `NetworkResult<T>` (defined in [error-handling.md](error-handling.md)):

```kotlin
interface ItemRepository {
    suspend fun getItems(): NetworkResult<List<Item>>
    suspend fun getItem(id: String): NetworkResult<Item>
}

class ItemRepositoryImpl(private val client: HttpClient) : ItemRepository {

    override suspend fun getItems(): NetworkResult<List<Item>> =
        client.safeRequest<ItemListDto> { url("items") }
            .map { it.items.toDomain() }

    override suspend fun getItem(id: String): NetworkResult<Item> =
        client.safeRequest<ItemDto> { url("items/$id") }
            .map { it.toDomain() }
}
```

  Note in prose that mapping a `NetworkResult` to MVI screen state is covered by the compose-architecture skill, and that exposing a repository `Flow` is covered by the compose-async skill. **Do not link to those skills.**

  Also include the offline-first shape as a short subsection — local storage is the source of truth, the repository refreshes into it, the UI observes the local `Flow`:

```kotlin
class OfflineFirstItemRepository(
    private val api: ItemApi,
    private val dao: ItemDao,
) {
    val items: Flow<List<Item>> = dao.observeAll().map { entities -> entities.map { it.toDomain() } }

    suspend fun refresh() {
        val remote = api.getItems().items
        dao.replaceAll(remote.map { it.toEntity() })
    }
}
```

  Add one sentence: local persistence (`ItemDao`, entities) is out of scope for this skill and belongs to a future persistence skill — shown here only to place the network boundary.

- `## Type-Safe Resources` — the optional Ktor Resources plugin: add `ktor-client-resources`, `install(Resources)`, and the `@Resource`-annotated `Articles` tree with nested `ById` and `Search`, plus the `client.get(Articles.ById(id = 42))` call examples, verbatim from source. Link the official page https://ktor.io/docs/client-resources.html

- [ ] **Step 3: Create the file with the Write tool**

- [ ] **Step 4: Run acceptance checks**

```bash
cd skills/compose-networking/references
head -1 data-layer.md                                     # Expect: # Data Layer: DTOs, Mappers, Services, Repositories
grep -ic 'retrofit' data-layer.md                         # Expect: 0
grep -ic 'hilt' data-layer.md                             # Expect: 0
grep -oE '\]\([^)]+\.md[^)#]*' data-layer.md | sed -E 's/\]\(//' \
  | grep -vE '^(client-setup|data-layer|error-handling|auth-realtime|testing-di)\.md' || echo "ALL LINKS IN-SKILL"
grep -c '@Serializable' data-layer.md                      # Expect: >= 1
grep -c 'toDomain' data-layer.md                           # Expect: >= 1
grep -c 'ItemApi' data-layer.md                            # Expect: >= 1
```
Expected: header matches, retrofit/hilt 0, "ALL LINKS IN-SKILL", DTO/mapper/service present.

- [ ] **Step 5: Commit**

```bash
git add skills/compose-networking/references/data-layer.md
git commit -m "feat(compose-networking): add data layer reference"
```

---

## Task 3: references/error-handling.md

**Files:**
- Create: `skills/compose-networking/references/error-handling.md`

**Interfaces:**
- Consumes: `ItemDto`, `ItemRepository` naming from Task 2.
- Produces: `NetworkResult<T>` (with `Success` and `Failure` subtypes `HttpError`, `NetworkError`, `Timeout`, `Unauthorized`, `SerializationError`, `Unknown`), `map`/`fold`/`getOrNull` operators, `safeRequest`, `classifyException`, `classifyStatus`, `ErrorDto`, `tryParseError` — referenced by Tasks 2, 5, and SKILL.md. Headings `## NetworkResult`, `## safeRequest`, `## Exception Classification`, `## Plugin Composition`, `## Logging`.

- [ ] **Step 1: Acceptance checks**

Start with `# Network Error Handling`; zero `retrofit`; zero `hilt`; no foreign `.md` links; contains `NetworkResult`; contains `safeRequest`; contains `CancellationException`; contains **zero** occurrences of `ApiResult` (the source's name must be fully renamed).

- [ ] **Step 2: Write the file**

Adapt the source `networking-ktor-architecture.md`, committing to the stance.

- Intro: "Every network call returns a typed result. This skill uses a sealed `NetworkResult<T>` produced by a `safeRequest` wrapper, paired with `expectSuccess = false` from [client-setup.md](client-setup.md)." Add one sentence only: "Kotlin's stdlib `Result<T>` is a lighter alternative when the UI never branches on error kind; everything below assumes `NetworkResult`." **Do not reproduce the source's comparison table.**
- `## NetworkResult` — the sealed hierarchy, renamed from the source's `ApiResult`:

```kotlin
sealed class NetworkResult<out T> {
    data class Success<T>(val data: T) : NetworkResult<T>()

    sealed class Failure : NetworkResult<Nothing>() {
        data class HttpError(val code: Int, val message: String?, val serverMessage: String? = null) : Failure()
        data class NetworkError(val message: String? = null) : Failure()
        data class Timeout(val message: String? = null) : Failure()
        data class Unauthorized(val serverMessage: String? = null) : Failure()
        data class SerializationError(val message: String? = null) : Failure()
        data class Unknown(val throwable: Throwable) : Failure()
    }
}

inline fun <T, R> NetworkResult<T>.map(transform: (T) -> R): NetworkResult<R> = when (this) {
    is NetworkResult.Success -> NetworkResult.Success(transform(data))
    is NetworkResult.Failure -> this
}

inline fun <T, R> NetworkResult<T>.fold(
    onSuccess: (T) -> R,
    onFailure: (NetworkResult.Failure) -> R,
): R = when (this) {
    is NetworkResult.Success -> onSuccess(data)
    is NetworkResult.Failure -> onFailure(this)
}

fun <T> NetworkResult<T>.getOrNull(): T? = (this as? NetworkResult.Success)?.data
```

- `## safeRequest` — the wrapper, with the mandatory `CancellationException` rethrow:

```kotlin
suspend inline fun <reified T> HttpClient.safeRequest(
    block: HttpRequestBuilder.() -> Unit,
): NetworkResult<T> = try {
    val response = request { block() }
    when (response.status.value) {
        in 200..299 -> NetworkResult.Success(response.body<T>())
        else -> classifyStatus(response.status.value, tryParseError(response))
    }
} catch (e: CancellationException) {
    throw e                       // never swallow — breaks structured concurrency
} catch (e: Exception) {
    classifyException(e)
}
```

  Note: for `204 No Content`, call `safeRequest<Unit> { … }`.

  Server error envelope parsing, which must never itself throw:

```kotlin
@Serializable
data class ErrorDto(
    val message: String? = null,
    val error: String? = null,
    val detail: String? = null,
) {
    val displayMessage: String? get() = message ?: error ?: detail
}

suspend fun tryParseError(response: HttpResponse): String? =
    runCatching { response.body<ErrorDto>().displayMessage }.getOrNull()
```

- `## Exception Classification` — `classifyException` and `classifyStatus` verbatim from source with `ApiResult` renamed to `NetworkResult` (timeouts → `Timeout`; `IOException`/`UnresolvedAddressException` → `NetworkError`; serialization exceptions → `SerializationError`; `ClientRequestException` 401 → `Unauthorized`, else `HttpError`; `ServerResponseException` → `HttpError`; else `Unknown`; and the status map 401/403/404/429/400..599). Add the rule sentence: Ktor exception types stop here — nothing above the data layer sees `ClientRequestException`.
- `## Plugin Composition` — the "what goes where" table (defaultRequest / ContentNegotiation / HttpTimeout / Logging / Auth / HttpRequestRetry / ContentEncoding), with the Auth row pointing to [auth-realtime.md](auth-realtime.md). Then install order:

```
ContentNegotiation → Auth → HttpRequestRetry → HttpTimeout → ContentEncoding
```

  with the reasons: plugins run in install order on requests and reverse order on responses; install `HttpRequestRetry` before `HttpTimeout` so timeouts are retryable; keep `Auth`'s 401 handling separate from retry.

  Include the custom-plugin escape hatch (`createClientPlugin` with `ApiKeyPlugin`/`ApiKeyConfig` and `onRequest`) verbatim from source, marked advanced.
- `## Logging` — debug vs production table: `LogLevel.BODY` in debug, `LogLevel.HEADERS` or uninstalled in production; `sanitizeHeader` for `Authorization` is required in production.
- `## Anti-Patterns` — the source table minus the "Forced specific result wrapper" row (it contradicts this skill's stance). Keep: `HttpClient` per request; swallowing `CancellationException`; logging bodies in production; mixing `expectSuccess = true` with manual status inspection; random plugin install order.

- [ ] **Step 3: Create the file with the Write tool**

- [ ] **Step 4: Run acceptance checks**

```bash
cd skills/compose-networking/references
head -1 error-handling.md                                 # Expect: # Network Error Handling
grep -ic 'retrofit' error-handling.md                     # Expect: 0
grep -ic 'hilt' error-handling.md                         # Expect: 0
grep -c 'ApiResult' error-handling.md                     # Expect: 0  (renamed to NetworkResult)
grep -oE '\]\([^)]+\.md[^)#]*' error-handling.md | sed -E 's/\]\(//' \
  | grep -vE '^(client-setup|data-layer|error-handling|auth-realtime|testing-di)\.md' || echo "ALL LINKS IN-SKILL"
grep -c 'NetworkResult' error-handling.md                  # Expect: >= 1
grep -c 'safeRequest' error-handling.md                    # Expect: >= 1
grep -c 'CancellationException' error-handling.md          # Expect: >= 1
grep -c 'Forced specific result wrapper' error-handling.md # Expect: 0
```
Expected: header matches, retrofit/hilt 0, ApiResult 0, "ALL LINKS IN-SKILL", NetworkResult/safeRequest/CancellationException present, contradicting row absent.

- [ ] **Step 5: Commit**

```bash
git add skills/compose-networking/references/error-handling.md
git commit -m "feat(compose-networking): add error handling reference"
```

---

## Task 4: references/auth-realtime.md

**Files:**
- Create: `skills/compose-networking/references/auth-realtime.md`

**Interfaces:**
- Consumes: `createHttpClient` shape from Task 1.
- Produces: `TokenStorage`, `AuthTokens`, `RefreshRequest`, `TokenResponse`. Headings `## Bearer Token Auth`, `## Token Storage`, `## WebSockets`, `## Server-Sent Events`.

- [ ] **Step 1: Acceptance checks**

Start with `# Auth, WebSockets, and SSE`; zero `retrofit`; zero `hilt`; no foreign `.md` links; contains `markAsRefreshTokenRequest`; contains `TokenStorage`; contains `install(WebSockets)`; contains `install(SSE)`.

- [ ] **Step 2: Write the file**

Adapt source `networking-ktor-auth.md`.

- Intro: "Bearer tokens with automatic refresh, plus the two realtime transports. Client construction is in [client-setup.md](client-setup.md)." Docs links: https://ktor.io/docs/client-bearer-auth.html , https://ktor.io/docs/client-websockets.html , https://ktor.io/docs/client-server-sent-events.html
- `## Bearer Token Auth` — the `createAuthenticatedClient(engine, baseUrl, tokenStorage, onSessionExpired)` example verbatim from source: `install(Auth) { bearer { loadTokens {…}; refreshTokens {…}; sendWithoutRequest {…} } }`. The key-points list, kept verbatim in substance:
  - `markAsRefreshTokenRequest()` — **the default**; it stops the refresh call from being intercepted by the `Auth` plugin, which is what prevents an infinite refresh loop.
  - `oldTokens` — Ktor's `RefreshTokensParams` receiver exposes the expired tokens.
  - `sendWithoutRequest` — skips auth for public endpoints (login, register).
  - returning `null` from `refreshTokens` signals refresh failure; Ktor will not retry the original request.
- `### Alternative: isolated refresh client` — the `refreshBearerToken(...)` example verbatim, using a separate `HttpClient` with no `Auth` plugin, closed via `.use {}`. State plainly that `markAsRefreshTokenRequest()` is the default and this is only for teams that want explicit separation; call it from inside `refreshTokens`.
- `## Token Storage` — the `TokenStorage` interface and `AuthTokens` data class verbatim. Note: implement with DataStore, Keychain, or encrypted preferences per platform; convert to `BearerTokens` only at the plugin boundary; never log tokens (see the logging rules in [error-handling.md](error-handling.md)).
- `## WebSockets` — add `ktor-client-websockets`; the `install(WebSockets) { pingIntervalMillis = 30_000 }` config; the `client.webSocket("wss://…") { send(Frame.Text(...)); for (frame in incoming) { … } }` loop; the `webSocketSession` handle example; and the `KotlinxWebsocketSerializationConverter(Json)` + `sendSerialized`/`receiveDeserialized` variant — all verbatim from source.
- `## Server-Sent Events` — note SSE support ships in `ktor-client-core` (no extra artifact); `install(SSE)`; the `client.sse("https://…/events") { incoming.collect { event -> … } }` example. Then the SSE-vs-WebSocket table (direction, protocol, auto-reconnect, binary, use case) and the rule: prefer SSE for server-push; use WebSockets when the client also sends frequently.

- [ ] **Step 3: Create the file with the Write tool**

- [ ] **Step 4: Run acceptance checks**

```bash
cd skills/compose-networking/references
head -1 auth-realtime.md                                  # Expect: # Auth, WebSockets, and SSE
grep -ic 'retrofit' auth-realtime.md                      # Expect: 0
grep -ic 'hilt' auth-realtime.md                          # Expect: 0
grep -oE '\]\([^)]+\.md[^)#]*' auth-realtime.md | sed -E 's/\]\(//' \
  | grep -vE '^(client-setup|data-layer|error-handling|auth-realtime|testing-di)\.md' || echo "ALL LINKS IN-SKILL"
grep -c 'markAsRefreshTokenRequest' auth-realtime.md       # Expect: >= 1
grep -c 'TokenStorage' auth-realtime.md                    # Expect: >= 1
grep -c 'install(WebSockets)' auth-realtime.md             # Expect: >= 1
grep -c 'install(SSE)' auth-realtime.md                    # Expect: >= 1
```
Expected: header matches, retrofit/hilt 0, "ALL LINKS IN-SKILL", auth + both transports present.

- [ ] **Step 5: Commit**

```bash
git add skills/compose-networking/references/auth-realtime.md
git commit -m "feat(compose-networking): add auth and realtime reference"
```

---

## Task 5: references/testing-di.md

**Files:**
- Create: `skills/compose-networking/references/testing-di.md`

**Interfaces:**
- Consumes: `createHttpClient` (Task 1), `ItemApi`/`ItemRepositoryImpl`/`CreateItemRequest` (Task 2), `NetworkResult`/`safeRequest` (Task 3). Headings `## MockEngine`, `## Request Assertions`, `## Engine Injection`, `## DI Wiring`, `## Anti-Patterns`.

- [ ] **Step 1: Acceptance checks**

Start with `# Testing and DI`; zero `retrofit`; zero `hilt`; no foreign `.md` links; contains `MockEngine`; contains `runTest`; contains `single {` (the Koin snippet).

- [ ] **Step 2: Write the file**

Adapt source `networking-ktor-testing.md`, with all Hilt content removed.

- Intro: "Deterministic network tests with `MockEngine`, and how the client gets injected. The factory under test is `createHttpClient` from [client-setup.md](client-setup.md)." Docs link: https://ktor.io/docs/client-testing.html
- `## MockEngine` — `commonTest` dependency `io.ktor:ktor-client-mock:3.5.1` (`// verify latest`). The success test verbatim from source (`getItem returns mapped domain model`, asserting `request.url.encodedPath` and responding with JSON + `ContentType` header, then asserting the mapped domain field).

  The error test, rewritten for this skill's stance (the source's version used `expectSuccess = true` and `assertFailsWith<ClientRequestException>`; here the wrapper returns a typed failure):

```kotlin
@Test
fun `getItem returns HttpError on 404`() = runTest {
    val mockEngine = MockEngine {
        respond(
            content = """{"error":"not found"}""",
            status = HttpStatusCode.NotFound,
            headers = headersOf(HttpHeaders.ContentType, "application/json"),
        )
    }
    val repo = ItemRepositoryImpl(createHttpClient(mockEngine, "https://api.example.com/"))

    val result = repo.getItem("999")

    assertTrue(result is NetworkResult.Failure.HttpError)
    assertEquals(404, (result as NetworkResult.Failure.HttpError).code)
}
```

  Then the multiple-responses example (`when (request.url.encodedPath)` dispatching to different `respond(...)` calls with `respondError(HttpStatusCode.NotFound)` as the fallback), verbatim from source.
- `## Request Assertions` — the `createItem sends correct request` test verbatim (asserting `HttpMethod.Post`, content type, and that the serialized body contains the field, then responding `Created`).
- `## Engine Injection` — accept `HttpClientEngine` as a parameter so tests inject `MockEngine`; production passes the platform engine. Share the same `createHttpClient` factory between production and tests so plugin configuration cannot drift.
- `## DI Wiring` — Koin only:

```kotlin
val networkModule = module {
    single { createHttpClient(engine = get(), baseUrl = "https://api.example.com/") }
    single { ItemApi(get()) }
    single<ItemRepository> { ItemRepositoryImpl(get()) }
}

// platform modules supply the engine
// androidMain: single<HttpClientEngine> { OkHttp.create() }
// iosMain:     single<HttpClientEngine> { Darwin.create() }
```

  Add in prose (no link): full Koin module organization, `expect/actual` platform modules, and scoping are covered by the compose-di skill.
- `## Anti-Patterns` — the source table with Hilt-specific content removed. Keep: DTOs used directly in UI state; network calls in composables; no timeout configuration; hardcoded base URLs; parsing/mapping inside the API service; a new `HttpClient` per test; no compression for text-heavy APIs.

- [ ] **Step 3: Create the file with the Write tool**

- [ ] **Step 4: Run acceptance checks**

```bash
cd skills/compose-networking/references
head -1 testing-di.md                                     # Expect: # Testing and DI
grep -ic 'retrofit' testing-di.md                         # Expect: 0
grep -ic 'hilt' testing-di.md                             # Expect: 0
grep -oE '\]\([^)]+\.md[^)#]*' testing-di.md | sed -E 's/\]\(//' \
  | grep -vE '^(client-setup|data-layer|error-handling|auth-realtime|testing-di)\.md' || echo "ALL LINKS IN-SKILL"
grep -c 'MockEngine' testing-di.md                         # Expect: >= 1
grep -c 'runTest' testing-di.md                            # Expect: >= 1
grep -c 'single {' testing-di.md                           # Expect: >= 1
```
Expected: header matches, retrofit/hilt 0, "ALL LINKS IN-SKILL", MockEngine/runTest/Koin present.

- [ ] **Step 5: Commit**

```bash
git add skills/compose-networking/references/testing-di.md
git commit -m "feat(compose-networking): add testing and DI reference"
```

---

## Task 6: SKILL.md (router)

**Files:**
- Create: `skills/compose-networking/SKILL.md`

**Interfaces:**
- Consumes: the five reference filenames from Tasks 1-5.

- [ ] **Step 1: Acceptance checks**

Frontmatter `name: compose-networking` and `description` starting with `Use when`; one `<HARD-GATE>`; one `## Checklist`; one `## Red Flags`; `Quick Routing` count 0; `retrofit`/`hilt` counts 0; `→ references/<file>.md` pointers to all five references, each resolving to an existing file.

- [ ] **Step 2: Write the file**

```markdown
---
name: compose-networking
description: Use when adding or reviewing HTTP networking in a Compose Multiplatform app — configuring the Ktor client and platform engines, modeling DTOs and mappers, writing API service or repository code, handling network errors, wiring bearer-token auth, WebSockets or SSE, or testing with MockEngine.
---

# Compose Multiplatform Networking (Ktor)

HTTP networking for Compose Multiplatform with the Ktor client. One shared
`HttpClient`, DTOs mapped to domain models at the data boundary, and every call
returning a typed `NetworkResult<T>`.

<HARD-GATE>
- Build ONE `HttpClient` and inject it. NEVER construct one per request or per repository.
- NEVER let a DTO or a Ktor exception (`ClientRequestException`, `HttpResponse`) escape the data layer.
- Every request goes through `safeRequest` and returns `NetworkResult<T>`.
- ALWAYS rethrow `CancellationException` before handling other exceptions.
- NEVER log request bodies or unsanitized `Authorization` headers in production.
</HARD-GATE>

## Checklist

Create a todo for each item and complete them in order:

1. Read the existing networking code — where the client is built, which engine each source set uses, how errors surface today.
2. Identify the concern — client setup, data layer, error handling, auth/realtime, or testing.
3. Apply the Core Rules below.
4. Load the relevant reference for depth.
5. Check the work against the Red Flags table.
6. Cover the change with a `MockEngine` test that uses the same client factory as production.

## Core Rules

### One client, engine per platform
`createHttpClient(engine, baseUrl)` installs ContentNegotiation (with
`ignoreUnknownKeys = true`), `HttpTimeout`, `Logging`, and `defaultRequest`, and
sets `expectSuccess = false`. `commonMain` never names an engine — the platform
source set supplies `OkHttp` / `Darwin` / `CIO` / `Js`.
→ dependencies, engines, client configuration: [references/client-setup.md](references/client-setup.md)

### DTOs stop at the repository
`@Serializable` DTOs mirror the API contract; domain models carry no
serialization annotations. The API service returns DTOs, the repository maps
them with `toDomain()` and returns domain types.
→ DTOs, mappers, service and repository layers: [references/data-layer.md](references/data-layer.md)

### Typed results, not exceptions
`safeRequest` inspects the status, parses the error envelope, and classifies
failures into `NetworkResult.Failure` variants. Ktor exception types never
travel upward.
→ NetworkResult, safeRequest, classification, plugin order: [references/error-handling.md](references/error-handling.md)

### Auth and realtime
Bearer tokens via the `Auth` plugin, with `markAsRefreshTokenRequest()` inside
`refreshTokens` so the refresh call is not intercepted. SSE for server-push,
WebSockets when the client also sends.
→ bearer auth, token storage, WebSockets, SSE: [references/auth-realtime.md](references/auth-realtime.md)

### Test with MockEngine
Inject `HttpClientEngine`; tests pass `MockEngine` into the same
`createHttpClient` factory production uses, so plugin config cannot drift.
→ MockEngine patterns, request assertions, Koin wiring: [references/testing-di.md](references/testing-di.md)

## Red Flags — STOP

| Smell | Fix |
|---|---|
| `HttpClient` built per request or per repository | One instance, created once and injected |
| DTO used in UI state or a domain signature | Map with `toDomain()` at the repository boundary |
| `ClientRequestException` caught in a ViewModel | Classify in `safeRequest`; return `NetworkResult.Failure` |
| `catch (e: Exception)` around a request with no rethrow | Rethrow `CancellationException` first |
| `expectSuccess = true` plus manual `response.status` checks | Pick one — this skill uses `expectSuccess = false` + `safeRequest` |
| Missing `ignoreUnknownKeys = true` | Add it — a new server field must not crash the client |
| `LogLevel.BODY` or unsanitized `Authorization` in production | `LogLevel.HEADERS` + `sanitizeHeader { it == "Authorization" }` |
| Refresh call made by the same authenticated client | `markAsRefreshTokenRequest()`, or an isolated refresh client |
| Base URL hardcoded at call sites | `defaultRequest { url(baseUrl) }`, base URL injected |
| No timeouts configured | `install(HttpTimeout)` with connect/request/socket values |
| Mapping or parsing inside the API service | Service returns DTOs; the repository maps |
| Tests hitting the live network | `MockEngine` through the shared client factory |
```

- [ ] **Step 3: Create the file with the Write tool**

- [ ] **Step 4: Run acceptance checks**

```bash
cd skills/compose-networking
sed -n '1,5p' SKILL.md
grep -c '^name: compose-networking$' SKILL.md      # Expect: 1
grep -c '^description: Use when' SKILL.md          # Expect: 1
grep -c '<HARD-GATE>' SKILL.md                     # Expect: 1
grep -c '## Checklist' SKILL.md                    # Expect: 1
grep -c '## Red Flags' SKILL.md                    # Expect: 1
grep -c 'Quick Routing' SKILL.md                   # Expect: 0
grep -ic 'retrofit' SKILL.md                       # Expect: 0
grep -ic 'hilt' SKILL.md                           # Expect: 0
for f in $(grep -oE 'references/[a-z-]+\.md' SKILL.md | sort -u); do
  test -f "$f" && echo "OK $f" || echo "MISSING $f"
done                                               # Expect: OK for all five
```
Expected: frontmatter greps 1, markers 1 each, Quick Routing 0, retrofit/hilt 0, all five references OK.

- [ ] **Step 5: Commit**

```bash
git add skills/compose-networking/SKILL.md
git commit -m "feat(compose-networking): add SKILL.md router"
```

---

## Task 7: README + cross-link verification

**Files:**
- Modify: `README.md`

- [ ] **Step 1: Acceptance checks**

README Skills table lists `compose-networking`; the roadmap no longer lists networking as pending; the whole-skill cross-link check passes.

- [ ] **Step 2: Edit the README**

Read `README.md` first. Add a row to the Skills table after the compose-async row:

```markdown
| [compose-networking](skills/compose-networking/SKILL.md) | Ktor client: setup, DTOs, error handling, auth, WebSockets/SSE, MockEngine |
```

In the Roadmap paragraph, remove "networking," from the pending list.

- [ ] **Step 3: Apply the edit with the Edit tool**

- [ ] **Step 4: Run the cross-link check**

```bash
cd skills/compose-networking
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
git commit -m "docs: add compose-networking to skills index"
```

---

## Self-Review

**Spec coverage:**
- Five references, exact names and content split → Tasks 1-5. ✓
- Retrofit excluded, never mentioned → `grep -ic retrofit` = 0 in every task. ✓
- Hilt excluded (sources mention it) → `grep -ic hilt` = 0 in every task; DI content is Koin-only. ✓
- Sealed `NetworkResult<T>` stance, decision table deleted, contradicting anti-pattern row deleted → Task 3 (`ApiResult` = 0, `Forced specific result wrapper` = 0). ✓
- `expectSuccess = false` paired with `safeRequest` → Task 1 check + Task 3 wrapper + Task 5 error test rewritten to assert the typed failure. ✓
- kotlinx.serialization with `ignoreUnknownKeys` → Task 1 factory, Task 6 Red Flags. ✓
- DTO ≠ domain, mappers at the boundary → Task 2, HARD-GATE, Red Flags. ✓
- One injected `HttpClient` → Task 1 rule, Task 5 DI wiring, HARD-GATE. ✓
- Ktor 3.5.1 + `// verify latest`, base (non-suffixed) KMP artifact ids → Task 1 catalog, Task 5 test dep. ✓
- Auth (refresh without recursion), WebSockets, SSE → Task 4. ✓
- MockEngine testing → Task 5. ✓
- Auto-trigger description, HARD-GATE/Checklist/Core Rules/Red Flags, no Quick Routing → Task 6. ✓
- In-skill links only; cross-skill references (compose-di, compose-architecture, compose-async) as prose → link filter in every reference task + explicit prose instructions in Tasks 2 and 5. ✓

**Deviation from the spec, deliberate:** the spec's Core-Rule sketch said auth uses "an isolated refresh client to avoid recursion". The Ktor-documented default is `markAsRefreshTokenRequest()`, which solves the same problem with less ceremony, so Task 4 makes that the default and documents the isolated client as the alternative. Task 6's Core Rule wording matches.

**Placeholder scan:** no "TBD", no "similar to Task N" — every task carries its own code. Engine availability carries a docs link rather than a guess, per the dependency-verification rule. ✓

**Type/name consistency:** `createHttpClient(engine, baseUrl)` (Tasks 1, 5, 6); `ItemDto`/`ItemListDto`/`Item`/`ItemStatus`/`toDomain()`/`ItemApi`/`ItemRepository`/`ItemRepositoryImpl` (Tasks 2, 5); `NetworkResult<T>` with `Success`/`Failure.HttpError|NetworkError|Timeout|Unauthorized|SerializationError|Unknown`, `safeRequest`, `classifyException`, `classifyStatus`, `ErrorDto`, `tryParseError` (Tasks 2, 3, 5, 6); `TokenStorage`/`AuthTokens` (Task 4). Repository signatures in Task 2 return `NetworkResult<…>`, matching the Task 5 test assertions. ✓
