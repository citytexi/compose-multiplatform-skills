# compose-persistence Skill Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Author the seventh skill of the Compose Multiplatform skills library — `compose-persistence` — covering Room 3, DataStore, and Paging 3, plus the offline-first repository that `compose-networking` deferred to it.

**Architecture:** One skill folder `skills/compose-persistence/` with a strong-enforcement `SKILL.md` router plus ten topic references. Content is adapted from five Meet-Miyani sources (`room-database.md`, `datastore.md`, `paging.md`, `paging-offline.md`, `paging-mvi-testing.md`), all of which are Room 2.x-era and carry a dense cluster of code that does not compile in `commonMain`. Room 3 (`androidx.room3`) is the committed default; SQLDelight is named once, in the router intro, as the alternative for the targets Room 3 dropped.

**Tech Stack:** Markdown only. Kotlin, Gradle and TOML appear in fenced code blocks. Verification is structural (`scripts/check_skill.py`) plus per-file content greps — no code tests.

**Spec:** `docs/superpowers/specs/2026-08-21-compose-persistence-skill-design.md`

## Global Constraints

- Skill folder: `skills/compose-persistence/`. References: `skills/compose-persistence/references/`.
- Exactly ten references: `room-setup.md`, `schema-dao.md`, `migrations.md`, `room2-to-room3.md`, `datastore.md`, `paging-core.md`, `paging-ui.md`, `paging-offline.md`, `offline-first.md`, `testing.md`.
- `name` frontmatter equals the folder name: `compose-persistence`. `description` starts with `Use when`.
- SKILL.md strong enforcement: `<HARD-GATE>`, `## Checklist`, `## Core Rules` with inline `→ <what you get>: [references/x.md](references/x.md)` pointers, `## Red Flags — STOP`. **No Quick Routing table.** The em dash in `## Red Flags — STOP` is U+2014; `check_skill.py` matches the literal string.
- **No Hilt.** Zero occurrences of `hilt` (case-insensitive) anywhere in the skill. The upstream `datastore.md` carries two — a `@Provides @Singleton` snippet and a `](hilt.md)` link. Strip both.
- **No Retrofit types.** `HttpException` is Retrofit's. The upstream Paging files name it three times. Exactly two occurrences survive in this skill and both are prose: one Red Flags row in `SKILL.md`, and one sentence in `paging-offline.md` naming what the source got wrong. It never appears in a `catch`.
- **No Android-only APIs presented as usable in `commonMain`:** `allowMainThreadQueries()`, `withTransaction`, `MultiProcessDataStoreFactory`, `paging-runtime`, `SharedPreferences`, `Context.preferencesDataStore`. The last two appear only inside a labelled Android-only section of `datastore.md`.
- **`androidx.room:` (the 2.x group) is zero in every file except `room2-to-room3.md`**, where it is the subject.
- **Strip every upstream cross-link.** The five sources carry fifteen in-repo `.md` links — `paging.md`, `paging-offline.md`, `testing.md`, `paging-mvi-testing.md`, `architecture.md`, `room-database.md`, `koin.md`, `hilt.md`. Every one fails `check_links`, and `](testing.md)` plus `](paging-offline.md)` would silently resolve to this skill's own files while still meaning the upstream ones.
- **All markdown `.md` links resolve inside this skill.** Cross-skill references are prose: "…is covered by the compose-di skill", never a link. External `https` links to `developer.android.com`, `kotlinlang.org`, `insert-koin.io` and `dl.google.com` are encouraged.
- **Every version pin carries a `// verify latest:` (Kotlin DSL) or `# verify latest:` (TOML) comment naming the `maven-metadata.xml` URL checked**, per `compose-dependencies`' HARD-GATE.
- No placeholders — no "TBD", no "TODO", no "similar to the above". Note `TODO` is case-sensitive in `check_skill.py`; a `// TODO` inside a Kotlin sample fails it.
- Target length per reference: 150–260 lines, except `room2-to-room3.md` at 120–220. The per-task `wc -l` gates, the Task 12 sweep and the Final Review all use this pair; no third range exists.

### Artifact coordinates (verified 2026-08-21 — re-verify and keep the comment)

| Coordinate | Version | Notes |
|---|---|---|
| `androidx.room3:room3-runtime` | `3.0.2` | stable 2026-08-26 |
| `androidx.room3:room3-compiler` | `3.0.2` | KSP only |
| `androidx.room3:room3-paging` | `3.0.2` | needed for a `PagingSource`-returning DAO function |
| `androidx.room3:room3-testing` | `3.0.2` | `MigrationTestHelper` |
| `androidx.room3:room3-migration` | `3.0.2` | schema parsing |
| `androidx.room3:room3-sqlite-wrapper` | `3.0.2` | 2.x bridge, `room2-to-room3.md` only |
| Gradle plugin id `androidx.room3` | `3.0.2` | extension block is **`room3 { schemaDirectory(...) }`**, not `room { }` |
| `androidx.sqlite:sqlite-bundled` | `2.7.0` | android, jvm, native — **no js/wasm** |
| `androidx.sqlite:sqlite-web` | `2.7.0` | js and wasm only |
| `androidx.datastore:datastore-preferences-core` | `1.2.1` | commonMain artifact |
| `androidx.datastore:datastore-core` | `1.2.1` | commonMain artifact, typed |
| `androidx.paging:paging-common` | `3.5.1` | stable 2026-08-12 |
| `androidx.paging:paging-compose` | `3.5.1` | publishes a **`desktop`** variant, not `jvm` |
| `androidx.paging:paging-testing` | `3.5.1` | `TestPager`, `asSnapshot` |

Room 3 publishes androidJvm, jvm, js, wasmJs, iosArm64, iosSimulatorArm64, linuxX64, linuxArm64, macosArm64, tvosArm64, tvosSimulatorArm64, watchosArm32/Arm64/DeviceArm64/SimulatorArm64. **It does not publish `iosX64`, `macosX64`, `mingwX64`, `tvosX64`, or `watchosX64`.** Room 2.8.4 publishes four of those five — it has never published `mingwX64` at any version. Verified 2026-09-01 from `room-runtime-2.8.4.module` and `room3-runtime-3.0.2.module`. That absence is what makes SQLDelight the alternative rather than the upgrade being mechanical.

### Facts to verify before writing (never write these from memory)

Each task that needs one of these opens with a verification step. Fetch the official page, confirm, then write. If the official page disagrees with this plan, the official page wins and the plan step says so.

1. **Multi-target KSP wiring** — the `dependencies { add("kspAndroid", …) }` block. Source: <https://developer.android.com/kotlin/multiplatform/room>.
2. **Connection transactions** — upstream writes `database.useWriterConnection { it.immediateTransaction { } }`; the current form uses an implicit receiver. Exactly one compiles.
3. **Which `IOException` DataStore surfaces on KMP** — the repo's standing correction says `kotlinx.io.IOException` for shared code, but DataStore's KMP storage is okio-based, which points at `okio.IOException`.
4. **`allowMainThreadQueries()` — settled, no task verifies it.** It does not exist on the shared builder; it is declared only on the Android actual. That is why the upstream Red Flags row about it is deleted rather than corrected, and why the string is banned from every file. Recorded here so nobody re-opens it.
5. **Whether `MigrationTestHelper` and `paging-testing` are usable from `commonTest`** on every target this skill claims.
6. **Whether the `.preferences_pb` extension is enforced or conventional.**
7. **Whether `@Fts4` works from `commonMain` under Room 3** — if not, say so in one line; if yes, one short subsection.
8. **The web driver's exact construction** — `sqlite-web`'s `WebWorkerSQLiteDriver` and what it needs (a worker script, OPFS).

### Shared example names — identical in every file

`Item`, `ItemStatus`, `ItemDao`'s `observeAll`/`replaceAll`, and `OfflineFirstItemRepository` are taken verbatim from `compose-networking/references/data-layer.md`; that file's `refresh()` calls `it.toEntity()` on an `ItemDto`, which is why the mapper below has that receiver. Matching these exactly is what makes the two skills read as one system. Verify each against that file before writing — a drift here does not fail any grep, it just produces two samples that cannot compile together.

```kotlin
// Domain — defined by the compose-networking skill's data-layer.md. Reproduced here
// unchanged, field for field, so samples from the two skills compose. Never annotated.
data class Item(val id: String, val name: String, val status: ItemStatus, val createdAt: Long)
enum class ItemStatus { ACTIVE, ARCHIVED }

// Storage — mirrors the domain shape so the mapper is one-to-one
@Entity(tableName = "items", indices = [Index("createdAt")])
data class ItemEntity(
    @PrimaryKey val id: String,
    val name: String,
    val status: ItemStatus,
    val createdAt: Long,
)

// Mappers — note the two receivers. There is NO `Item.toEntity()`: compose-networking's
// refresh() maps the network DTO straight to a row, and only the read path produces a
// domain model. Writing `Item.toEntity()` breaks the seam.
fun ItemEntity.toDomain(): Item
fun ItemDto.toEntity(): ItemEntity          // ItemDto belongs to the compose-networking skill

// Database
abstract class AppDatabase : RoomDatabase()

@Suppress("KotlinNoActualForExpect")
expect object AppDatabaseConstructor : RoomDatabaseConstructor<AppDatabase> {
    override fun initialize(): AppDatabase
}

// DAO — one interface. schema-dao.md writes it with the read/write functions and the
// class-level @DaoReturnTypeConverters annotation; paging-core.md ADDS pagingSource() to
// the same interface and must not print a rival declaration.
@Dao
@DaoReturnTypeConverters(PagingSourceDaoReturnTypeConverter::class)
interface ItemDao {
    fun observeAll(): Flow<List<ItemEntity>>
    suspend fun findById(id: String): ItemEntity?
    suspend fun upsertAll(items: List<ItemEntity>)
    suspend fun deleteAll()
    suspend fun replaceAll(items: List<ItemEntity>)
    fun pagingSource(): PagingSource<Int, ItemEntity>
}

// Paging offline
@Entity(tableName = "item_remote_keys")
data class ItemRemoteKeys(
    @PrimaryKey val itemId: String,
    val prevKey: Int?,
    val nextKey: Int?,
    val lastUpdated: Long,
)
interface ItemRemoteKeysDao

// DataStore
const val SETTINGS_FILE = "app_settings.preferences_pb"
expect fun settingsPath(): String
fun createSettingsStore(producePath: () -> String): DataStore<Preferences>
class SettingsRepository(private val dataStore: DataStore<Preferences>) {
    val lastSyncedAt: Flow<Long?>
    suspend fun setLastSyncedAt(epochMillis: Long)
}

// Repositories
class OfflineFirstItemRepository(private val api: ItemApi, private val dao: ItemDao)
class ItemPagingRepository(private val dao: ItemDao)                       // local-only paging
class OfflineFirstItemPagingRepository(                                    // paging + RemoteMediator
    private val api: ItemApi,
    private val database: AppDatabase,
)
enum class ItemFilter { ALL, ACTIVE, ARCHIVED }
```

`ItemApi`, `safeCall`, and `NetworkResult<T>` belong to the compose-networking skill. They are referenced by name in prose and used in code samples, but **never redefined here**.

## File Structure

- `skills/compose-persistence/SKILL.md` — router.
- `references/room-setup.md` — Gradle and KSP wiring, coordinates, the per-source-set driver, `@ConstructedBy`, the builder, the `RoomDatabase` singleton.
- `references/schema-dao.md` — entities, keys, indices, foreign keys, relations, TypeConverters, DAO patterns, connection transactions, query performance.
- `references/migrations.md` — manual and automatic migrations, schema export, `MigrationTestHelper`.
- `references/room2-to-room3.md` — the 2.x port as a substitution table, plus the dropped-target blocker.
- `references/datastore.md` — Preferences and typed DataStore over okio, platform paths, the singleton, the web gap, an Android-only migration section.
- `references/paging-core.md` — `PagingSource` by hand and from a DAO, `Pager`, invalidation, the repository mapping.
- `references/paging-ui.md` — the dual-flow state holder, Compose collection, `LoadState`, filter and search.
- `references/paging-offline.md` — `RemoteMediator`, remote keys, transactional writes.
- `references/offline-first.md` — Room as the single source of truth, the three-layer mapping, `lastSyncedAt`.
- `references/testing.md` — real database and real file tests, `TestPager`, instance isolation.
- Modified: `README.md`, `.claude/skills/start-default-session/SKILL.md`, `CLAUDE.md`, `tests/test_check_skill.py`, and five files across the shipped skills (Task 12).

Order is dependency-driven: `room-setup.md` first because everything downstream names `AppDatabase`, the driver, and the coordinates; `schema-dao.md` second because it fixes `ItemEntity` and `ItemDao`, which five later files reuse; `SKILL.md` last so its Core Rules point at files that exist and its Red Flags table is assembled after the anti-patterns are distributed.

`check_skill.py --all` runs the README and Coverage checks for every skill, so it fails from the moment `SKILL.md` exists until Task 12 lands. Tasks 1–11 run the single-skill form only.

---

## Task 1: references/room-setup.md

**Files:**
- Create: `skills/compose-persistence/references/room-setup.md`

**Interfaces:**
- Produces: `AppDatabase`, `AppDatabaseConstructor`, `createAppDatabase(builder)`, `databaseModule`, and the coordinate table. Every later reference reuses these names. Headings: `## Coordinates`, `## Gradle Wiring`, `## The Driver, Per Source Set`, `## The Database Class`, `## Building It`, `## Wiring It Into Koin`.

- [ ] **Step 1: Verify before writing**

Fetch <https://developer.android.com/kotlin/multiplatform/room> and the Room 3 release notes at <https://developer.android.com/jetpack/androidx/releases/room3>. Confirm:

- the exact `dependencies { add("ksp<Target>", …) }` block for a multi-target project;
- the `RoomDatabaseConstructor` shape, including whether `@Suppress("KotlinNoActualForExpect")` is still required and whether `initialize()` is declared with `override`;
- how the web driver is constructed from `androidx.sqlite:sqlite-web`.

The docs page renders the Gradle extension as `room { schemaDirectory(...) }`. That is a documentation error — the plugin registers the extension as **`room3`**, and the compiler's own error text says `room3 { schemaDirectory(...) }`. Write `room3`. If the page has since been corrected, note it and keep `room3`.

- [ ] **Step 2: Acceptance checks for this task**

```bash
head -1 skills/compose-persistence/references/room-setup.md                       # "# Room 3 Setup"
grep -cF 'androidx.room3:' skills/compose-persistence/references/room-setup.md    # >= 2
grep -cF 'androidx.sqlite:' skills/compose-persistence/references/room-setup.md   # >= 2  (sqlite-bundled and sqlite-web)
grep -c 'ConstructedBy' skills/compose-persistence/references/room-setup.md       # >= 1
grep -c 'setDriver' skills/compose-persistence/references/room-setup.md           # >= 1
grep -c 'room3 {' skills/compose-persistence/references/room-setup.md             # >= 1
grep -c 'verify latest' skills/compose-persistence/references/room-setup.md       # >= 1
grep -cF 'androidx.room:' skills/compose-persistence/references/room-setup.md     # 0
grep -ic 'hilt' skills/compose-persistence/references/room-setup.md              # 0
grep -ic 'sqldelight' skills/compose-persistence/references/room-setup.md         # 0 — the stance sentence belongs to SKILL.md
grep -ic 'allowMainThreadQueries' skills/compose-persistence/references/room-setup.md   # 0
grep -c 'room3 { schemaDirectory' skills/compose-persistence/references/room-setup.md   # >= 1
wc -l skills/compose-persistence/references/room-setup.md                         # 150-260
```

- [ ] **Step 3: Write the file**

H1 `# Room 3 Setup`.

Intro: Room 3 is a rename as much as a release. Group `androidx.room` became `androidx.room3`, artifacts `room-*` became `room3-*`, the package `androidx.room.*` became `androidx.room3.*`, the plugin id and its extension block both changed. Nothing copied from an Android-era sample or a 2.x codebase compiles. State the two links above.

`## Coordinates` — the table from the Global Constraints, verbatim, plus the target list and the dropped-targets sentence. **Stop before that sentence's SQLDelight clause** — the stance belongs to `SKILL.md`, and this file's gate bans the word. Then the version catalog:

```toml
[versions]
room = "3.0.2"        # verify latest: https://dl.google.com/android/maven2/androidx/room3/room3-runtime/maven-metadata.xml
sqlite = "2.7.0"      # verify latest: https://dl.google.com/android/maven2/androidx/sqlite/sqlite-bundled/maven-metadata.xml

[libraries]
room-runtime  = { module = "androidx.room3:room3-runtime",  version.ref = "room" }
room-compiler = { module = "androidx.room3:room3-compiler", version.ref = "room" }
sqlite-bundled = { module = "androidx.sqlite:sqlite-bundled", version.ref = "sqlite" }
sqlite-web     = { module = "androidx.sqlite:sqlite-web",     version.ref = "sqlite" }

[plugins]
room = { id = "androidx.room3", version.ref = "room" }
ksp  = { id = "com.google.devtools.ksp", version.ref = "ksp" }
```

The `ksp` version must track the project's Kotlin version; add a `ksp = "…"` entry to `[versions]` with its own `# verify latest:` comment pointing at the KSP releases page. Without this entry the wiring block below cannot resolve `libs.plugins.ksp`.

`## Gradle Wiring` — the plugin block, the `room3 { schemaDirectory("$projectDir/schemas") }` extension, and the KSP block confirmed in Step 1. State that `room.schemaLocation` passed as an explicit KSP argument is now an error when the plugin is applied, and that KSP must be added for **every** declared target — a missing one leaves the `expect object` without an actual for that target, and the error names the expect, not the missing KSP line.

`## The Driver, Per Source Set` — one table answering "what can this source set have":

| Source set | Driver artifact | Driver | Room 3 published? |
|---|---|---|---|
| `androidMain` | `androidx.sqlite:sqlite-bundled` | `BundledSQLiteDriver()` | yes |
| `jvmMain` (desktop) | `androidx.sqlite:sqlite-bundled` | `BundledSQLiteDriver()` | yes |
| `iosMain` (arm64, simulatorArm64) | `androidx.sqlite:sqlite-bundled` | `BundledSQLiteDriver()` | yes |
| `wasmJsMain` / `jsMain` | `androidx.sqlite:sqlite-web` | the web driver confirmed in Step 1 | yes |
| `iosX64`, `macosX64`, `mingwX64`, `tvosX64`, `watchosX64` | — | — | **no — Room 3 does not publish these** |

Then the prose: a single `commonMain` builder that calls `BundledSQLiteDriver()` does not compile for a web target, because `sqlite-bundled` publishes no js or wasm variant. The driver is therefore supplied by the platform module, not by common code.

`## The Database Class`:

```kotlin
// commonMain
@Database(entities = [ItemEntity::class], version = 1, exportSchema = true)
@ConstructedBy(AppDatabaseConstructor::class)
abstract class AppDatabase : RoomDatabase() {
    abstract fun itemDao(): ItemDao
}
```

Plus the `expect object AppDatabaseConstructor : RoomDatabaseConstructor<AppDatabase>` in the shape confirmed in Step 1. State that `@ConstructedBy` is not optional in `commonMain` — the compiler says *"The @Database class must be annotated with @ConstructedBy since the source is targeting non-Android platforms."*

`## Building It` — `setDriver` is mandatory on every platform, Android included; omitting it throws *"Cannot create a RoomDatabase without providing a SQLiteDriver via setDriver()."* Common code builds, platform code supplies the builder:

```kotlin
// commonMain
fun createAppDatabase(builder: RoomDatabase.Builder<AppDatabase>): AppDatabase = builder.build()
```

Then one platform builder per source set, each ending in `.setDriver(...)` and each supplying its own file path — Android through `Context.getDatabasePath`, iOS through the documents directory, desktop through an application data directory, web through the driver confirmed in Step 1.

Add the prose pointer to compose-async:

> Never pass `Dispatchers.IO` to `setQueryCoroutineContext` in `commonMain`: `room3-runtime` publishes `js` and `wasm-js` variants and `Dispatchers.IO` does not exist on either — the platform matrix behind that rule is covered by the compose-async skill; this file only says to supply the query context, if you supply one at all, from the platform module that already builds the driver.

`## Wiring It Into Koin` — the `RoomDatabase` and DAO singletons, defined beside the builder that creates them:

```kotlin
val databaseModule = module {
    single<AppDatabase> { createAppDatabase(get()) }
    single<ItemDao> { get<AppDatabase>().itemDao() }
}
```

with the platform module providing `RoomDatabase.Builder<AppDatabase>`. One sentence: exactly one `AppDatabase` per database file — a second instance throws nothing and silently stops invalidating the first instance's `Flow`s. Close with the compose-dependencies pointer:

> Every pin above traces to `dl.google.com`'s `maven-metadata.xml` rather than to a Compose Multiplatform release page, because Room, SQLite, DataStore and Paging are Google KMP artifacts with no JetBrains mirror — why that distinction decides the coordinate you write is covered by the compose-dependencies skill; this file only states which artifact each source set needs.

- [ ] **Step 4: Run the acceptance checks**

Run every command from Step 2. Each must produce its expected value. Then:

```bash
python3 scripts/check_skill.py compose-persistence
```

Expected output, exactly: `FAIL  compose-persistence: SKILL.md exists` and `0 passed, 1 failed`. The script `continue`s on a missing router, so **the link and placeholder checks never run** for Tasks 1–10 — do not read this as "everything else is fine". Run them directly instead, and do so in every reference task:

```bash
python3 - <<'EOF'
import sys; sys.path.insert(0, 'scripts'); import check_skill as c
d = c.SKILLS_DIR / "compose-persistence"
for r in (c.check_links(d), c.check_placeholders(d)): print(r)
EOF
```

Both must pass. Without this, a broken link or a stray `// TODO` in any of the ten references stays hidden until Task 11 and lands on one implementer in a lump.

- [ ] **Step 5: Commit**

```bash
git add skills/compose-persistence/references/room-setup.md
git commit -m "docs(persistence): Room 3 setup, drivers per source set"
```

---

## Task 2: references/schema-dao.md

**Files:**
- Create: `skills/compose-persistence/references/schema-dao.md`

**Interfaces:**
- Consumes: `AppDatabase` from Task 1.
- Produces: `ItemEntity`, `Item`, `ItemDao` with `observeAll()`, `findById()`, `upsertAll()`, `deleteAll()` and `replaceAll()`, plus the two mappers `ItemEntity.toDomain(): Item` and `ItemDto.toEntity(): ItemEntity`. There is deliberately no `Item.toEntity()` — see the Global Constraints. Task 6 adds `pagingSource()` to the same `ItemDao`; do not declare it here. Tasks 4, 6, 8, 9 and 10 all reuse them unchanged. Headings: `## Entities`, `## Relations`, `## Type Converters`, `## DAO Functions`, `## Transactions`, `## Query Performance`, `## Mapping Out`.

- [ ] **Step 1: Verify before writing**

Confirm the connection-transaction call shape against the Room 3 reference. The upstream source writes `database.useWriterConnection { it.immediateTransaction { } }`; the current documented form uses an implicit receiver, `useWriterConnection { immediateTransaction { } }`. Exactly one compiles — write the one the reference shows. Also confirm whether `@Fts4` is usable from `commonMain` under Room 3; if it is not, this file says so in one line instead of documenting it.

- [ ] **Step 2: Acceptance checks for this task**

```bash
head -1 skills/compose-persistence/references/schema-dao.md                             # "# Schema and DAOs"
grep -c 'useWriterConnection' skills/compose-persistence/references/schema-dao.md       # >= 1
grep -c 'toDomain' skills/compose-persistence/references/schema-dao.md                  # >= 1
grep -c '@Upsert' skills/compose-persistence/references/schema-dao.md                   # >= 1
grep -c 'suspend fun\|Flow<' skills/compose-persistence/references/schema-dao.md        # >= 4
grep -c 'withTransaction' skills/compose-persistence/references/schema-dao.md           # >= 1 — named as Android-only, never used in a sample
grep -cF 'Dispatchers.IO' skills/compose-persistence/references/schema-dao.md           # >= 1 — the "do not wrap" paragraph names it
grep -c '@Delete' skills/compose-persistence/references/schema-dao.md                   # >= 1
grep -c ':id' skills/compose-persistence/references/schema-dao.md                       # >= 1 — bind parameters
grep -cF 'androidx.room:' skills/compose-persistence/references/schema-dao.md           # 0
grep -ic 'hilt\|allowMainThreadQueries' skills/compose-persistence/references/schema-dao.md   # 0
wc -l skills/compose-persistence/references/schema-dao.md                               # 150-260
```

- [ ] **Step 3: Write the file**

H1 `# Schema and DAOs`.

`## Entities` — `ItemEntity` exactly as fixed in the Global Constraints, then composite primary keys, `@ColumnInfo` for a column name that differs from the property, `@ForeignKey` with `onDelete = CASCADE`, and `@Index` on every column that appears in a `WHERE`, `ORDER BY` or `JOIN ON` — foreign key columns always, because SQLite does not index them for you.

`## Relations` — `@Embedded` plus `@Relation` for one-to-many, and a junction table for many-to-many. State that every function returning a `@Relation` holder needs `@Transaction`: Room issues several queries to assemble it and only emits a warning if you omit the annotation, so the snapshot tears silently.

`## Type Converters` — a converter for a timestamp and one for an enum, and the rule that stops there: large blobs and nested JSON go in normalized tables or on disk with the path stored, never through a converter.

`## DAO Functions` — the canonical DAO:

```kotlin
@Dao
@DaoReturnTypeConverters(PagingSourceDaoReturnTypeConverter::class)
interface ItemDao {
    @Query("SELECT * FROM items ORDER BY createdAt DESC")
    fun observeAll(): Flow<List<ItemEntity>>

    @Query("SELECT * FROM items WHERE id = :id")
    suspend fun findById(id: String): ItemEntity?

    @Upsert
    suspend fun upsertAll(items: List<ItemEntity>)

    @Delete
    suspend fun delete(item: ItemEntity)

    @Query("DELETE FROM items")
    suspend fun deleteAll()

    @Transaction
    suspend fun replaceAll(items: List<ItemEntity>) {
        deleteAll()
        upsertAll(items)
    }
}
```

Two things about that block. The class-level `@DaoReturnTypeConverters` is carried from the start even though nothing in this file returns a `PagingSource` — `paging-core.md` adds `pagingSource()` to **this** interface, and printing a second, rival `ItemDao` there would ship two incompatible declarations. And `:id` is a bind parameter: never build a query by string concatenation, which defeats statement caching and opens injection.

Then the return-type rule, stated as the compiler states it: every DAO function compiled for a non-Android target is `suspend`, returns `Flow`, or returns a type registered with `@DaoReturnTypeConverters` — non-abstract `@Transaction` methods included, which is why `replaceAll` above is `suspend`. Quote the error: *"Only suspend functions are allowed in DAOs declared in source sets targeting non-Android platforms."* Note that a DAO in `androidMain` is exempt and a DAO in `commonMain` is not, even in a project that today has only an Android target. Note that the upstream source justifies this rule with "crashes non-Android" — that is wrong, it is a compile error and never reaches a crash.

`@Upsert` over `@Insert(onConflict = REPLACE)`: REPLACE is a delete followed by an insert, so any `ON DELETE CASCADE` child rows go with it. Silent data loss, one-word fix.

`## Transactions` — the connection-level API confirmed in Step 1: a writer connection with an immediate transaction for writes, a reader connection with a deferred transaction for a consistent multi-query read. One sentence: `withTransaction` is Android-only and cannot be used from `commonMain`, which is the defect the upstream `RemoteMediator` carries.

`## Query Performance` — project only the columns you need when a row is wide, with a `@ColumnInfo` projection class rather than `SELECT *` (the DAO above uses `SELECT *` because `ItemEntity` is four columns and a projection would be ceremony; say when each is right); index what you filter and sort on; let `@Relation` do the join rather than looping queries. A projection class with `@ColumnInfo` is a data-layer type like any entity.

Then the compose-async carve-out, stated once, in full:

> Do not wrap a DAO call in `withContext(ioDispatcher)`. The main-safe rule that tells a repository to switch dispatchers internally is covered by the compose-async skill and holds for hand-written suspend functions; a Room DAO already runs on the database's own query coroutine context, whose default is the platform IO dispatcher, so the wrapper is a redundant hop — and it drags a JVM/Native-only dispatcher into code that must also compile for web.

`## Mapping Out` — the two mappers, and the boundary:

```kotlin
fun ItemEntity.toDomain(): Item = Item(id = id, name = name, status = status, createdAt = createdAt)

// The write path maps the network DTO straight to a row. There is deliberately no
// Item.toEntity(): the compose-networking skill's refresh() maps ItemDto, and a domain
// model never travels back down into storage in this design.
fun ItemDto.toEntity(): ItemEntity = ItemEntity(id = id, name = name, status = ItemStatus.valueOf(status.name), createdAt = createdAt)
```

`ItemDto` and its field shape belong to the compose-networking skill — reference it by name, do not redeclare it here.

> `@Entity` types stop at the DAO's caller — the repository maps them before anything above the data layer sees a row. Why domain models must differ from entities, and where the mapper belongs, is covered by the compose-architecture skill; this file only defines the entity and the query that returns it.

- [ ] **Step 4: Run the acceptance checks**

Run every command from Step 2.

- [ ] **Step 5: Commit**

```bash
git add skills/compose-persistence/references/schema-dao.md
git commit -m "docs(persistence): entities, DAOs, connection transactions"
```

---

## Task 3: references/datastore.md

**Files:**
- Create: `skills/compose-persistence/references/datastore.md`

**Interfaces:**
- Produces: `SETTINGS_FILE`, `expect fun settingsPath(): String` with its actuals, `createSettingsStore(producePath: () -> String)`, and `SettingsRepository` carrying `lastSyncedAt: Flow<Long?>` plus `suspend fun setLastSyncedAt(epochMillis: Long)` — Task 8 reads both. Do not introduce a top-level `appSettings` value; the instance is reached through DI. Headings: `## Choosing Between Room and DataStore`, `## Coordinates`, `## Creating the Instance`, `## Reading and Writing`, `## Typed DataStore`, `## Web`, `## Migrating From SharedPreferences (Android only)`.

- [ ] **Step 1: Verify before writing**

Three things, none of which may be written from memory:

- **Which `IOException` `dataStore.data` surfaces on KMP.** Reviewed answer, to confirm rather than rediscover: `OkioStorage` rethrows `okio.IOException` verbatim, while `androidx.datastore.core.IOException` is a *separate* class on native (a typealias to `java.io.IOException` only on JVM/Android) and `CorruptionException` extends that one. On iOS one `catch` does not cover the other, and `kotlinx.io.IOException` is not on DataStore's dependency graph at all — so the repo's standing `kotlinx.io` correction does **not** apply here. The official KMP DataStore guide contains no `.catch` sample; confirm against the artifact, not that page, and say in the file which type the `.catch` matches and why it differs from the rest of this library.
- **Whether the `.preferences_pb` extension is enforced or conventional.** Reviewed answer: enforced, by a `check()` on `PreferenceDataStoreFactory`'s path/file overloads, thrown lazily on first access. Confirm and write it as a hard rule.
- **The okio serializer surface for a typed DataStore** — `OkioSerializer`, `OkioStorage`, and the `DataStoreFactory.create` overload that takes it. The upstream example uses `InputStream`, `OutputStream` and `java.io.File`; all three are JVM-only and none of it can be ported by substitution.

- [ ] **Step 2: Acceptance checks for this task**

```bash
head -1 skills/compose-persistence/references/datastore.md                                    # "# DataStore"
grep -cF 'datastore-preferences-core' skills/compose-persistence/references/datastore.md      # >= 1
grep -cF 'datastore-core' skills/compose-persistence/references/datastore.md                  # >= 1
grep -c 'preferences_pb' skills/compose-persistence/references/datastore.md                   # >= 1
grep -c 'IllegalStateException' skills/compose-persistence/references/datastore.md            # >= 1
grep -c 'catch' skills/compose-persistence/references/datastore.md                            # >= 1
grep -c 'CorruptionHandler' skills/compose-persistence/references/datastore.md                # >= 1
grep -ic 'sharedpreferences' skills/compose-persistence/references/datastore.md               # >= 1, and every occurrence inside the Android-only section
grep -c 'InputStream\|OutputStream' skills/compose-persistence/references/datastore.md   # <= 1, only in the "cannot be ported" sentence
grep -cF 'java.io.File' skills/compose-persistence/references/datastore.md   # 0
grep -c 'verify latest' skills/compose-persistence/references/datastore.md   # >= 1
grep -c 'okio.Path.Companion.toPath' skills/compose-persistence/references/datastore.md   # >= 1
grep -c 'lastSyncedAt' skills/compose-persistence/references/datastore.md    # >= 1
grep -ic 'hilt' skills/compose-persistence/references/datastore.md                            # 0
grep -c 'MultiProcessDataStore' skills/compose-persistence/references/datastore.md            # <= 1, and only as "Android-only, out of scope"
wc -l skills/compose-persistence/references/datastore.md                                      # 150-260
```

- [ ] **Step 3: Write the file**

H1 `# DataStore`.

`## Choosing Between Room and DataStore` — the routing decision, first, because it is the one a reader makes before anything else: `WHERE`, `JOIN`, or more than roughly a hundred entries means Room. Every DataStore `edit` rewrites the whole file, so a growing list is a growing write on every change.

`## Coordinates` — `datastore-preferences-core` and `datastore-core` are the `commonMain` artifacts. The non-core `datastore-preferences` and `datastore` are multiplatform too, but they pull the Android artifact and publish no web target, so a project with a JS/Wasm target fails resolution on them. Pin `1.2.1` with a `# verify latest:` comment.

`## Creating the Instance` — the factory in `commonMain`, the path supplied per platform:

```kotlin
// commonMain
const val SETTINGS_FILE = "app_settings.preferences_pb"

import okio.Path.Companion.toPath

fun createSettingsStore(producePath: () -> String): DataStore<Preferences> =
    PreferenceDataStoreFactory.createWithPath(
        corruptionHandler = ReplaceFileCorruptionHandler { emptyPreferences() },
        produceFile = { producePath().toPath() },
    )

expect fun settingsPath(): String
```

Three details that are easy to get wrong and that the file must state. The parameter is named `produceFile` even though the function is `createWithPath`, and it returns an `okio.Path` — hence the `toPath()` extension import, which is not automatic. The path must be **absolute**, or `OkioStorage` throws. And the `.preferences_pb` extension is **enforced**, not conventional: `PreferenceDataStoreFactory`'s path and file overloads check it and throw `IllegalStateException` lazily on the first read or write. (`DataStoreFactory.create(storage = OkioStorage(...))` does no such check, which is why the typed flavour below is free of the rule.)

with the actuals as a table, one row per source set, because "where does the file go" is the question a reader arrives with:

| Source set | Path |
|---|---|
| `androidMain` | `context.filesDir` |
| `iosMain` | the app's documents directory (`NSDocumentDirectory`) |
| `jvmMain` | a per-OS application-data directory |
| `wasmJsMain` / `jsMain` | **no filesystem** — see the Web section below |
 Then the gate, in full: **one `DataStore` per file, per process, held as a DI singleton.** A second instance over the same file constructs cleanly and throws `IllegalStateException` on the first read **or** write — not at construction, which is why the bug survives review. The guard is per-process; cross-process needs `MultiProcessDataStoreFactory`, which is Android-only and out of scope here.

The Koin binding, beside the construct:

```kotlin
val settingsModule = module {
    single<DataStore<Preferences>> { createSettingsStore(::settingsPath) }
    single { SettingsRepository(get()) }
}
```

> Full Koin module organization — feature-first grouping, `expect`/`actual` platform modules, scoping — is covered by the compose-di skill; nothing beyond the single binding above belongs in this file.

`## Reading and Writing` — `SettingsRepository` exposing a `Flow` per setting with `.catch` on the exception type confirmed in Step 1, and `edit` for writes. One of those settings is `lastSyncedAt: Flow<Long?>` with a `suspend fun setLastSyncedAt(epochMillis: Long)` — `offline-first.md` reads it to decide whether to refresh, so define the key and both accessors here. State why the `.catch` is not optional: an unreadable or corrupt file throws straight into the collector, and without both the `.catch` and the corruption handler the app crashes on first launch after a bad write.

`## Typed DataStore` — the okio serializer confirmed in Step 1, plus the requirement that the serialized type be immutable, plus a `kotlinx.serialization` `@Serializable` data class. State that the upstream JVM shape cannot be ported by substitution.

Map `Preferences` to a domain type at the boundary — a raw `Preferences` reaching a ViewModel is the same violation as an entity reaching one.

`## Web` — stated plainly, and worse than "unimplemented": stable DataStore 1.2.1 publishes a wasmJs artifact whose `PreferenceDataStoreFactory` actuals are `TODO("Not yet implemented")`, so the code compiles and links and then throws `NotImplementedError` at runtime. There is no plain `js` artifact at all; the real web storage implementations first appear in the 1.3.0-alpha line. Note also that the official DataStore KMP page pins 1.2.1 and then shows a `jsMain` sample using a class that does not exist in it — do not cite that page for web. A project with a web target has Room but no key-value store on stable, and its settings belong behind an `expect`/`actual` interface with a platform-specific implementation.

`## Migrating From SharedPreferences (Android only)` — labelled Android-only in the heading itself. The `SharedPreferencesMigration`, and the `Context.preferencesDataStore` delegate, both quarantined here. One sentence: `SharedPreferences` is not a target for new code in a multiplatform project.

Close with the compose-networking pointer:

> Bearer tokens are one of the things a typed `DataStore` is asked to hold. The token storage interface and the refresh cycle that reads it are covered by the compose-networking skill; this file only says which DataStore flavour backs it and where the file lands per platform.

- [ ] **Step 4: Run the acceptance checks**

Run every command from Step 2. Additionally confirm by eye that every `SharedPreferences` occurrence falls inside the Android-only section.

- [ ] **Step 5: Commit**

```bash
git add skills/compose-persistence/references/datastore.md
git commit -m "docs(persistence): DataStore over okio, one instance per file"
```

---

## Task 4: references/migrations.md

**Files:**
- Create: `skills/compose-persistence/references/migrations.md`

**Interfaces:**
- Consumes: `AppDatabase` (Task 1), `ItemEntity` (Task 2).
- Produces: the migration vocabulary Task 5 refers back to. Headings: `## Schema Export`, `## Automatic Migrations`, `## Manual Migrations`, `## Destructive Fallback`, `## Testing a Migration`.

- [ ] **Step 1: Verify before writing**

Confirm against the Room 3 reference: the `Migration` shape under the driver API (Room 3 dropped `SupportSQLiteDatabase`, so the migration callback receives a driver connection, not a `SupportSQLiteDatabase`), the `@AutoMigration` spec annotations (`@DeleteColumn`, `@RenameTable`, `@DeleteTable`, `@RenameColumn`), and whether `MigrationTestHelper` is usable from `commonTest`.

- [ ] **Step 2: Acceptance checks for this task**

```bash
head -1 skills/compose-persistence/references/migrations.md                              # "# Schema Migrations"
grep -c 'exportSchema' skills/compose-persistence/references/migrations.md               # >= 2  (the requirement and the false case)
grep -c 'AutoMigration' skills/compose-persistence/references/migrations.md              # >= 1
grep -c 'fallbackToDestructiveMigration' skills/compose-persistence/references/migrations.md   # >= 1
grep -c 'MigrationTestHelper' skills/compose-persistence/references/migrations.md        # >= 1
grep -c 'room3 {' skills/compose-persistence/references/migrations.md                    # >= 1  (the schema directory)
grep -cF 'SupportSQLiteDatabase' skills/compose-persistence/references/migrations.md     # <= 1, only in the "Room 3 no longer passes one" sentence
grep -cF 'androidx.room:' skills/compose-persistence/references/migrations.md            # 0
wc -l skills/compose-persistence/references/migrations.md                                # 150-260
```

- [ ] **Step 3: Write the file**

H1 `# Schema Migrations`.

Open with the rule: every `@Database(version = N)` bump ships a `Migration` or an `@AutoMigration`. Without one, every existing install throws on upgrade — quote the runtime message. New installs are unaffected, which is why this defect ships.

`## Schema Export` — the compiler requires it unless you opt out: *"Schema export directory was not provided … apply the Room Gradle plugin (id 'androidx.room3') OR set exportSchema to false."* The plugin's `room3 { schemaDirectory("$projectDir/schemas") }` is the normal answer, and the exported JSON must be committed — a migration test needs the old schema. `exportSchema = false` is a legitimate, Room-sanctioned choice for a database that is a pure cache; say so, and say that automatic migrations then become unavailable.

`## Automatic Migrations` — `@Database(autoMigrations = [AutoMigration(from = 1, to = 2)])` for additive changes, and a spec class carrying `@DeleteColumn` / `@RenameColumn` / `@RenameTable` / `@DeleteTable` for the changes Room cannot infer. State the boundary: Room derives the SQL by diffing exported schemas, so a change it cannot express — a type change, a data transformation — needs a manual migration.

`## Manual Migrations` — a worked `Migration(1, 2)` in the shape confirmed in Step 1, adding a column with a default and backfilling it, registered with `.addMigrations(...)` on the builder from `room-setup.md`.

`## Destructive Fallback` — `fallbackToDestructiveMigration(dropAllTables = true)` deletes the user's data. Note that the parameter regained a default of `true` in Room 3, so the zero-argument call compiles again and the compiler will not stop you. It is a cache-eviction strategy, not a migration strategy: acceptable only where every row is re-fetchable, declared in one place, with a comment saying so. `fallbackToDestructiveMigrationOnDowngrade` and `fallbackToDestructiveMigrationFrom` are the narrow, defensible variants.

`## Testing a Migration` — `MigrationTestHelper` with the exported schemas, creating the database at the old version, running the migration, asserting the new shape. If Step 1 found it unusable from `commonTest`, say which source set it belongs in instead. This is the file that owns `MigrationTestHelper`; `testing.md` does not repeat it.

- [ ] **Step 4: Run the acceptance checks**

Run every command from Step 2.

- [ ] **Step 5: Commit**

```bash
git add skills/compose-persistence/references/migrations.md
git commit -m "docs(persistence): schema export, auto and manual migrations"
```

---

## Task 5: references/room2-to-room3.md

**Files:**
- Create: `skills/compose-persistence/references/room2-to-room3.md`

**Interfaces:**
- Consumes: the coordinate table from Task 1, the migration vocabulary from Task 4.
- Produces: nothing later tasks depend on. Headings: `## Before You Start: The Target Blocker`, `## Substitutions`, `## What Has To Be Rewritten`, `## Staging The Move`.

- [ ] **Step 1: Acceptance checks for this task**

```bash
head -1 skills/compose-persistence/references/room2-to-room3.md                                # "# Moving From Room 2 to Room 3"
grep -cF 'androidx.room:' skills/compose-persistence/references/room2-to-room3.md              # >= 2 — this file is the one exception
grep -cF 'androidx.room3:' skills/compose-persistence/references/room2-to-room3.md             # >= 2
grep -cF 'room3-sqlite-wrapper' skills/compose-persistence/references/room2-to-room3.md        # >= 1
grep -c 'iosX64' skills/compose-persistence/references/room2-to-room3.md                       # >= 1
grep -ci 'kapt' skills/compose-persistence/references/room2-to-room3.md                        # >= 1
grep -cF 'SupportSQLite' skills/compose-persistence/references/room2-to-room3.md               # >= 1
grep -icE 'room 2[^.]*(is|are) (dead|deprecated|unsupported)|end of life|abandoned' skills/compose-persistence/references/room2-to-room3.md   # 0 — Room 2.8.4 is current and supported. A plain "KAPT is deprecated" is fine and must not be caught
grep -ic 'sqldelight' skills/compose-persistence/references/room2-to-room3.md   # 0 — the stance sentence belongs to SKILL.md
wc -l skills/compose-persistence/references/room2-to-room3.md                                  # 120-220
```

- [ ] **Step 2: Write the file**

H1 `# Moving From Room 2 to Room 3`.

Open by refusing the usual framing: Room 2.8.4 is current, supported, and multiplatform. This is a move, not a rescue.

`## Before You Start: The Target Blocker` — first, because it can end the exercise. Room 3 publishes no `iosX64`, `macosX64`, `mingwX64`, `tvosX64` or `watchosX64` variant. Room 2.8.4 publishes four of those five, so a project on `iosX64`, `macosX64`, `tvosX64` or `watchosX64` can stay on Room 2.x — that is the one case where Room 2.x is required rather than merely tolerated. `mingwX64` is different and the file must not blur the two: Room has never published it, at any version, so staying on 2.x is not an escape hatch for a Windows native target. Second half of the blocker: Paging 3.5.1 publishes `mingwX64` but not `iosX64`, `macosX64`, `tvosX64` or `watchosX64`, so the four targets Room 2.x can still serve are exactly the ones this skill's Paging version cannot. All three lists verified 2026-09-01 from the artifacts' `.module` metadata on `dl.google.com`.

`## Substitutions` — a table, because most of the port is mechanical:

| Room 2 | Room 3 |
|---|---|
| group `androidx.room` | group `androidx.room3` |
| `room-runtime`, `room-compiler`, `room-paging`, `room-testing` | `room3-runtime`, `room3-compiler`, `room3-paging`, `room3-testing` |
| package `androidx.room.*` | package `androidx.room3.*` |
| plugin id `androidx.room` | plugin id `androidx.room3` |
| extension `room { schemaDirectory(...) }` | extension `room3 { schemaDirectory(...) }` |
| KAPT or Java annotation processing | KSP only |

`## What Has To Be Rewritten` — the parts substitution cannot reach:

- **`SupportSQLiteDatabase` is gone.** Room 3 is built on `androidx.sqlite` driver APIs. Manual migrations, callbacks and raw queries move to the driver connection API.
- **`setDriver()` is now mandatory**, on every platform including Android. Room 2's implicit Android open helper does not exist.
- **`@ConstructedBy` is now required** for a `@Database` in `commonMain`.
- **Blocking DAO functions must go** in any source set targeting a non-Android platform.
- **Java code generation is gone.** Room 3 emits Kotlin only.

`## Staging The Move` — `androidx.room3:room3-sqlite-wrapper` bridges the `SupportSQLite` surface so the driver migration and the group migration do not have to land in one commit. The recommended order: move to the driver APIs on Room 2.7+ first, then switch the group. Note that the two groups can coexist in a build during the transition because the package names differ, which is what makes a staged move possible at all.

- [ ] **Step 3: Run the acceptance checks**

Run every command from Step 1.

- [ ] **Step 4: Commit**

```bash
git add skills/compose-persistence/references/room2-to-room3.md
git commit -m "docs(persistence): the Room 2 to Room 3 port"
```

---

## Task 6: references/paging-core.md

**Files:**
- Create: `skills/compose-persistence/references/paging-core.md`

**Interfaces:**
- Consumes: `ItemDao`, `ItemEntity`, `toDomain()` (Task 2).
- Produces: `ItemPagingRepository` exposing `fun pagedItems(): Flow<PagingData<Item>>` and an overload `fun pagedItems(query: String, filter: ItemFilter): Flow<PagingData<Item>>` — write both, because Task 7's search example calls the second. Also the `config` value of type `PagingConfig`. Tasks 7 and 9 consume them. Headings: `## Coordinates`, `## PagingSource By Hand`, `## PagingSource From A DAO`, `## Pager`, `## Mapping Before It Leaves`, `## Invalidation`.

- [ ] **Step 1: Verify before writing**

Confirm against the Paging 3.5.1 release notes and the Room 3 release notes: the exact `@DaoReturnTypeConverters` usage for a `PagingSource`-returning DAO function — the annotation on the DAO, the converter class name, and whether `RoomDatabase.Builder.addDaoReturnTypeConverter(...)` is an alternative. Also confirm that `paging-compose` publishes a `desktop` variant rather than `jvm`.

- [ ] **Step 2: Acceptance checks for this task**

```bash
head -1 skills/compose-persistence/references/paging-core.md                                # "# Paging: Sources and Pagers"
grep -cF 'paging-common' skills/compose-persistence/references/paging-core.md               # >= 1
grep -cF 'paging-compose' skills/compose-persistence/references/paging-core.md              # >= 1
grep -cF 'room3-paging' skills/compose-persistence/references/paging-core.md                # >= 1
grep -c 'DaoReturnTypeConverter' skills/compose-persistence/references/paging-core.md       # >= 1
grep -c 'paging-runtime' skills/compose-persistence/references/paging-core.md               # exactly 1 — the ban, in prose, never in a dependency block
grep -c 'desktop' skills/compose-persistence/references/paging-core.md                      # >= 1
grep -c 'cachedIn' skills/compose-persistence/references/paging-core.md                     # >= 1
grep -c 'getRefreshKey' skills/compose-persistence/references/paging-core.md                # >= 1
grep -c 'verify latest' skills/compose-persistence/references/paging-core.md                # >= 1
grep -cF 'androidx.paging.map' skills/compose-persistence/references/paging-core.md         # >= 1
grep -c 'toDomain' skills/compose-persistence/references/paging-core.md                     # >= 1
grep -ci 'retrofit\|HttpException' skills/compose-persistence/references/paging-core.md     # 0 — the correction lives in paging-offline.md
wc -l skills/compose-persistence/references/paging-core.md                                  # 150-260
```

- [ ] **Step 3: Write the file**

H1 `# Paging: Sources and Pagers`.

`## Coordinates` — `paging-common`, `paging-compose` and `paging-testing` are the KMP artifacts; pin `3.5.1` with a `# verify latest:` comment. They do not publish the same variant names: `paging-common` and `paging-compose` publish `desktop`, `paging-testing` publishes `jvm`. Say so per artifact rather than as one rule, or a reader generalises the wrong half. Paging 3.5.1 publishes `mingwX64` but none of `iosX64`, `macosX64`, `tvosX64`, `watchosX64` (verified from `paging-common-3.5.1.module`). Two traps in one paragraph: `paging-runtime`, `paging-guava` and `paging-rxjava*` publish an Android AAR only and fail variant resolution in `commonMain` — they exist for RecyclerView adapters and a Compose app never needs them; and `paging-compose` publishes a `desktop` variant, not `jvm`, so a hand-written `paging-compose-jvm` coordinate does not resolve.

One sentence on the transitive: `paging-compose:3.5.1` brings `androidx.compose.runtime:runtime` into the graph. It resolves to the Compose Multiplatform anchor and is benign, but it is a Jetpack Compose coordinate arriving from a Google KMP artifact — the diagnosis procedure for that shape is covered by the compose-dependencies skill.

`## PagingSource By Hand` — a network-backed source with an `Int` key, `load()` returning `LoadResult.Page` with `prevKey`/`nextKey`, and error handling that rethrows `CancellationException` before returning `LoadResult.Error`. Include `getRefreshKey(state)` — it is an abstract member, so a source that omits it does not compile, and the upstream sample's version is the place to check that the key arithmetic matches your `prevKey`/`nextKey`. State that the factory passed to `Pager` must return a **new** instance on every invocation — reusing one throws *"An instance of PagingSource was re-used…"*. State also that a hand-written source must not be typed on a DTO: the upstream returns `PagingSource<Int, ItemDto>` straight to a repository, which is the same boundary violation as leaking an entity.

`## PagingSource From A DAO` — the Room-backed source, which is what an offline-first app actually uses:

```kotlin
// added to the ItemDao that schema-dao.md already declares — do not reprint the interface
@Query("SELECT * FROM items ORDER BY createdAt DESC")
fun pagingSource(): PagingSource<Int, ItemEntity>
```

Show it as a function added to the existing `ItemDao`, not as a second `@Dao interface ItemDao { … }`. The class-level `@DaoReturnTypeConverters(PagingSourceDaoReturnTypeConverter::class)` is already on that interface in `schema-dao.md`; say that it is what makes this return type legal, and show it in one inline snippet rather than a rival declaration — two incompatible `ItemDao` blocks in one skill is a defect a reader cannot resolve. State that this needs `androidx.room3:room3-paging` and that, unlike Room 2, the converter registration is not automatic. This is the clause gate 1 refers to: a `PagingSource` return is legal precisely because it is registered.

`## Pager` — the config, and the filter type the search overload takes:

```kotlin
enum class ItemFilter { ALL, ACTIVE, ARCHIVED }

private val config = PagingConfig(
    pageSize = 20,
    enablePlaceholders = false,
)
```

with a short table explaining `pageSize`, `prefetchDistance`, `initialLoadSize` and `enablePlaceholders`, and their real defaults — `prefetchDistance` defaults to `pageSize` and `initialLoadSize` to `pageSize * 3`, so restating either is noise. Two constructor-time failures worth a line each: `enablePlaceholders = false` together with `prefetchDistance = 0` throws `IllegalArgumentException`, and `maxSize` must be at least `pageSize + prefetchDistance * 2`.

`## Mapping Before It Leaves` — the centrepiece, because it is the only way to honour the entity boundary under Paging:

```kotlin
class ItemPagingRepository(private val dao: ItemDao) {
    fun pagedItems(): Flow<PagingData<Item>> =
        Pager(config = config, pagingSourceFactory = { dao.pagingSource() })
            .flow
            .map { pagingData -> pagingData.map { it.toDomain() } }
}
```

`PagingData.map` is an extension taking a suspend lambda, so the file needs `import androidx.paging.map` — the inner `map` will not resolve without it, and the error names `Flow.map` instead.

Bind the repository beside the construct, as `room-setup.md` and `datastore.md` do for theirs:

```kotlin
val pagingModule = module {
    single { ItemPagingRepository(get()) }
}
```

Spell out why: the entity is a *type parameter* threaded through `Pager`, so returning `Flow<PagingData<ItemEntity>>` from the repository puts a storage type in every consumer's signature. `PagingData.map` is the only place to cut it, and it must run before `cachedIn` — `cachedIn` caches only the transformations that precede it, so anything applied after it re-executes on every collection instead of being cached. Write it that way: the upstream source says such transformations are "lost on cache hit", which is false and must not be carried over.

`## Invalidation` — a Room-backed `PagingSource` invalidates itself when the table changes, which is the main reason to prefer it. A hand-written source does not: after a mutation the repository must call `invalidate()` on the current instance. Note the trap in the naive fix — holding "the current instance" in a field so it can be invalidated is one edit away from handing that same instance back to `Pager` and triggering the re-use crash.

- [ ] **Step 4: Run the acceptance checks**

Run every command from Step 2.

- [ ] **Step 5: Commit**

```bash
git add skills/compose-persistence/references/paging-core.md
git commit -m "docs(persistence): PagingSource, Pager, mapping at the repository"
```

---

## Task 7: references/paging-ui.md

**Files:**
- Create: `skills/compose-persistence/references/paging-ui.md`

**Interfaces:**
- Consumes: `ItemPagingRepository` with both `pagedItems()` and `pagedItems(query: String, filter: ItemFilter)`, and `enum class ItemFilter { ALL, ACTIVE, ARCHIVED }` — all from `paging-core.md` (Task 6).
- Produces: `ItemListState` and `ItemListViewModel`; no later task consumes them. Headings: `## Two Flows, Not One`, `## Collecting In Compose`, `## LoadState`, `## Filter and Search`, `## Transformations`.

- [ ] **Step 1: Acceptance checks for this task**

```bash
head -1 skills/compose-persistence/references/paging-ui.md                                    # "# Paging in the UI"
grep -c 'cachedIn(viewModelScope)' skills/compose-persistence/references/paging-ui.md         # >= 1
grep -c 'collectAsLazyPagingItems' skills/compose-persistence/references/paging-ui.md         # >= 1
grep -c 'itemKey' skills/compose-persistence/references/paging-ui.md                          # >= 1
grep -c 'itemContentType' skills/compose-persistence/references/paging-ui.md                  # >= 1
grep -c 'OptIn' skills/compose-persistence/references/paging-ui.md                            # >= 1
grep -c 'flatMapLatest' skills/compose-persistence/references/paging-ui.md                    # >= 1
grep -c 'loadState' skills/compose-persistence/references/paging-ui.md                        # >= 2
grep -c 'insertSeparators' skills/compose-persistence/references/paging-ui.md                 # >= 1
grep -c 'combine' skills/compose-persistence/references/paging-ui.md                          # >= 1 — in the "combine the parameters, not the PagingData" rule
grep -ic 'hilt' skills/compose-persistence/references/paging-ui.md                            # 0
wc -l skills/compose-persistence/references/paging-ui.md                                      # 150-260
```

- [ ] **Step 2: Write the file**

H1 `# Paging in the UI`.

`## Two Flows, Not One` — the rule this file exists for, stated first:

```kotlin
data class ItemListState(
    val query: String = "",
    val filter: ItemFilter = ItemFilter.ALL,
)

class ItemListViewModel(private val repository: ItemPagingRepository) : ViewModel() {
    private val _state = MutableStateFlow(ItemListState())
    val state: StateFlow<ItemListState> = _state.asStateFlow()

    val items: Flow<PagingData<Item>> =
        repository.pagedItems().cachedIn(viewModelScope)
}
```

`PagingData`, and the `Flow` that carries it, never lives inside the state class. Three independent reasons, all worth stating because each catches a different reader: `PagingData` has no meaningful equality, so a `MutableStateFlow` never conflates it and re-emits on every unrelated update; a `PagingData` reached through a replaying `StateFlow` is handed to a second collector and throws *"Attempt to collect twice from pageEventFlow, which is an illegal operation"*; and a state class that holds nothing else today gains a second field tomorrow, silently reintroducing the scroll reset. A `Flow` as a property of a `data class` also breaks the state-stability rule the compose-architecture skill sets.

> The Event/State/Effect contract this second flow sits beside, and the route/screen/leaf split, are covered by the compose-architecture skill; this file only covers what the paging flow adds to it.

`## Collecting In Compose` — the route collecting both, `collectAsLazyPagingItems()`, and a `LazyColumn` whose `items(...)` takes `key = lazyItems.itemKey { it.id }` and `contentType = lazyItems.itemContentType { … }` — note the helper is `itemContentType`; `contentType` is only the `LazyListScope.items()` parameter that receives its result. State why the key matters: without it every append re-keys the list and Compose loses item identity, which is visible as scroll jump and lost animation state.

`## LoadState` — a table for refresh / append / prepend, and the mediator caveat: when a `RemoteMediator` is present, `loadState.refresh` reflects the mediator while `loadState.source.refresh` reflects the local source, so a spinner bound to the wrong one disappears before Room has written.

`## Filter and Search` — combine the *parameters*, never the `PagingData`:

```kotlin
@OptIn(FlowPreview::class, ExperimentalCoroutinesApi::class)
val items: Flow<PagingData<Item>> =
    combine(
        state.map { it.query }.distinctUntilChanged().debounce(300),
        state.map { it.filter }.distinctUntilChanged(),
        ::Pair,
    )
        .flatMapLatest { (query, filter) -> repository.pagedItems(query, filter) }
        .cachedIn(viewModelScope)
```

The `@OptIn` is not decoration: `debounce` is still `@FlowPreview` and `flatMapLatest` is `@ExperimentalCoroutinesApi`, so a project building with `-Werror` fails on the warnings. `::Pair` as a `combine` transform relies on Kotlin's suspend conversion for callable references, stable since 1.6.

State the failure it prevents: `combine` over two `Flow<PagingData>` crashes, and building a new `Pager` inside a composable body rebuilds it on every recomposition.

> The operator semantics behind `debounce`, `distinctUntilChanged` and `flatMapLatest` are covered by the compose-async skill; this file only states the paging-specific constraint on top of them, that `cachedIn` comes last.

`## Transformations` — `insertSeparators` producing a sealed UI item type, `filter`, and the ordering rule restated in the place people break it: every transformation precedes `cachedIn`, because `cachedIn` caches only what came before it and anything after re-executes on every collection. Do not write that post-`cachedIn` transformations are "lost" — the upstream source says so and it is wrong.

- [ ] **Step 3: Run the acceptance checks**

Run every command from Step 1.

- [ ] **Step 4: Commit**

```bash
git add skills/compose-persistence/references/paging-ui.md
git commit -m "docs(persistence): paging beside state, never through it"
```

---

## Task 8: references/offline-first.md

**Files:**
- Create: `skills/compose-persistence/references/offline-first.md`

**Interfaces:**
- Consumes: `ItemDao` and `ItemEntity.toDomain()` (Task 2), `ItemDto.toEntity()` (Task 2 — note the receiver is the network DTO, not `Item`), and `SettingsRepository.lastSyncedAt` / `setLastSyncedAt` (Task 3).
- Produces: `OfflineFirstItemRepository` and the `lastSyncedAt` staleness pattern. Task 9 defers its rationale to this file. Headings: `## Room Is The Source Of Truth`, `## Three Layers, Two Mappers`, `## Refreshing`, `## Staleness`, `## Module Shape`.

- [ ] **Step 1: Acceptance checks for this task**

```bash
head -1 skills/compose-persistence/references/offline-first.md                                # "# Offline-First Repositories"
grep -c 'OfflineFirstItemRepository' skills/compose-persistence/references/offline-first.md   # >= 1
grep -c 'NetworkResult' skills/compose-persistence/references/offline-first.md                # >= 1
grep -c 'safeCall' skills/compose-persistence/references/offline-first.md                     # >= 1
grep -c 'lastSyncedAt' skills/compose-persistence/references/offline-first.md                 # >= 1
grep -c 'toEntity\|toDomain' skills/compose-persistence/references/offline-first.md           # >= 2
grep -ci 'compose-networking skill' skills/compose-persistence/references/offline-first.md    # >= 1 — prose pointer, not a link
grep -oE '\]\([^)]+\.md[^)#]*' skills/compose-persistence/references/offline-first.md | sed -E 's/\]\(//' \
  | grep -vE '^(room-setup|schema-dao|migrations|room2-to-room3|datastore|paging-core|paging-ui|paging-offline|testing)\.md$' \
  || echo "ALL LINKS IN-SKILL"
wc -l skills/compose-persistence/references/offline-first.md                                  # 150-260
```

- [ ] **Step 2: Write the file**

H1 `# Offline-First Repositories`.

`## Room Is The Source Of Truth` — the shape: the UI observes a local `Flow`; the network is an updater that writes into the database, never something the UI reacts to directly. The consequences worth naming — the list survives a cold start with no network, a failed refresh leaves the last-known-good rows in place, and there is exactly one place that decides what the UI sees.

`## Three Layers, Two Mappers` — DTO, entity, domain, and where each mapper lives. The DTO-to-entity mapper belongs beside the network call; the entity-to-domain mapper beside the DAO. Neither the DTO nor the entity is ever the type a use case or a ViewModel names.

`## Refreshing`:

```kotlin
class OfflineFirstItemRepository(
    private val api: ItemApi,
    private val dao: ItemDao,
) {
    val items: Flow<List<Item>> = dao.observeAll().map { entities -> entities.map { it.toDomain() } }

    suspend fun refresh(): NetworkResult<Unit> = safeCall {
        val remote = api.getItems().items
        dao.replaceAll(remote.map { it.toEntity() })
    }
}
```

This is the same class the compose-networking skill ships from the other side, so `Item` here is that skill's `Item(id, name, status, createdAt)` and `it.toEntity()` has `ItemDto` as its receiver — `api.getItems().items` is a `List<ItemDto>`. There is no `Item.toEntity()` anywhere in this skill. Do not re-derive `safeCall` or `NetworkResult`, and do not re-explain why `refresh()` is wrapped:

> The network half of this repository — the API service, `safeCall`, and the `NetworkResult<Unit>` that `refresh()` returns — is covered by the compose-networking skill, which shows this same repository from the network side; this file owns the other half: the entity, the DAO behind `observeAll()`, the transactional `replaceAll`, and the timestamp that decides whether `refresh()` is called at all.

State that `replaceAll` is transactional for a reason: a delete followed by an insert without a transaction leaves a window where the UI observes an empty list.

`## Staleness` — `lastSyncedAt` in DataStore, read before deciding to refresh, written after a successful one. Keep it in DataStore rather than in the database so a destructive schema change does not resurrect a stale timestamp.

`## Module Shape` — one paragraph matching the layout the compose-architecture skill already documents: a data module depending on network, database and datastore modules. Do not invent a rival layout, and do not restate that skill's module rules.

> Collecting the DAO `Flow` into screen state is covered by the compose-architecture skill; holding it hot with `stateIn` is covered by the compose-async skill. Neither concern belongs in this file.

- [ ] **Step 3: Run the acceptance checks**

Run every command from Step 1.

- [ ] **Step 4: Commit**

```bash
git add skills/compose-persistence/references/offline-first.md
git commit -m "docs(persistence): offline-first repository, the networking seam"
```

---

## Task 9: references/paging-offline.md

**Files:**
- Create: `skills/compose-persistence/references/paging-offline.md`

**Interfaces:**
- Consumes: `ItemDao.pagingSource()` and the connection-transaction API (Task 2); the `PagingConfig` values and the repository-level `PagingData.map` pattern (Task 6) — **not** `ItemPagingRepository` itself, which has no mediator; `AppDatabase` (Task 1); `ItemApi`, `safeCall`, `NetworkResult` (compose-networking skill, referenced never redefined); the single-source-of-truth rationale (Task 8).
- Produces: `ItemRemoteKeys`, `ItemRemoteKeysDao`, `ItemRemoteMediator`, and `OfflineFirstItemPagingRepository(api, database)` — the local-only `ItemPagingRepository(dao)` from `paging-core.md` has no mediator and is not the class this file wires. Headings: `## The Experimental Opt-In`, `## Remote Keys`, `## initialize()`, `## load()`, `## Wiring The Pager`, `## Errors`.

- [ ] **Step 1: Verify before writing**

This file adapts the densest cluster of broken code in the whole source. The upstream `RemoteMediator` names four things that do not exist in `commonMain`, in six places: `java.util.concurrent.TimeUnit`; `System.currentTimeMillis()` twice in `load`/`initialize` and again as a remote-key property default; Android-only `withTransaction`; and Retrofit's `HttpException`. Do not port it. Confirm the multiplatform replacements against their own references — a `kotlin.time` clock for the timestamp, `kotlin.time.Duration` for the cache window, the connection-transaction API from `schema-dao.md` for the write — and confirm the current `RemoteMediator` signature and `MediatorResult` shape against the Paging 3.5.1 reference.

- [ ] **Step 2: Acceptance checks for this task**

```bash
head -1 skills/compose-persistence/references/paging-offline.md                                  # "# Offline Paging with RemoteMediator"
grep -c 'ExperimentalPagingApi' skills/compose-persistence/references/paging-offline.md          # >= 1
grep -c 'RemoteMediator' skills/compose-persistence/references/paging-offline.md                 # >= 2
grep -c 'endOfPaginationReached' skills/compose-persistence/references/paging-offline.md         # >= 1
grep -c 'useWriterConnection' skills/compose-persistence/references/paging-offline.md            # >= 1
grep -cF 'System.currentTimeMillis' skills/compose-persistence/references/paging-offline.md      # 0
grep -cF 'TimeUnit' skills/compose-persistence/references/paging-offline.md                      # 0
grep -c 'withTransaction' skills/compose-persistence/references/paging-offline.md                # 0
grep -c 'HttpException' skills/compose-persistence/references/paging-offline.md                  # <= 1, and only in prose naming the upstream defect
grep -c 'MediatorResult' skills/compose-persistence/references/paging-offline.md                 # >= 2
wc -l skills/compose-persistence/references/paging-offline.md                                    # 150-260
```

- [ ] **Step 3: Write the file**

H1 `# Offline Paging with RemoteMediator`.

Open with the boundary, so this file does not restate Task 8:

> Why the database is the source of truth, how the DTO becomes an entity, and where the staleness stamp lives are covered by [offline-first.md](offline-first.md). This file covers only the mechanics `RemoteMediator` adds: which load types write to Room, how remote keys are stored, and how the end of pagination is derived.

`## The Experimental Opt-In` — `RemoteMediator` is `@ExperimentalPagingApi`. Every use site needs the opt-in and the API is not frozen. Say it once, up front, rather than as a footnote.

`## Remote Keys` — `ItemRemoteKeys` as its own entity, with a `@PrimaryKey` and a `lastUpdated` timestamp that `initialize()` reads, plus its DAO. The DAO uses `@Upsert`, not `@Insert(onConflict = REPLACE)` — the upstream uses the latter, which this skill's own rule forbids two files earlier. State explicitly that adding it means editing the `@Database` declaration from [room-setup.md](room-setup.md) to `entities = [ItemEntity::class, ItemRemoteKeys::class]` and bumping the version with a migration, per [migrations.md](migrations.md) — a reader who adds the entity and forgets the database declaration gets a compiler error naming neither. Then why the keys cannot live on `ItemEntity`: they describe the network's pagination, not the item, and they are cleared on a refresh while the items are replaced.

`## initialize()` — `InitializeAction.LAUNCH_INITIAL_REFRESH` versus `SKIP_INITIAL_REFRESH`, decided against the cache window with the multiplatform clock and `Duration` confirmed in Step 1.

`## load()` — the three load types in one function: REFRESH computes the first key, PREPEND generally returns `endOfPaginationReached = true` for an append-only feed, APPEND reads the last remote key. Then the write, inside a writer connection's immediate transaction: on REFRESH clear both tables first, then upsert items and keys together. State that the two writes must share a transaction, or a partially-applied page leaves keys pointing at rows that are not there.

`## Wiring The Pager` — inside `OfflineFirstItemPagingRepository`, `Pager(config = config, remoteMediator = ItemRemoteMediator(api, database), pagingSourceFactory = { database.itemDao().pagingSource() })`. Restate `config` here rather than referring to `paging-core.md`'s file-private value. The constructor overload carrying `remoteMediator` is the one annotated `@ExperimentalPagingApi` and it has no default for that parameter, so use named arguments and put `@OptIn(ExperimentalPagingApi::class)` on the declaration. and the mapping to domain applied at the repository exactly as `paging-core.md` shows. Restate in one sentence that the repository returns `Flow<PagingData<Item>>`, not `Flow<PagingData<ItemEntity>>` — the upstream wiring exposes the entity and that is the defect this skill's boundary rule exists to stop.

`## Errors` — a failed load becomes `MediatorResult.Error(e)`. Do not classify the exception here:

> `MediatorResult.Error` needs a failure to report, and the classification that produces one — including why `kotlinx.io.IOException` is the only `IOException` nameable in `commonMain` — is covered by the compose-networking skill; this file only says which load types write to Room and how `endOfPaginationReached` is derived.

Then one prose sentence, the only place `HttpException` may appear: the upstream source catches Retrofit's `HttpException` here, which this library has no import for because Retrofit is excluded by stance.

- [ ] **Step 4: Run the acceptance checks**

Run every command from Step 2. The three zero-counts are the point of this task — a nonzero result means the upstream code was ported rather than adapted.

- [ ] **Step 5: Commit**

```bash
git add skills/compose-persistence/references/paging-offline.md
git commit -m "docs(persistence): RemoteMediator, rewritten for commonMain"
```

---

## Task 10: references/testing.md

**Files:**
- Create: `skills/compose-persistence/references/testing.md`

**Interfaces:**
- Consumes, by exact name: `AppDatabase`, `createAppDatabase(builder)` and the per-source-set `.setDriver(...)` shape (Task 1); `ItemEntity`, `ItemDao.observeAll()`/`replaceAll()`, `ItemEntity.toDomain()` (Task 2); `SETTINGS_FILE`, `settingsPath()`, `createSettingsStore(producePath)`, `SettingsRepository` (Task 3); `ItemDao.pagingSource()` and `ItemPagingRepository.pagedItems()` (Task 6). Fixtures use these names unchanged.
- Produces: nothing later tasks depend on. Headings: `## A Real Database Per Test`, `## A Real DataStore Per Test`, `## Testing a PagingSource`, `## Testing the Paged Flow`.

- [ ] **Step 1: Verify before writing**

Confirm whether `paging-testing`'s `TestPager` and `asSnapshot` are usable from `commonTest` on every target this skill claims, and confirm the Room 3 signature for an in-memory database builder — the upstream writes `Room.inMemoryDatabaseBuilder<AppDatabase>()` in the Android shape and this skill needs the multiplatform one. Migration-test availability was settled in Task 4; do not re-verify it here. Write what is true. If `paging-testing`'s `TestPager` is common but `asSnapshot` is not, say so per API rather than per artifact.

- [ ] **Step 2: Acceptance checks for this task**

```bash
head -1 skills/compose-persistence/references/testing.md                              # "# Testing Persistence"
grep -c 'runTest' skills/compose-persistence/references/testing.md                    # >= 1
grep -c 'TestPager\|asSnapshot' skills/compose-persistence/references/testing.md      # >= 1
grep -c 'setDriver' skills/compose-persistence/references/testing.md                  # >= 1 — test databases need one too
grep -c 'Turbine\|turbine' skills/compose-persistence/references/testing.md           # >= 1
grep -c 'MigrationTestHelper' skills/compose-persistence/references/testing.md        # 0 — it belongs to migrations.md, exactly one home
grep -cF 'java.io.File' skills/compose-persistence/references/testing.md             # 0 — the upstream test fixture uses it and the JVM-only create() overload
grep -ic 'hilt' skills/compose-persistence/references/testing.md                      # 0
grep -c 'verify latest' skills/compose-persistence/references/testing.md              # 0 — no version pins in this file; the async skill owns the test-library pins
wc -l skills/compose-persistence/references/testing.md                                # 150-260
```

- [ ] **Step 3: Write the file**

H1 `# Testing Persistence`.

`## A Real Database Per Test` — build an `AppDatabase` against a temporary file or an in-memory instance, with an explicit `setDriver(...)` — test databases are not exempt from the gate. Close it in teardown. State the isolation rule: one database instance per test, over a path unique to that test, or the tests reproduce the duplicate-instance failure the skill warns about.

`## A Real DataStore Per Test` — the same shape for `DataStore`: a unique temp path per test, and an explicit reason — sharing one path across tests is exactly the duplicate-instance bug, and it surfaces as an `IllegalStateException` on the *second* test's first read, which reads as flakiness rather than as a fixture error.

`## Testing a PagingSource` — a direct `load()` call with a `LoadParams.Refresh`, asserting the returned `LoadResult.Page`, its data, and its keys.

`## Testing the Paged Flow` — `TestPager` and `asSnapshot` in the availability Step 1 confirmed, asserting the list a consumer would see after a refresh and an append.

Assertions on a DAO `Flow` use Turbine, but this file does not re-teach it and does not pin its version:

> The Turbine API used below, and `runTest`'s virtual-time behaviour, are covered by the compose-async skill; testing a ViewModel's event, state and effect cycle is covered by the compose-architecture skill. This file covers only what a real database and a real file add to those: instance isolation, temporary paths, and an explicit driver.

Migration testing is not here: say in one line that it lives in `migrations.md`, without naming the helper class — that name belongs to exactly one file. Also warn off the upstream test fixture, which builds its `DataStore` with `java.io.File` and the JVM-only `create()` overload; a `commonTest` fixture uses the same `createWithPath` shape `datastore.md` defines.

- [ ] **Step 4: Run the acceptance checks**

Run every command from Step 2.

- [ ] **Step 5: Commit**

```bash
git add skills/compose-persistence/references/testing.md
git commit -m "docs(persistence): real-database and real-file tests"
```

---

## Task 11: SKILL.md

**Files:**
- Create: `skills/compose-persistence/SKILL.md`

**Interfaces:**
- Consumes: all ten references. Every one must be named by at least one Core Rules pointer — an invariant every shipped skill holds.

- [ ] **Step 1: Acceptance checks for this task**

```bash
grep -c '^name: compose-persistence' skills/compose-persistence/SKILL.md   # 1
grep -c '^description: Use when' skills/compose-persistence/SKILL.md       # 1
grep -c '^# Compose Multiplatform Persistence' skills/compose-persistence/SKILL.md   # 1  (the H1 follows the frontmatter; head -1 prints ---)
grep -c 'HARD-GATE' skills/compose-persistence/SKILL.md                    # 2 (open + close tag)
grep -c '## Checklist' skills/compose-persistence/SKILL.md                 # 1
grep -c '## Core Rules' skills/compose-persistence/SKILL.md                # 1
grep -c '## Red Flags — STOP' skills/compose-persistence/SKILL.md          # 1  (em dash is U+2014)
grep -c 'Quick Routing' skills/compose-persistence/SKILL.md                # 0
grep -ic 'sqldelight' skills/compose-persistence/SKILL.md                  # >= 1 — the stance, only here
grep -c 'paging-runtime' skills/compose-persistence/SKILL.md               # 2 — the Core Rules paging pointer and the Red Flags row. It is NOT a gate; the spec demoted it
grep -c 'HttpException' skills/compose-persistence/SKILL.md                # 1 — Red Flags row 9
grep -ic 'hilt' skills/compose-persistence/SKILL.md                        # 0

# every reference is reachable from a Core Rules pointer
for r in room-setup schema-dao migrations room2-to-room3 datastore paging-core paging-ui paging-offline offline-first testing; do
  printf '%s: ' "$r"; grep -c "references/$r.md" skills/compose-persistence/SKILL.md
done
# every line must print >= 1

python3 scripts/check_skill.py compose-persistence   # must pass fully now
```

- [ ] **Step 2: Write the frontmatter and intro**

```markdown
---
name: compose-persistence
description: Use when adding or changing local storage in a Compose Multiplatform app — a Room 3 database, DAOs and migrations, DataStore settings, Paging 3 lists, or an offline-first repository backed by a local database.
---

# Compose Multiplatform Persistence
```

Intro, two short paragraphs. First: the role split — relational data and queries go to Room 3, key-value and typed settings to DataStore, large lists to Paging 3; `WHERE`, `JOIN`, or more than roughly a hundred entries means Room, not DataStore. Second, the stance and its one alternative:

> Room 3 is the single local-database default here. SQLDelight is the right call for two projects and only two: one whose targets include `iosX64`, `macosX64`, `mingwX64`, `tvosX64`, or `watchosX64`, which Room 3 no longer publishes, and one that needs a dialect other than SQLite. Neither is this skill's subject.

- [ ] **Step 3: Write the HARD-GATE — six items**

Write them in the imperative voice the shipped skills use. Content verbatim from the spec's HARD-GATE section:

1. DAO functions compiled for a non-Android target are `suspend`, return `Flow`, or return a `@DaoReturnTypeConverters`-registered type — non-abstract `@Transaction` methods included. Quote the compiler error. Note the `androidMain` exemption.
2. Every `RoomDatabase.Builder` ends in `.setDriver(...)`, every platform, in-memory test databases included; every `commonMain` `@Database` carries `@ConstructedBy(...)`. Quote the runtime error.
3. ONE instance per storage file, DI singleton — one `RoomDatabase` per database file, one `DataStore` per preferences file. Name both failure modes: DataStore throws on first read or write, Room throws nothing and stops invalidating.
4. Every `@Database(version = N)` bump ships a `Migration` or an `@AutoMigration`; `fallbackToDestructiveMigration()` deletes data and is acceptable only on a fully re-fetchable database, declared with a comment.
5. NEVER let a storage type escape the data layer: `@Entity`, `@DatabaseView`, an `@Embedded`/`@Relation` holder, a `@ColumnInfo` projection, or a raw `Preferences`.
6. `PagingData`, and the `Flow` that carries it, never lives in the state class. Quote the double-collection error.

- [ ] **Step 4: Write the Checklist**

Lead with `Create a todo for each item and complete them in order:`, then the six items from the spec — read the existing persistence code and confirm the target set web-first; identify which concern the change touches; apply the Core Rules for it; load the reference the rule points at; check the result against the Red Flags table; verify the build resolves for every declared target and no storage type appears above the data layer.

- [ ] **Step 5: Write the Core Rules**

Nine `###` sections, one per numbered Core Rule in the spec's Core Rules list, each ending in an inline pointer in the repo format:

```
→ <what you get>: [references/room-setup.md](references/room-setup.md)
```

Rule 9 carries two pointers, to `testing.md` and `offline-first.md`. Rule 2 also points at `paging-core.md` for the converter clause. Rule 6 also points at `offline-first.md` where the boundary is worked. Confirm with the loop in Step 1 that all ten files are named.

Include the demoted rules inside the rule they belong to rather than as new sections: the `-core` DataStore artifacts inside the one-instance rule; the `paging-runtime` ban inside the paging data-layer rule; the Room dispatcher exception inside the schema-and-query rule.

- [ ] **Step 6: Write the Red Flags — STOP table**

These nineteen rows, in this order. Rows that mirror a gate are already written as the observable symptom rather than the rule; keep them that way. Do not add an `allowMainThreadQueries` row — it is deliberately deleted, because gate 1 already forbids any blocking DAO function in a non-Android source set, so the row cannot describe reachable behaviour.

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
| `androidx.datastore:datastore-preferences` or `:datastore` in `commonMain` | `-preferences-core` / `-core` are the commonMain artifacts and the only ones publishing wasmJs |
| `androidx.paging:paging-runtime` (or `-guava`/`-rxjava*`) in `commonMain` | Android AAR, no KMP publication — `paging-common` + `paging-compose` + `paging-testing` |
| `paging-compose` unresolved on the JVM target | It publishes a `desktop` variant, not `jvm` |
| `Flow<PagingData<SomeEntity>>` in a ViewModel signature | `pagingData.map { it.toDomain() }` at the repository, before `cachedIn` |
| `PagingData`, or its `Flow`, as a property of the state class | Its own property on the state holder; a replayed `PagingData` throws on the second collector |
| A pager flow with no `cachedIn(viewModelScope)`, or `.map`/`.filter` after it | `cachedIn` last — transformations after it are silently dropped on a cache hit |
| A `pagingSourceFactory` returning a cached instance, or `combine(...)` over `Flow<PagingData>` | A new `PagingSource` per invocation; combine the parameters, then `flatMapLatest` |

- [ ] **Step 7: Run the acceptance checks**

Run every command from Step 1, including the ten-file loop and `check_skill.py compose-persistence`, which must now pass completely.

- [ ] **Step 8: Commit**

```bash
git add skills/compose-persistence/SKILL.md
git commit -m "docs(persistence): the router"
```

---

## Task 12: Housekeeping and cross-skill edits

**Files:**
- Modify: `README.md:18`, `README.md:22`
- Modify: `.claude/skills/start-default-session/SKILL.md:73`, `:87`, `:97`
- Modify: `CLAUDE.md` (stance table, corrections list)
- Modify: `skills/compose-networking/references/data-layer.md:125`
- Modify: `skills/compose-networking/references/auth-realtime.md:102`
- Modify: `skills/compose-async/references/dispatchers-scopes.md` (insert after the Main-Safe Rule)
- Modify: `skills/compose-dependencies/references/coordinates.md:214`, `:216`, and the two `room-runtime/2.8.4` example URLs
- Modify: `tests/test_check_skill.py:201` and its negative fixture name

- [ ] **Step 1: README**

Add the row after the `compose-dependencies` row. The check matches the literal string `](skills/compose-persistence/SKILL.md)`, so no `./` prefix:

```markdown
| [compose-persistence](skills/compose-persistence/SKILL.md) | Local storage: Room 3 database and DAOs, DataStore settings, Paging 3, offline-first repositories |
```

Then remove `persistence` from the Roadmap sentence, leaving: "Additional domains will be added as separate skills: UI, animation, cross-platform, performance, testing, and build."

- [ ] **Step 2: Coverage table**

In `.claude/skills/start-default-session/SKILL.md`:

- line 73: `18 consumed, 2 excluded by stance, 20 remaining` becomes `23 consumed, 2 excluded by stance, 15 remaining`. Check: 23 + 2 + 15 = 40.
- line 87: the Persistence row becomes — **the ✅ is mandatory, `check_coverage` reads nothing else**:

```markdown
| Persistence | `compose-persistence` ✅ | room-database, datastore, paging, paging-offline, paging-mvi-testing |
```

- line 97: `Shipped skills carry 4–7.` becomes `Shipped skills carry 4–10.` Leaving it would hand the next author a false size norm.

- [ ] **Step 3: CLAUDE.md — stance row**

Append to the skill stances table:

```markdown
| `compose-persistence` | **Room 3 (`androidx.room3`, package `androidx.room3.*`) is the single local-database default.** SQLDelight is named once, in the router intro, as the right call for the targets Room 3 dropped (`iosX64`/`macosX64`/`mingwX64`/`watchosX64`) or a non-SQLite dialect — otherwise excluded. DataStore for key-value and typed settings; Paging 3 for large lists. **SharedPreferences is excluded** (Android-only) and appears only as a migration path. |
```

- [ ] **Step 4: CLAUDE.md — corrections list**

Append three entries to "Corrections to the upstream source (do not regress these)", in the voice of the existing entries. The upstream *coordinates* are deliberately not among them: the source pins nothing (it writes `<latest>`), and `androidx.room:room-runtime` is a real, current, KMP-capable artifact — choosing `androidx.room3` is a stance and lives in the table above.

1. **`setQueryCoroutineContext(Dispatchers.IO)` breaks a Room build that reaches JS or Wasm.** `room3-runtime` publishes `js` and `wasmJs`, so the `commonMain` builder is compiled for targets where `Dispatchers.IO` does not exist — the general `Dispatchers.IO` correction above, in the one API the source hardcodes it in. Corollary: a repository must not wrap a DAO call in `withContext(ioDispatcher)`; Room already dispatches its own queries, so the wrapper is redundant and reintroduces the same non-portable dispatcher.
2. **A typed `DataStore<T>` serializer in `commonMain` is okio-based, not `java.io`.** The source's serializer takes `InputStream`/`OutputStream` and produces its file with `File(context.filesDir, …)` — three JVM-only types, and a `context` not in scope, inside a section presented as multiplatform. Re-derive from the official KMP guide rather than porting the JVM shape.
3. **The upstream Paging files do not compile in `commonMain`.** The `RemoteMediator` reaches for `java.util.concurrent.TimeUnit` and `System.currentTimeMillis()` — twice in `load`/`initialize`, and again as a remote-key property default that is easy to miss — wraps its writes in Android-only `withTransaction`, which the source's own Room file already calls unavailable in KMP, and catches Retrofit's `HttpException`, a type this library has no import for. The plain `PagingSource` catches `HttpException` too, and the testing file constructs a bare `IOException`.

- [ ] **Step 5: Close the compose-networking deferral**

`skills/compose-networking/references/data-layer.md:125` currently reads "…is out of scope for this skill and belongs to a future persistence skill — it is shown here only to place the network boundary:". Replace "belongs to a future persistence skill" with "is covered by the compose-persistence skill". This is the one "future skill" deferral in the repo, and `start-default-session`'s gap grep looks for exactly that phrasing.

- [ ] **Step 6: Fix the SharedPreferences mention**

`skills/compose-networking/references/auth-realtime.md:102` reads "Implement with DataStore, encrypted SharedPreferences, or Keychain depending on platform." It is the only approving mention of `SharedPreferences` left in the repo. Replace with a sentence naming a typed `DataStore` in `commonMain` or the platform keystore where one exists, saying that Android-only `SharedPreferences` is not a target for new code, and pointing in prose at the compose-persistence skill for the flavour and the file location.

- [ ] **Step 7: Carve out the Room exception in compose-async**

Insert after the Main-Safe Rule section in `skills/compose-async/references/dispatchers-scopes.md`. Without this, two shipped skills give opposite instructions for the same line of code:

```markdown
One exception, in the direction this rule usually protects: a library that
already owns its own dispatching needs no wrapper. Room runs suspend DAO
functions and `Flow` queries on the database's own query coroutine context,
whose default is the platform IO dispatcher, so `withContext(ioDispatcher) {
dao.getAll() }` buys nothing and names a JVM/Native-only dispatcher in code
that Room itself compiles for JS and Wasm. Wrap your own suspend functions,
not a Room DAO — see the compose-persistence skill.
```

- [ ] **Step 8: Update coordinates.md — two rows, not four**

In `skills/compose-dependencies/references/coordinates.md`:

- line 214: replace the `androidx.room:room-runtime` / `2.8.4` row with `androidx.room3:room3-runtime` / `3.0.2` and its actual target list — iOS arm64 and simulator arm64, macOS arm64, Linux x64 and arm64, tvOS arm64 and simulator arm64, watchOS arm32/arm64/device arm64/simulator arm64. Keeping the old row would leave the repo's worked example of correct classification pointing at the group this skill bans.
- line 216: bump `androidx.paging:paging-common` from `3.5.0` to `3.5.1` **and correct its target list** — 3.5.1 publishes `mingwX64` but none of `iosX64`, `macosX64`, `tvosX64`, `watchosX64` — verified from `paging-common-3.5.1.module`. A version bump that leaves the old target list is the exact defect this table exists to prevent.
- lines 215 and 217 — **no edit.** `androidx.datastore:datastore-preferences 1.2.1` and `androidx.sqlite:sqlite 2.7.0` are both current, and `room3-runtime:3.0.2` requires `androidx.sqlite:2.7.0` exactly.
- the two example URLs pointing at `room-runtime/2.8.4` move to their `room3-runtime/3.0.2` equivalents.
- the sentence dating the whole table to a single day is reconciled with the rows re-verified today — either re-verify every row and change the date once, or add per-row dates. Do not leave a mixed-date table under a single-date claim.
- append a short note on two limits of the documented grep, which matches only `org.jetbrains.kotlin.native.target`: it cannot see Kotlin/JS or Wasm variants, so a project targeting web must read the group's `group-index.xml` alongside the `.module` fetch; and an absent target is as load-bearing as a present one, since Room 3 publishing no `iosX64`, `macosX64`, `mingwX64`, `tvosX64` or `watchosX64` is precisely what makes SQLDelight the alternative rather than the upgrade being mechanical.

- [ ] **Step 9: Update the check_skill tests**

`tests/test_check_skill.py` has a docstring reading "The six merged skills are the regression corpus." It becomes seven.

The same file uses `compose-persistence` as the name of a **negative** fixture — a skill that is deliberately still in the Roadmap and still "not built" in the Coverage fixture. That name is about to belong to a shipped skill, so rename it to `compose-unbuilt`. **Rename it in three places at once, or the suite goes red:** the skill argument, the `persistence` entry inside `README_FIXTURE`'s Roadmap sentence, and the `| Persistence | not built |` row inside `COVERAGE_FIXTURE`. Renaming only the argument makes `check_readme` derive the domain `unbuilt`, which the fixture Roadmap does not contain, so the check passes and the test's `assertFalse` fails. Run the suite before committing.

- [ ] **Step 10: Run the full check suite**

```bash
python3 scripts/check_skill.py --all
python3 -m pytest tests/test_check_skill.py -q
```

Both must pass. `--all` has been failing since Task 11 created `SKILL.md`; this is the step where it goes green.

- [ ] **Step 10b: Verify this task's own edits**

`check_skill.py --all` covers only the README and the Coverage table. Everything else in this task is unverified without these:

```bash
grep -rc 'future persistence skill' skills/                                                     # 0
grep -c 'compose-persistence skill' skills/compose-networking/references/data-layer.md          # 1
grep -ic 'sharedpreferences' skills/compose-networking/references/auth-realtime.md              # >= 1, and every occurrence naming it as NOT a target for new code
grep -c 'compose-persistence' skills/compose-async/references/dispatchers-scopes.md             # 1
grep -cF 'androidx.room:room-runtime' skills/compose-dependencies/references/coordinates.md     # 0
grep -cF 'androidx.room3:room3-runtime' skills/compose-dependencies/references/coordinates.md   # >= 1
grep -cF '3.5.0' skills/compose-dependencies/references/coordinates.md                          # 0
grep -c 'compose-persistence' CLAUDE.md                                                         # >= 1
grep -c 'compose-persistence' README.md                                                         # 1
grep -c 'compose-persistence' .claude/skills/start-default-session/SKILL.md                     # 1
grep -c '4–10' .claude/skills/start-default-session/SKILL.md                                    # 1
grep -c '23 consumed' .claude/skills/start-default-session/SKILL.md                             # 1
```

- [ ] **Step 11: Repository-wide cross-link resolution**

Scope it to the skill trees. A repo-wide sweep is not usable here: run over `find .` it reports about 130 pre-existing `BROKEN:` lines from `CLAUDE.md`, every earlier plan, and this plan and spec themselves, all of which contain illustrative markdown links that were never meant to resolve.

```bash
broken=$(mktemp)
while IFS= read -r src; do
  dir=$(dirname "$src")
  grep -oE '\]\([^)]+\.md[^)#]*' "$src" | sed -E 's/^\]\(//' | while read -r target; do
    case "$target" in http*) continue ;; esac
    [ -f "$dir/$target" ] || echo "BROKEN: $src -> $target" | tee -a "$broken"
  done
done < <(find skills .claude/skills -name '*.md')
[ -s "$broken" ] || echo "ALL LINKS RESOLVE"
```

Expected: `ALL LINKS RESOLVE`, no `BROKEN:` lines. The temp file is used because the inner loop runs in a subshell, where a plain `fail=1` is discarded — the version that sets a variable prints its success line even when links are broken.

- [ ] **Step 12: Whole-skill invariant sweep**

```bash
grep -ric 'hilt' skills/compose-persistence/                          # 0 for every file
grep -rc 'HttpException' skills/compose-persistence/                  # exactly 2, both prose: SKILL.md Red Flags row 9, paging-offline.md's what-the-source-got-wrong sentence. 0 in any catch
grep -ric 'allowMainThreadQueries' skills/compose-persistence/        # 0
grep -rnE 'TBD|TODO|FIXME|similar to the above' skills/compose-persistence/   # no output
grep -rc 'paging-runtime' skills/compose-persistence/                 # SKILL.md 2, paging-core.md 1, others 0
grep -ric sqldelight skills/compose-persistence/references/           # 0
grep -rlF 'androidx.room:' skills/compose-persistence/                # only room2-to-room3.md
ls skills/compose-persistence/references/ | wc -l                     # 10
wc -l skills/compose-persistence/references/*.md                      # each 150-260, except room2-to-room3.md at 120-220
```

Note: the placeholder grep must **not** carry `-i`. The repo's own suggested form does, and it false-positives on the mandatory "Create a todo for each item" checklist line in every shipped skill. `check_skill.py`'s own `PLACEHOLDERS` tuple is case-sensitive.

- [ ] **Step 13: Commit**

```bash
git add README.md CLAUDE.md .claude/skills/start-default-session/SKILL.md \
        skills/compose-networking/references/data-layer.md \
        skills/compose-networking/references/auth-realtime.md \
        skills/compose-async/references/dispatchers-scopes.md \
        skills/compose-dependencies/references/coordinates.md \
        tests/test_check_skill.py
git commit -m "docs: index compose-persistence and reconcile the shipped skills"
```

---

## Final Review

After Task 12, run a whole-branch review before opening the pull request. Verify against the spec at `docs/superpowers/specs/2026-08-21-compose-persistence-skill-design.md`:

- All ten references exist, each 150–260 lines except `room2-to-room3.md` at 120–220, and every one is named by at least one Core Rules pointer.
- The six HARD-GATE items match the spec word for word in substance. Pointers live on the Core Rules, not on the gate items — check that every gate has a Core Rule that covers it.
- The Red Flags table has nineteen rows and no `allowMainThreadQueries` row.
- Shared example names are identical across files — `Item`, `ItemStatus`, `ItemEntity`, `ItemDao`, `observeAll`, `replaceAll`, `pagingSource`, `ItemEntity.toDomain`, `ItemDto.toEntity`, `AppDatabase`, `AppDatabaseConstructor`, `ItemRemoteKeys`, `OfflineFirstItemRepository`, `ItemPagingRepository`, `OfflineFirstItemPagingRepository`, `SettingsRepository`, `ItemFilter` — and `Item`, `ItemStatus`, `observeAll`, `replaceAll` and `OfflineFirstItemRepository` match `compose-networking/references/data-layer.md` field for field. There is no `Item.toEntity()` anywhere.
- Exactly one `ItemDao` declaration exists in the skill, in `schema-dao.md`; `paging-core.md` adds a function to it in prose rather than reprinting the interface.
- Every one of the seven open "facts to verify" was actually verified against an official page, and what was written matches. Where a fact turned out unavailable or different, the file says so rather than documenting a guess. Fact 4 is settled in the Global Constraints and needs no file to record it.
- No file mentions Hilt, Retrofit types, `allowMainThreadQueries`, `withTransaction` as usable, or `SharedPreferences` outside the Android-only section.
- Every `.md` link resolves inside the skill; cross-skill references are prose.
- Every dependency block carries a `verify latest` comment naming the URL checked.
- `check_skill.py --all` and `pytest tests/test_check_skill.py` both pass.

Then:

```bash
git checkout -b compose-persistence-skill 2>/dev/null || git checkout compose-persistence-skill
git push -u origin compose-persistence-skill
gh pr create --title "Add compose-persistence skill" --body "$(cat <<'EOF'
Seventh skill in the library: local storage for Compose Multiplatform.

Room 3 (androidx.room3) is the committed default, with DataStore for settings
and Paging 3 for large lists. Ten references split by task: setup and drivers,
schema and DAOs, migrations, the Room 2 port, DataStore, paging sources,
paging in the UI, offline paging, the offline-first repository, and testing.

Closes the hole compose-networking left open — its data-layer.md deferred
ItemDao and the entities to "a future persistence skill", and that deferral is
now a pointer to this one.

The upstream source is Room 2.x throughout and carries a dense cluster of code
that does not compile in commonMain: a RemoteMediator naming TimeUnit,
System.currentTimeMillis, Android-only withTransaction and Retrofit's
HttpException, and a typed DataStore serializer built on InputStream and
java.io.File. All of it was re-derived rather than ported, and the three
corrections are recorded in CLAUDE.md.

Spec: docs/superpowers/specs/2026-08-21-compose-persistence-skill-design.md
Plan: docs/superpowers/plans/2026-08-21-compose-persistence-skill.md

🤖 Generated with [Claude Code](https://claude.com/claude-code)
EOF
)"

# after review approval
gh pr merge --merge --delete-branch
```
