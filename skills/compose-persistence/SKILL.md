---
name: compose-persistence
description: Use when adding or changing local storage in a Compose Multiplatform app — a Room 3 database, DAOs and migrations, DataStore settings, Paging 3 lists, or an offline-first repository backed by a local database.
---

# Compose Multiplatform Persistence

Relational data and queries go to Room 3; key-value and typed settings go to DataStore; large lists
go to Paging 3. A `WHERE` clause, a `JOIN`, or roughly a hundred entries or more means Room, not
DataStore — every DataStore `edit` rewrites the whole file, so a growing collection is a growing
write on every change.

Room 3 is the single local-database default. SQLDelight is the right call for only two projects,
neither this skill's subject: one targeting `iosX64`, `macosX64`, `mingwX64`, `tvosX64`, or
`watchosX64`, which Room 3 no longer publishes, and one needing a non-SQLite dialect.

<non-negotiables>
- Make every DAO function compiled for a non-Android target `suspend`, `Flow`-returning, or
  returning a type registered with `@DaoReturnTypeConverters` — non-abstract `@Transaction`
  methods included — because anything else fails the build: "Only suspend functions are allowed
  in DAOs declared in source sets targeting non-Android platforms." A DAO in `androidMain` is
  exempt; a DAO in `commonMain` is not, even in a project with only an Android target today.
- End every `RoomDatabase.Builder` in `.setDriver(...)` — every platform, in-memory test databases
  included — and annotate every `commonMain` `@Database` with `@ConstructedBy(...)`, because
  omitting the driver throws "Cannot create a RoomDatabase without providing a SQLiteDriver via
  setDriver()." and omitting the annotation fails the non-Android build.
- Hold one instance per storage file as a DI singleton — one `RoomDatabase` per database file, one
  `DataStore` per preferences file — because a second `DataStore` throws `IllegalStateException`
  on the first read or write, and a second `RoomDatabase` throws nothing and silently stops
  invalidating the other instance's `Flow`s.
- Ship a `Migration` or an `@AutoMigration` with every `@Database(version = N)` bump, because every
  existing install throws on upgrade otherwise. `fallbackToDestructiveMigration()` deletes the
  user's data and is acceptable only on a database whose entire contents are re-fetchable,
  declared with a comment.
- Keep every storage type inside the data layer — `@Entity`, `@DatabaseView`, an
  `@Embedded`/`@Relation` holder, a `@ColumnInfo` projection class, or a raw `Preferences` —
  because a layer typed on one must change with every schema change.
- Keep `PagingData`, and the `Flow` that carries it, out of the state class, because routed through
  state it is replayed to a second collector and throws "Attempt to collect twice from
  pageEventFlow."
</non-negotiables>

## Checklist

Create a todo for each item and complete them in order:

1. Read the existing persistence code — Room 2 or 3? which driver, built where? where is the
   `DataStore` constructed? — and confirm the target set, web first, because a JS/Wasm target
   forks both the driver and DataStore's availability.
2. Identify which concern the change touches: schema, migration, settings, paging, or the
   repository boundary.
3. Apply the Core Rules below.
4. Before writing or reviewing code from a rule, open the reference its pointer names.
5. Verify the build resolves for every declared target.
6. Check the work against the non-negotiables and the Red Flags table.

## Core Rules

### Wire Room 3 before writing a DAO
The rename is total — group, package, plugin id, and Gradle extension all became `room3` — so
nothing copied from an Android-era sample or a 2.x codebase compiles. Add KSP per declared target,
choose the driver per source set, and back `@ConstructedBy` with an `expect object`.
→ When adding Room 3 to a build, read [references/room-setup.md](references/room-setup.md) — coordinates, KSP wiring, the driver matrix, the constructor.

### Model the schema, then query it
Index every column named in `WHERE`, `ORDER BY`, and `JOIN ON`, and project instead of
`SELECT *`, because an unindexed filter, sort, or join scans the whole table.
→ When writing entities, DAOs, converters, or transactions, read [references/schema-dao.md](references/schema-dao.md) — DAO patterns, connection-level transactions — and [references/paging-core.md](references/paging-core.md) — the `@DaoReturnTypeConverters` a `PagingSource` DAO needs.

### Evolve the schema deliberately
Write a manual `Migration` against the driver's connection API, or use `@AutoMigration` with
`@DeleteColumn`/`@RenameTable`/`@DeleteTable` for the cases it covers. Decide schema export
deliberately, because `@AutoMigration` diffs exported schemas; `exportSchema = false` gives it up.
→ When bumping `@Database(version = N)`, read [references/migrations.md](references/migrations.md) — both migration kinds, export, destructive fallback.

### A project on Room 2.x moves by substitution, not by rewrite
Room 2.8.4 is current, supported, and already multiplatform, so moving is a coordinate and package
substitution. Check the target blocker first: `iosX64`, `macosX64`, `tvosX64`, or `watchosX64`
stays on 2.8.4; `mingwX64` has no Room at any version.
→ When moving a Room 2.x project, read [references/room2-to-room3.md](references/room2-to-room3.md) — substitutions and the target blocker.

### Settings live in DataStore over okio
Depend on `-preferences-core` or `-core` in `commonMain` and construct the instance over okio,
because the plain artifacts default to Android's `File` storage. Usable DataStore on web is
alpha-only, so a web target needs a settings interface behind `expect`/`actual`.
→ When storing settings, read [references/datastore.md](references/datastore.md) — coordinates, paths, typed DataStore, the corruption handler, the web gap, common mistakes.

### Build the paging stack in the data layer and map before it leaves
Build the `Pager` in the repository and map there —
`pager.flow.map { it.map(ItemEntity::toDomain) }` — and return a fresh `PagingSource` from every
factory call, because Paging recreates the source on every data change.
→ When producing paged data, read [references/paging-core.md](references/paging-core.md) — artifacts and the `desktop` variant, `PagingSource` by hand or from a DAO, common mistakes.

### Collect paging beside state
Expose `Flow<PagingData<Item>>` as its own property on the state holder with
`cachedIn(viewModelScope)` last, and collect it with `collectAsLazyPagingItems()`, because
`cachedIn` caches only what precedes it.
→ When showing or filtering a paged list, read [references/paging-ui.md](references/paging-ui.md) — the two-flow shape, `itemKey`, `LoadState`, `flatMapLatest` search, common mistakes.

### Offline paging writes to Room and reads from Room
Opt in to `@ExperimentalPagingApi` on the `RemoteMediator` and its `Pager` call. Give remote keys
their own entity and DAO, and write each page in a connection transaction
(`useWriterConnection`), because `withTransaction` is Android-only.
→ When paging from the network into Room, read [references/paging-offline.md](references/paging-offline.md) — remote keys, load types, `endOfPaginationReached`.

### The database is the source of truth, the network is an updater
The UI observes `dao.observeAll()` and nothing else; a `suspend refresh()` writes DTOs mapped to
entities into the tables the UI already collects, so a failed refresh leaves the last-known-good
rows in place.
→ When building a repository over Room and the network, read [references/offline-first.md](references/offline-first.md) — DTO → Entity → Domain mapping, `lastSyncedAt` staleness, module shape.

### Test against a real database and a real file, then wire the singletons
Build a real `AppDatabase` per test — in-memory or an isolated temp path — and a real `DataStore`
over a unique temp path per test, because a fake proves only that calling code compiles, nothing
about the query, the index, or the file format.
→ When testing persistence code, read [references/testing.md](references/testing.md) — database, DataStore, and paging fixtures (`TestPager`, `asSnapshot`).

## Red Flags

| Smell | Do instead | Why |
|---|---|---|
| `import androidx.room.*`, or a `room { }` block, beside `androidx.room3:` artifacts | Package `androidx.room3.*`, plugin id `androidx.room3`, extension `room3 { schemaDirectory(...) }` | Room 3 renamed all of it; the official KMP docs page still renders `room { }`. |
| `.build()` on a `RoomDatabase.Builder` with no `.setDriver(...)` | End the builder in `.setDriver(...)` | Non-negotiable 2. |
| `withContext(Dispatchers.IO) { dao.… }` | Delete the wrapper | Room already dispatches queries; in `commonMain` with a JS/Wasm target, naming `Dispatchers.IO` also fails to compile. |
| `@Insert(onConflict = REPLACE)` on a table with `ON DELETE CASCADE` children | `@Upsert` | `REPLACE` deletes then re-inserts, cascading the children away silently. |
| Two `RoomDatabase` or two `DataStore` instances over one file | One DI singleton per file | Non-negotiable 3. |
| `@Database(version = )` bumped with no `Migration` or `@AutoMigration` | Ship the migration with the bump | Non-negotiable 4. |
| `@Relation`/`@Embedded` query without `@Transaction` | Add `@Transaction` | Room issues several queries and only warns; the snapshot tears. |
| A storage type (entity, view, holder, projection, `Preferences`) in a ViewModel or state signature | Map to a domain model in the repository | Non-negotiable 5. |
| `Flow<PagingData<SomeEntity>>` in a ViewModel signature | `pagingData.map { it.toDomain() }` at the repository, before `cachedIn` | Non-negotiable 5. |
| `PagingData`, or its `Flow`, as a property of the state class | Its own property on the state holder | Non-negotiable 6. |
