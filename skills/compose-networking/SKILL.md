---
name: compose-networking
description: Use when adding or reviewing HTTP networking in a Compose Multiplatform app — configuring the Ktor client and platform engines, modeling DTOs and mappers, writing API service or repository code, handling network errors, wiring bearer-token auth, WebSockets or SSE, or testing with MockEngine.
---

# Compose Multiplatform Networking (Ktor)

HTTP networking for Compose Multiplatform with the Ktor client, because one client API runs on
every target through a per-platform engine. One shared `HttpClient`, DTOs mapped to domain models
at the data boundary, and every call returning a typed `NetworkResult<T>`.

<non-negotiables>
- Build one `HttpClient` and inject it, never construct one per request or per repository,
  because a client per request wastes the connection pool and leaks resources.
- Keep DTOs and Ktor types (`ClientRequestException`, `HttpResponse`) inside the data layer, never
  let one escape it, because a layer coupled to the API contract breaks when the API changes.
- Route every request through `safeRequest` or `safeCall` and return `NetworkResult<T>`, never a
  raw throwing call, because the wrappers keep failure classification in one place.
- Rethrow `CancellationException` before handling other exceptions, because swallowing it breaks
  structured concurrency and the coroutine never cancels.
- Sanitize `Authorization` in production logs, never logging request bodies or an unsanitized
  `Authorization` header, because both leak tokens and personal data.
</non-negotiables>

## Checklist

Create a todo for each item and complete them in order:

1. Read the existing networking code — where the client is built, which engine each source set
   uses, how errors surface today.
2. Identify the concern — client setup, data layer, error handling, auth/realtime, or testing.
3. Apply the Core Rules below.
4. Before writing or reviewing code from a rule, open the reference its pointer names.
5. Cover the change with a `MockEngine` test that uses the same client factory as production.
6. Check the work against the non-negotiables and the Red Flags table.

## Core Rules

### Engine per platform
Supply the engine (`OkHttp` / `Darwin` / `CIO` / `Js`) from the platform source set; `commonMain`
never names one, because each engine supports only some platforms.
→ When adding dependencies or choosing an engine, read [references/client-setup.md](references/client-setup.md) — the dependency block and the per-target engine table.

### One client factory
Install `ContentNegotiation`, `HttpTimeout`, `Logging`, and `defaultRequest` in one
`createHttpClient(engine, baseUrl)` factory, because every client handle then shares one config.
→ When configuring the client, read [references/client-setup.md](references/client-setup.md) — the factory, `defaultRequest` URL rules, `expectSuccess`, and common mistakes.

### Tolerant decoding
Set `ignoreUnknownKeys = true` in the client's `Json`, because a new server field must not crash
the client.
→ When changing JSON settings, read [references/client-setup.md](references/client-setup.md) — the `Json` configuration in the factory.

### Status or exceptions
Set `expectSuccess = false` on the shared client so `safeRequest` inspects the status; opt one
request into `expectSuccess = true` only when `safeCall` classifies its thrown exception, because
`expectSuccess = true` throws `ClientRequestException` before a manual status check runs.
→ When a call needs a different validation mode, read [references/error-handling.md](references/error-handling.md) — `safeCall` and the per-request override.

### Pick the wrapper by call shape
Wrap a request built on `HttpClient` in `safeRequest`, which also parses the error envelope; wrap
any other suspending call — a repository calling an API service — in `safeCall`, because
`safeRequest` reads the `HttpResponse` status and a service call returns a decoded DTO instead.
→ When handling network errors, read [references/error-handling.md](references/error-handling.md) — `NetworkResult`, `safeRequest`, `safeCall`, classification, and plugin order.

### DTOs stop at the repository
The API service returns `@Serializable` DTOs that mirror the API contract; the repository maps
them with `toDomain()` to domain models with no serialization annotations, because mapping
inside the service mixes concerns and is harder to test.
→ When writing DTOs, mappers, an API service, or a repository, read [references/data-layer.md](references/data-layer.md) — DTOs, mappers, service and repository layers, and common mistakes.

### Bearer auth
Attach tokens with the `Auth` plugin's `bearer` provider, calling `markAsRefreshTokenRequest()`
inside the refresh request's builder lambda in `refreshTokens`, because the plugin then leaves
that request alone instead of looping on refresh.
→ When wiring login, tokens, or refresh, read [references/auth-realtime.md](references/auth-realtime.md) — bearer auth, the isolated refresh client, token storage, and common mistakes.

### Realtime transport
Use SSE for server-push and WebSockets when the client also sends, because SSE carries traffic
from server to client only.
→ When adding a live feed or a two-way channel, read [references/auth-realtime.md](references/auth-realtime.md) — WebSockets, SSE, and when to use each.

### Test with MockEngine
Inject `HttpClientEngine` so tests pass `MockEngine` into the same `createHttpClient` factory
production uses, because a separate test client lets the plugin config drift.
→ When testing networking code, read [references/testing-di.md](references/testing-di.md) — `MockEngine` patterns, request assertions, Koin wiring, and common mistakes.

## Red Flags

| Smell | Do instead | Why |
|---|---|---|
| `HttpClient` built per request or per repository | One instance, created once and injected | Non-negotiable 1. |
| DTO used in UI state or a domain signature | Map with `toDomain()` at the repository boundary | Non-negotiable 2. |
| `ClientRequestException` caught in a ViewModel | Classify in `safeRequest`; return `NetworkResult.Failure` | Non-negotiable 2. |
| `catch (e: Exception)` around a request with no rethrow | Rethrow `CancellationException` first | Non-negotiable 4. |
| `LogLevel.BODY` or unsanitized `Authorization` in production | `LogLevel.HEADERS` + `sanitizeHeader { it == "Authorization" }` | Non-negotiable 5. |
