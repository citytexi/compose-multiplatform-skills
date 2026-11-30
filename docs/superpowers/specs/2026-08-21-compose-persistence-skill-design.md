# Design: compose-persistence Skill

**Date:** 2026-08-21
**Status:** Approved
**Author:** citytexi

## Summary

Seventh skill in the Compose Multiplatform skills library: `compose-persistence`,
covering local storage in a CMP app — a Room 3 database, DataStore settings, and
Paging 3 lists, joined by an offline-first repository. It follows the conventions
in `CLAUDE.md`: a strong-enforcement `SKILL.md` router plus focused `references/`,
auto-triggering, inline contextual pointers, no Quick Routing table. Content is
adapted from five Meet-Miyani sources and verified against Google Maven metadata
and the official documentation, which corrected a large fraction of it.

This skill closes the hole `compose-networking` left open: its `data-layer.md`
shows an `OfflineFirstItemRepository` and defers `ItemDao` and the entities to
"a future persistence skill". That is this one.

## Scope

**In scope:** Room 3 on CMP — Gradle and KSP wiring, the per-source-set SQLite
driver, `@ConstructedBy`, entities and relations, DAO patterns and return types,
connection-level transactions, schema migrations, and the Room 2.x port.
DataStore — Preferences and typed, created in `commonMain` over okio, held as a
singleton, with the platform file paths. Paging 3 — `PagingSource` by hand and
from a DAO, `Pager` configuration, the repository-level mapping that keeps
entities out of the UI, the ViewModel and Compose collection, and offline paging
with `RemoteMediator`. Testing all three, and wiring all three into Koin.

**Excluded — other libraries:** SQLDelight. Named once, in the router intro, as
the right call for a project whose targets include `iosX64`, `macosX64`,
`mingwX64`, `tvosX64`, or `watchosX64` — which Room 3 no longer publishes — or a
project needing a dialect other than SQLite. Realm, ObjectBox, and Store are
candidates for their own skills and are not mentioned.

**Excluded — Android-only:** `SharedPreferences` (appears only as a migration
source), `MultiProcessDataStoreFactory`, `paging-runtime` and its RecyclerView
adapters, `allowMainThreadQueries()`, and `withTransaction`. A CMP skill must
not teach APIs that cannot compile in `commonMain`.

**Excluded — repository stance:** Hilt wiring, and Retrofit's `HttpException`,
which the upstream Paging files catch. Expected `grep -ic hilt` for this skill is
0.

**Room 2.x is not excluded, it is non-default.** Room 2.8.4 is current, supported,
and KMP-capable; `room2-to-room3.md` is written as "how to move", never as "2.x
is dead". It also names the one case where 2.x is *required*: a project targeting
`iosX64`, `macosX64`, `tvosX64` or `watchosX64` cannot use Room 3 at all and stays on
2.8.4; a project needing `mingwX64` has no Room at any version and needs SQLDelight.

## Opinionated Defaults

- **Room 3 (`androidx.room3`, package `androidx.room3.*`) is the single local
  database.** The rename is total — group, package, plugin id, and extension
  block all changed, so nothing copied from an Android-era sample or a 2.x
  codebase compiles.
- **Role split.** Relational data and queries go to Room; key-value and typed
  settings go to DataStore; large lists go to Paging. `WHERE`, `JOIN`, or more
  than roughly a hundred entries means Room, not DataStore — every DataStore
  `edit` rewrites the whole file.
- **One instance per storage file.** One `RoomDatabase` per database file, one
  `DataStore` per preferences file, both DI singletons.
- **Storage types stop at the data layer.** `@Entity`, `@DatabaseView`, an
  `@Embedded`/`@Relation` holder, a `@ColumnInfo` projection, and a raw
  `Preferences` are all data-layer types. The repository maps to domain models —
  `PagingData` included, via `pagingData.map { it.toDomain() }`. This mirrors the
  DTO rule in `compose-networking`.
- **Room dispatches its own queries.** Its query coroutine context defaults to
  the platform IO dispatcher, so a DAO call is never wrapped in
  `withContext(ioDispatcher)`.
- **`PagingData` never travels through state.** It is its own `Flow` on the state
  holder, beside `StateFlow<State>`, never a property of the state class.
- **Every version pin carries a `// verify latest` comment** naming the
  `maven-metadata.xml` URL checked, per `compose-dependencies`' HARD-GATE.

## Artifact Coordinates (verified 2026-08-21, Room re-verified 2026-09-01)

| Coordinate | Version | Notes |
|---|---|---|
| `androidx.room3:room3-runtime` | 3.0.2 | stable 2026-08-26. Targets: androidJvm, jvm, js, wasmJs, iosArm64, iosSimulatorArm64, linuxX64, linuxArm64, macosArm64, tvosArm64, tvosSimulatorArm64, watchosArm32/Arm64/DeviceArm64/SimulatorArm64. **No `iosX64`, `macosX64`, `mingwX64`, `tvosX64`, `watchosX64`.** |
| `androidx.room3:room3-compiler` | 3.0.2 | KSP only; KAPT and Java annotation processing are gone |
| `androidx.room3:room3-paging` | 3.0.2 | required for a `PagingSource`-returning DAO function |
| `androidx.room3:room3-testing` | 3.0.2 | `MigrationTestHelper` |
| `androidx.room3:room3-migration` | 3.0.2 | schema parsing for migration tooling |
| `androidx.room3:room3-sqlite-wrapper` | 3.0.2 | 2.x compatibility bridge, `room2-to-room3.md` only |
| Gradle plugin `androidx.room3` | 3.0.2 | extension block is **`room3 { schemaDirectory(...) }`** |
| `androidx.sqlite:sqlite-bundled` | 2.7.0 | android, jvm, native — **no js/wasm** |
| `androidx.sqlite:sqlite-web` | 2.7.0 | js and wasm only; `WebWorkerSQLiteDriver` over OPFS |
| `androidx.datastore:datastore-preferences-core` | 1.2.1 | commonMain artifact; publishes wasmJs, not plain js |
| `androidx.datastore:datastore-core` | 1.2.1 | commonMain artifact for typed DataStore |
| `androidx.paging:paging-common` | 3.5.1 | stable 2026-08-12 |
| `androidx.paging:paging-compose` | 3.5.1 | publishes a **`desktop`** variant, not `jvm` |
| `androidx.paging:paging-testing` | 3.5.1 | `TestPager`, `asSnapshot` |

Room, DataStore, Paging and SQLite are Google KMP artifacts with no JetBrains
mirror (`repo1.maven.org/maven2/org/jetbrains/androidx/` publishes only core,
graphics, lifecycle, navigation, navigation3, navigationevent, performance,
savedstate, window). Their versions come from `maven-metadata.xml`, which
`compose-dependencies`' HARD-GATE names as a valid source — this is not an
exception to that gate, it is the second half of it.

`paging-compose:3.5.1` pulls `androidx.compose.runtime:runtime:1.9.0`
transitively. That sits below the CMP anchor, so Gradle resolves to the anchor
and it is benign — but it is a Jetpack Compose coordinate entering the graph from
a Google KMP artifact, which is exactly the scenario `compose-dependencies`'
`conflicts.md` describes. One sentence in `paging-core.md` says so.

## Repository Structure

```
skills/compose-persistence/
├── SKILL.md
└── references/
    ├── room-setup.md
    ├── schema-dao.md
    ├── migrations.md
    ├── room2-to-room3.md
    ├── datastore.md
    ├── paging-core.md
    ├── paging-ui.md
    ├── paging-offline.md
    ├── offline-first.md
    └── testing.md
```

Ten references, above the 4–7 the shipped skills carry, because this skill covers
three libraries. `start-default-session`'s "Shipped skills carry 4–7" sentence is
updated to 4–10 in the same plan; leaving it would hand the next author a false
size norm.

`offline-first.md` is deliberately *not* named `data-layer.md`.
`compose-networking` already ships a `references/data-layer.md`; links are
skill-relative so nothing would break, but two identically named files in one
repo confuse every future grep.

## Activation

```yaml
---
name: compose-persistence
description: Use when adding or changing local storage in a Compose Multiplatform app — a Room 3 database, DAOs and migrations, DataStore settings, Paging 3 lists, or an offline-first repository backed by a local database.
---
```

H1: `# Compose Multiplatform Persistence`

## SKILL.md Shape (Strong Enforcement)

### HARD-GATE — six items

1. Every DAO function compiled for a non-Android target is `suspend`, returns
   `Flow`, or returns a type registered with `@DaoReturnTypeConverters` —
   non-abstract `@Transaction` methods included. Anything else fails the build:
   *"Only suspend functions are allowed in DAOs declared in source sets targeting
   non-Android platforms."* A DAO in `androidMain` is exempt; a DAO in
   `commonMain` is not, even in a project that happens to have only an Android
   target today.
2. Every `RoomDatabase.Builder` ends in `.setDriver(...)` — every platform,
   Android and in-memory test databases included; omitting it throws *"Cannot
   create a RoomDatabase without providing a SQLiteDriver via setDriver()."* And
   every `@Database` in `commonMain` carries `@ConstructedBy(...)` with a matching
   `expect object : RoomDatabaseConstructor<T>`.
3. ONE instance per storage file, held as a DI singleton — one `RoomDatabase` per
   database file, one `DataStore` per preferences file. A second `DataStore`
   constructs cleanly and throws `IllegalStateException` on the first read **or**
   write; a second `RoomDatabase` throws nothing and silently stops invalidating
   the other instance's `Flow`s.
4. Every `@Database(version = N)` bump ships a `Migration` or an
   `@AutoMigration`. Without one, every existing install throws on upgrade.
   `fallbackToDestructiveMigration()` silences that by deleting the user's data —
   it is a cache-eviction strategy, not a migration strategy, acceptable only on a
   database whose entire contents are re-fetchable and only where a comment says
   so.
5. NEVER let a storage type escape the data layer: `@Entity`, `@DatabaseView`, an
   `@Embedded`/`@Relation` holder, a `@ColumnInfo` projection class, or a raw
   `Preferences`. Project and shape freely inside the DAO — a projection class is
   a data-layer type — then map to a domain model in the repository,
   `PagingData` included.
6. `PagingData`, and the `Flow` that carries it, never lives in the state class.
   Expose it as its own property on the state holder, `cachedIn(viewModelScope)`,
   beside `StateFlow<State>`. Routed through state it is replayed to a second
   collector and throws *"Attempt to collect twice from pageEventFlow"*, or at
   best resets scroll on any unrelated state change.

Six matches the current shipped maximum (`compose-navigation`). The
`paging-runtime` ban was considered as a seventh and demoted: it fails at Gradle
sync with a variant-resolution error, so it can neither ship nor lose data.

### Checklist

Restores the spine five of the six shipped skills use, with step 1 carrying this
domain's own opener:

1. Read the existing persistence code — Room 2 or 3? which driver, built where?
   where is the `DataStore` constructed? — and confirm the target set, web first,
   because a JS/Wasm target forks both the driver and DataStore's availability.
2. Identify which concern this change touches: schema, migration, settings,
   paging, or the repository boundary.
3. Apply the Core Rules for that concern.
4. Load the reference the rule points at.
5. Check the result against the Red Flags table.
6. Verify: the build resolves for every declared target, and no storage type
   appears in a signature above the data layer.

### Core Rules

At most nine `###` sections, against a shipped range of 4–8. Every one of the ten
references is named by at least one pointer — an invariant every shipped skill
holds, and one the first draft of this design broke for `paging-offline.md` and
`testing.md`. Pointers use the repo format, `→ <what you get>:
[references/x.md](references/x.md)`.

1. **Wire Room 3 before writing a DAO.** The rename is total; KSP is added per
   target; the driver is chosen per source set. → `room-setup.md`
2. **Model the schema, then query it.** Index every column in `WHERE`,
   `ORDER BY`, and `JOIN ON`; project instead of `SELECT *`; `@Transaction` on
   every `@Relation` query; `@Upsert` rather than `@Insert(onConflict = REPLACE)`
   where cascading children exist; TypeConverters for timestamps and enums, never
   for blobs or nested JSON; `useWriterConnection`/`useReaderConnection` for
   transactions, because `withTransaction` is Android-only. Room already
   dispatches its own queries — never wrap a DAO call. → `schema-dao.md`
3. **Evolve the schema deliberately.** Schema export, when `exportSchema = false`
   is legitimate, manual versus automatic migration. → `migrations.md`
4. **A project on Room 2.x moves by substitution, not by rewrite** — and a
   project on `iosX64`, `macosX64`, `tvosX64` or `watchosX64` cannot move at
   all. → `room2-to-room3.md`
5. **Settings live in DataStore, one instance per file.** `-core` artifacts in
   `commonMain`; the path ends in `.preferences_pb`; `.catch` plus a corruption
   handler on every read; usable web support is alpha-only. → `datastore.md`
6. **Build the paging stack in the data layer and map before it leaves.**
   `room3-paging` plus `@DaoReturnTypeConverters` for a DAO `PagingSource`; a new
   `PagingSource` from every factory invocation; `cachedIn` last. →
   `paging-core.md`
7. **Collect paging beside state, never through it.** `flatMapLatest` over
   combined parameters rather than `combine` over `PagingData`; `itemKey`;
   `LoadState` handling, and `loadState.source.refresh` when a mediator is
   present. → `paging-ui.md`
8. **Offline paging writes to Room and reads from Room.** `RemoteMediator` is
   experimental; remote keys are their own entity; writes go inside a connection
   transaction. → `paging-offline.md`
9. **Test against a real database and a real file, then wire the singletons.**
   Instance isolation, temp paths, `MigrationTestHelper`, `TestPager`. →
   `testing.md`, and the offline-first boundary itself → `offline-first.md`

### Red Flags — STOP

Nineteen rows, against a shipped maximum of twelve. Every row describes a crash,
a build failure, or silent data loss; the honest price of three libraries in one
skill. Rows that mirror a gate are written as the observable symptom — what a
reviewer spots in a diff — not as the rule, following `compose-networking`, whose
gate says "NEVER let a DTO escape the data layer" and whose Red Flags row reads
"DTO used in UI state or a domain signature".

| Smell | Fix |
|---|---|
| `import androidx.room.*`, or a `room { }` block, beside `androidx.room3:` artifacts | Room 3 renamed all of it — package `androidx.room3.*`, plugin id `androidx.room3`, extension `room3 { schemaDirectory(...) }`. The official KMP docs page still renders `room { }` |
| `.build()` on a `RoomDatabase.Builder` with no `.setDriver(...)` | Every platform, Android and in-memory test databases included |
| `withContext(Dispatchers.IO) { dao.… }` | Delete the wrapper — Room already dispatches queries; in `commonMain` with a JS/Wasm target, naming `Dispatchers.IO` also fails to compile |
| `@Insert(onConflict = REPLACE)` on a table with `ON DELETE CASCADE` children | `@Upsert` — REPLACE deletes then re-inserts, cascading the children away silently |
| Two `RoomDatabase` or two `DataStore` instances over one file | DI singleton. DataStore throws on first read or write; Room throws nothing and stops invalidating |
| `@Database(version = )` bumped with no `Migration` or `@AutoMigration` | Every existing install throws on upgrade; destructive fallback does not fix that, it deletes the data |
| `@Relation`/`@Embedded` query without `@Transaction` | Room issues several queries and only warns; the snapshot tears |
| `@Entity`, `@DatabaseView`, an `@Embedded` holder, a `@ColumnInfo` projection, or a raw `Preferences` in a ViewModel or state signature | Map to a domain model in the repository — projections are data-layer types too |
| `db.withTransaction { }`, `System.currentTimeMillis()`, `TimeUnit`, or `HttpException` in a `commonMain` `RemoteMediator` | All JVM/Android-only — connection-level transactions, a multiplatform clock and `Duration`, and the `NetworkResult` shape from the compose-networking skill |
| A DataStore file path not ending in `.preferences_pb` | Preferences DataStore rejects any other extension |
| `InputStream`, `OutputStream`, or `java.io.File` in a `commonMain` serializer | JVM-only — typed DataStore in common code goes through okio |
| `dataStore.data` collected with no `.catch` and no corruption handler | An unreadable file throws straight into the collector |
| `androidx.datastore:datastore-preferences` or `:datastore` in `commonMain` | Depend on `-preferences-core` / `-core` instead — the plain artifacts default to Android's `File`-backed storage path and publish no wasmJs variant |
| `androidx.paging:paging-runtime` (or `-guava`/`-rxjava*`) in `commonMain` | Android AAR, no KMP publication — `paging-common` + `paging-compose` + `paging-testing` |
| `paging-compose` unresolved on the JVM target | It publishes a `desktop` variant, not `jvm` |
| `Flow<PagingData<SomeEntity>>` in a ViewModel signature | `pagingData.map { it.toDomain() }` at the repository, before `cachedIn` |
| `PagingData`, or its `Flow`, as a property of the state class | Its own property on the state holder; a replayed `PagingData` throws on the second collector |
| A pager flow with no `cachedIn(viewModelScope)`, or `.map`/`.filter` after it | `cachedIn` last — it caches only what precedes it, so a later transformation re-runs on every collection |
| A `pagingSourceFactory` returning a cached instance, or `combine(...)` over `Flow<PagingData>` | A new `PagingSource` per invocation; combine the parameters, then `flatMapLatest` |

Rows deliberately left to the reference files, as real but owned elsewhere or
purely UX: `SELECT *`, missing indexes, blobs through a TypeConverter,
`runBlocking` on the main thread, preferences read inside a composable,
`java.io.tmpdir` on desktop, a missing `itemKey`, `refresh()` in a composable
body, a generic `catch` in `PagingSource.load`, absent `LoadState` handling, and
`loadState.source.refresh` versus `loadState.refresh`.

The upstream `allowMainThreadQueries()` row is deleted. Gate 1 already forbids
any blocking DAO function in a source set targeting a non-Android platform, so in
a CMP skill there is no blocking DAO function for it to permit; its stated
symptom ("ANRs") is Android-first vocabulary.

## Reference Content

### `room-setup.md`

Gradle wiring: the `androidx.room3` plugin, the `room3 { schemaDirectory(...) }`
extension, KSP added for every declared target, and why `room.schemaLocation` as
an explicit KSP argument is now an error when the plugin is applied. The
coordinate table above, each pin commented. The driver matrix — `sqlite-bundled`
for android/jvm/native, `sqlite-web` for js/wasm — folded together with the Room 3
target coverage, since both answer the same question: what this source set can
have. `@Database` with `@ConstructedBy`, the `expect object :
RoomDatabaseConstructor<T>` and its `@Suppress("KotlinNoActualForExpect")`, and
per-source-set builders. The `RoomDatabase` Koin singleton beside the builder
that creates it.

### `schema-dao.md`

`@Entity`, primary and composite keys, `@ColumnInfo`, indices, `@ForeignKey` with
`ON DELETE CASCADE`, `@Embedded`/`@Relation` and junction tables, TypeConverters
scoped to timestamps and enums. DAO patterns: `@Query`, `@Upsert`, `@Delete`,
`@Transaction`, projection classes, `Flow` versus `suspend` returns, bind
parameters. Connection-level transactions — `useWriterConnection` with an
immediate transaction for writes, `useReaderConnection` with a deferred
transaction for consistent reads — and `withTransaction` named as Android-only.
Query performance: index what you filter and sort on, project instead of
`SELECT *`, avoid N+1 by letting `@Relation` do the join. One paragraph stating
that Room is the exception to `compose-async`'s main-safe rule, and why.

### `migrations.md`

Manual `Migration` against the driver's connection API, `@AutoMigration` with
`@DeleteColumn`/`@RenameTable`/`@DeleteTable`, the schema export directory and
the cases where `exportSchema = false` is the Room-sanctioned answer, and
`MigrationTestHelper` — which lives here, not in `testing.md`, so it has exactly
one home.

### `room2-to-room3.md`

The port as a substitution table: group `androidx.room` → `androidx.room3`,
artifacts `room-*` → `room3-*`, package `androidx.room.*` → `androidx.room3.*`,
plugin id and extension block, KAPT/Java annotation processing → KSP,
`SupportSQLiteDatabase` → `SQLiteDriver`, and the `room3-sqlite-wrapper` bridge
for a staged move. Blocking DAO functions must go. The dropped-target warning,
stated as a blocker rather than a footnote. Framed as "how to move" — Room 2.8.4
is current and supported.

### `datastore.md`

Choosing between Preferences and typed, and the rule that sends a reader to Room
instead: `WHERE`, `JOIN`, or more than roughly a hundred entries. Creating the
instance in `commonMain` over okio, with the path supplied by `expect`/`actual`
and ending in `.preferences_pb`. The per-platform path table (Android `filesDir`,
iOS documents directory, a desktop app-data directory, and no filesystem on web).
Reading as a `Flow` with `.catch` and a `ReplaceFileCorruptionHandler`, writing
through `edit`. The typed serializer re-derived on okio, with the immutability
requirement on `T`. Mapping `Preferences` to a domain type at the boundary. The
web gap, stated plainly: usable DataStore on web is alpha-only, so a web target
needs a settings interface behind `expect`/`actual`. The `DataStore` Koin
singleton. An Android-only section, quarantined and labelled, for the
`SharedPreferences` migration and the `Context.preferencesDataStore` delegate.

### `paging-core.md`

Coordinates, including the `desktop`-not-`jvm` variant and the transitive Compose
runtime note. A hand-written `PagingSource` with a key type, error handling that
rethrows cancellation, and a factory that returns a fresh instance every call. A
Room-backed `PagingSource`: `room3-paging` plus
`@DaoReturnTypeConverters(PagingSourceDaoReturnTypeConverter::class)`, and why
Room-backed sources invalidate themselves while hand-written ones need
`invalidate()` after a mutation. `Pager` and `PagingConfig`. The repository
mapping — `pager.flow.map { it.map(ItemEntity::toDomain) }` — as the centrepiece,
because it is the only way to honour gate 5 under Paging.

### `paging-ui.md`

The state holder exposing two properties: `StateFlow<State>` and
`Flow<PagingData<Item>>` with `cachedIn(viewModelScope)`. The route collecting
both. `collectAsLazyPagingItems()`, `itemKey` and `itemContentType`, `LoadState` for
refresh/append/prepend and the mediator-aware `loadState.source.refresh`.
Filter and search: combine the parameters, `distinctUntilChanged`,
`flatMapLatest` into a new `Pager`, `cachedIn` after. `insertSeparators` and the
rule that every transformation precedes `cachedIn`.

### `paging-offline.md`

`RemoteMediator` with its `@ExperimentalPagingApi` opt-in stated up front.
`initialize()` and the launch/skip decision. `load()` across REFRESH, PREPEND and
APPEND. A `RemoteKeys` entity and its DAO. Writing inside a connection
transaction. Deriving `endOfPaginationReached`. Wiring the `Pager`. Mapping a
network failure to `MediatorResult.Error`. This file owns mechanics only; the
single-source-of-truth rationale lives in `offline-first.md` and is not restated.

### `offline-first.md`

The repository that joins the two halves: Room as the single source of truth, the
network as an updater. The three-layer mapping, DTO → Entity → Domain, and where
each mapper lives. Exposing `Flow<Domain>` from the DAO. A `suspend refresh()`
whose result the caller can act on. `lastSyncedAt` in DataStore deciding whether
`refresh()` is called at all. The module shape that `compose-architecture`
already documents — `core:data` depending on `core:network`, `core:database`,
`core:datastore` — rather than a rival layout. The network side is not re-printed;
`compose-networking` ships the same repository from its own end.

### `testing.md`

A real Room database per test with an explicit driver and an isolated file or
in-memory instance. A `DataStore` per test over a unique temp path, and why
sharing one path across tests reproduces the duplicate-instance failure.
`paging-testing`'s `TestPager` and `asSnapshot`, and a `PagingSource` unit test.
Turbine used in examples but not re-taught, and `runTest` not re-explained. The
Koin singletons are defined beside their constructs, so this file covers only
what a real database and a real file add.

## Content Approach

Adapt, verify, and correct — never copy. The upstream persistence material is
Room 2.x throughout and contains a dense cluster of code that does not compile in
`commonMain`; the plan must say *"adapt from the source, verify each API against
the official docs, correct what is wrong"* and must never say *verbatim* for
anything but tables and prose.

**Strip every upstream cross-link.** The five source files carry fifteen in-repo
`.md` links — `paging.md`, `paging-offline.md`, `testing.md`,
`paging-mvi-testing.md`, `architecture.md`, `room-database.md`, `koin.md`,
`hilt.md`. Every one fails `check_links`, and two of them —
`](testing.md)` and `](paging-offline.md)` — would silently resolve to this
skill's own files while still meaning the upstream ones. Cross-skill references
become prose, in the three-part voice the shipped skills use: name the concern,
say which skill covers it, state what this file keeps.

## Facts To Verify Before Writing

Each of these is a known unknown. A task that needs one verifies it against
official documentation first and does not write it from memory.

- The multi-target KSP wiring block (`add("kspAndroid", ...)`, `kspIosArm64`,
  `kspWasmJs`, …). The single most common Room-KMP setup failure.
- The connection-transaction call shape: the upstream writes
  `database.useWriterConnection { it.immediateTransaction { } }`, the current
  reference form is an implicit receiver. Exactly one compiles.
- Which `IOException` DataStore surfaces on KMP. The repo's standing correction
  says `kotlinx.io.IOException` for shared code, but DataStore's KMP storage is
  okio-based, which points at `okio.IOException`. Do not guess.
- Whether `allowMainThreadQueries()` exists at all on Room 3's KMP builder. (Reviewed answer: it does not — Android actual only. Settled; no task needs to re-verify.)
- Whether `MigrationTestHelper` and `paging-testing` are usable from `commonTest`
  on every target this skill claims.
- Whether the `.preferences_pb` extension is enforced or conventional. (Reviewed answer: enforced, thrown lazily on first access.)
- Whether `@Fts4` is usable from `commonMain` under Room 3 — if not, say so once;
  if yes, one short subsection in `schema-dao.md`.

## Cross-Skill Edits Required

These ship in this plan, not a follow-up. Without the first three,
`check_skill.py --all` fails; without the rest, the repo contradicts itself the
day this merges.

- `README.md:18` — add the `compose-persistence` row. The check matches the
  literal `](skills/compose-persistence/SKILL.md)`, so no `./` prefix.
- `README.md:22` — remove `persistence` from the Roadmap sentence.
- `.claude/skills/start-default-session/SKILL.md:87` — the Persistence row becomes
  `` `compose-persistence` `` **with the ✅**; the check reads nothing else.
- `.claude/skills/start-default-session/SKILL.md:73` — 18 consumed / 20 remaining
  becomes 23 consumed / 15 remaining. Excluded stays 2; 23 + 2 + 15 = 40.
- `.claude/skills/start-default-session/SKILL.md:97` — "Shipped skills carry 4–7"
  becomes 4–10.
- `skills/compose-networking/references/data-layer.md:125` — "belongs to a future
  persistence skill" becomes a pointer to the real skill. This is the one "future
  skill" deferral in the repo and `start-default-session`'s gap grep looks for
  exactly that phrasing.
- `skills/compose-async/references/dispatchers-scopes.md` — a two-sentence carve-out
  after the Main-Safe Rule saying a library that owns its own dispatching needs no
  wrapper, and naming Room. Without it two shipped skills give opposite
  instructions for the same line of code.
- `skills/compose-networking/references/auth-realtime.md:102` — drop the
  approving mention of encrypted `SharedPreferences`; it is the only one left in
  the repo and it contradicts this skill's stance.
- `skills/compose-dependencies/references/coordinates.md:214` — replace the
  `androidx.room:room-runtime 2.8.4` row with `androidx.room3:room3-runtime 3.0.2`
  and its actual target list. Keeping both would leave the repo's worked example of
  correct classification pointing at the group this skill bans.
- `skills/compose-dependencies/references/coordinates.md:216` — bump
  `paging-common` 3.5.0 → 3.5.1.
- `coordinates.md:215` and `:217` — **no edit.** DataStore 1.2.1 and
  `androidx.sqlite:sqlite` 2.7.0 are both current, and `room3-runtime:3.0.2`
  requires `androidx.sqlite:2.7.0` exactly.
- `coordinates.md` — a short addition noting two limits of its documented grep,
  which matches only `org.jetbrains.kotlin.native.target`: it cannot see JS or
  Wasm variants, and an absent target is as load-bearing as a present one, since
  Room 3 dropping `iosX64` and friends is what makes SQLDelight the alternative
  rather than the upgrade being mechanical. The two `room-runtime/2.8.4` example
  URLs move to their room3 equivalents, and the single-date claim over the table
  is reconciled with whatever rows are re-verified.
- `CLAUDE.md` — add the `compose-persistence` stance row.
- `tests/test_check_skill.py:201` — the docstring says "six merged skills"; it
  becomes seven. Its negative fixture is also named `compose-persistence`, which
  is about to be a real skill; rename it in the same commit.

## CLAUDE.md Additions — Corrections to the Upstream Source

Three entries. The upstream's *coordinates* are deliberately not among them: the
source pins nothing (it writes `room = "<latest>"`), and `androidx.room:room-runtime`
is a real, current, KMP-capable artifact. Choosing `androidx.room3` is a stance and
belongs in the stance table. The corrections list only carries shipped defects.

1. **`setQueryCoroutineContext(Dispatchers.IO)` breaks a Room build that reaches
   JS or Wasm.** `room3-runtime` publishes `js` and `wasmJs`, so the `commonMain`
   builder is compiled for targets where `Dispatchers.IO` does not exist — the
   general `Dispatchers.IO` correction, in the one API the source hardcodes it
   in. Corollary: a repository must not wrap a DAO call in
   `withContext(ioDispatcher)`, because Room already dispatches its own queries
   and the wrapper reintroduces the same non-portable dispatcher.
2. **A typed `DataStore<T>` serializer in `commonMain` is okio-based, not
   `java.io`.** The source's serializer takes `InputStream`/`OutputStream` and
   produces its file with `File(context.filesDir, …)` — three JVM-only types, and
   a `context` not in scope, inside a section presented as multiplatform.
   Re-derive from the official KMP guide rather than porting the JVM shape.
3. **The upstream Paging files do not compile in `commonMain`.** The
   `RemoteMediator` reaches for `java.util.concurrent.TimeUnit` and
   `System.currentTimeMillis()` — twice in `load`/`initialize`, and again as a
   remote-key property default that is easy to miss — wraps its writes in
   Android-only `withTransaction`, which the source's own Room file already calls
   unavailable in KMP, and catches Retrofit's `HttpException`, a type this
   library has no import for. The plain `PagingSource` catches `HttpException`
   too, and the testing file constructs a bare `IOException`.

## Acceptance Checks

Structure by script, content by grep, per `CLAUDE.md`.

```bash
python3 scripts/check_skill.py compose-persistence   # per task
python3 scripts/check_skill.py --all                 # final task only
```

`--all` runs the README and Coverage checks for every skill, so it fails from the
moment `SKILL.md` exists until the housekeeping edits land. Early tasks run the
single-skill form; the final task runs `--all`.

Content greps, per file, with expected counts:

```bash
head -1 skills/compose-persistence/SKILL.md          # exact H1
grep -c 'HARD-GATE' skills/compose-persistence/SKILL.md            # 2 (open + close)
grep -c '## Checklist' skills/compose-persistence/SKILL.md         # 1
grep -c '## Core Rules' skills/compose-persistence/SKILL.md        # 1
grep -c '## Red Flags — STOP' skills/compose-persistence/SKILL.md  # 1, em dash U+2014
grep -c 'Quick Routing' skills/compose-persistence/SKILL.md        # 0
grep -ric hilt skills/compose-persistence/                         # 0
grep -rc 'HttpException' skills/compose-persistence/               # <=1, and only in a "never" context
grep -ric allowMainThreadQueries skills/compose-persistence/       # 0
grep -cF 'androidx.room:' <each reference except room2-to-room3>   # 0
grep -cF 'androidx.room:' .../room2-to-room3.md                    # >=2
grep -cF 'androidx.room3:' .../room-setup.md                       # >=2
grep -cF 'androidx.sqlite:' .../room-setup.md                      # >=1
grep -c 'ConstructedBy' .../room-setup.md                          # >=1
grep -rc 'paging-runtime' skills/compose-persistence/              # 2 — the gate and the Red Flags row, 0 in any dependency block
grep -ic sqldelight skills/compose-persistence/SKILL.md            # >=1
grep -ric sqldelight skills/compose-persistence/references/        # 0
grep -rnE 'TBD|TODO|FIXME|similar to the above' skills/compose-persistence/   # 0
```

Two notes on the greps themselves. `-F` matters for `androidx.room:` — the
unescaped `.` is a regex wildcard that also matches `androidx_room:`. And the
placeholder grep must **not** carry `-i`: the repo's own suggested form does, and
it false-positives on the mandatory "Create a todo for each item" checklist line
in every shipped skill.

Positive assertions matter as much as bans. A ban alone passes an empty file,
which is why `androidx.room3:`, `androidx.sqlite:` and `ConstructedBy` are
asserted present rather than only their opposites asserted absent.

Every dependency block carries a `// verify latest` comment naming the
`maven-metadata.xml` URL checked, per `compose-dependencies`' HARD-GATE. That is
a per-task acceptance check wherever a version appears.

Link resolution is left to `check_skill.py` rather than a hand-rolled grep; with
ten references an alternate-list grep goes stale on the first addition.

## Execution

Branch `compose-persistence-skill`, one task per file, each ending in acceptance
checks and a commit. Authoring order, chosen so that no task renames what an
earlier task fixed:

1. `room-setup.md` — everything downstream names `AppDatabase`, the driver, the
   coordinates.
2. `schema-dao.md` — defines `ItemEntity`, `ItemDao`, and the transaction API
   that five later files reuse.
3. `datastore.md` — independent of Room, but establishes the `expect`/`actual`
   path pattern and the `IOException` decision.
4. `migrations.md` — needs only the `@Database` and schema.
5. `room2-to-room3.md` — the delta from task 1's coordinate table.
6. `paging-core.md` — needs the DAO for the `PagingSource` return type.
7. `paging-ui.md` — consumes task 6's flow; nothing consumes it.
8. `offline-first.md` — owns the concepts task 9 defers to.
9. `paging-offline.md` — most dependent file in the set.
10. `testing.md` — its fixtures must match final names.
11. `SKILL.md` — written last; Core Rules must point at files that exist and the
    Red Flags table is assembled after the anti-patterns are distributed.
12. Housekeeping and cross-skill edits, then `check_skill.py --all`.

Then push, `gh pr create`, `gh pr merge --merge --delete-branch`.

Route: `superpowers:subagent-driven-development`, the accuracy-critical route —
a fresh implementer per task plus a reviewer after each and a whole-branch final
review. The source material's defect density makes this the wrong plan to run
single-agent.

## Out of Scope

- **A separate `compose-paging` skill.** Two reviewers argued for splitting
  Paging out on scale grounds — three libraries, ten references, six gates,
  nineteen Red Flags rows, all above the shipped norms. The counter-argument won:
  a Room-backed `PagingSource` and a `RemoteMediator` writing to Room both cross
  the boundary, and the repo forbids cross-skill links, so a split would degrade
  those into prose pointers. Revisit if the skill proves hard to navigate.
- **SQLDelight, Realm, ObjectBox, Store.** Candidates for their own skills.
- **Encryption at rest** — SQLCipher, `datastore-tink`. A distinct concern.
- **Sync engines and conflict resolution.** `lastSyncedAt` staleness is in scope;
  CRDTs and merge strategies are not.
- **`CLAUDE.md`'s stance table is missing `compose-navigation` and
  `compose-dependencies` rows.** Pre-existing, not this plan's to fix, but it
  should be fixed by someone.
