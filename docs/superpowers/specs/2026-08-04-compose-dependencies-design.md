# Design: compose-dependencies Skill

**Date:** 2026-08-04
**Status:** Approved
**Author:** citytexi

## Summary

Sixth skill in the Compose Multiplatform skills library: `compose-dependencies`,
covering how to name, pin, verify, and repair the library coordinates and
versions of a Compose Multiplatform project. It follows the conventions in
`CLAUDE.md`: a strong-enforcement `SKILL.md` router plus focused `references/`,
auto-triggering, inline contextual pointers, no Quick Routing table.

Unlike the five shipped skills, this one is not adapted from a Meet-Miyani
upstream reference. It answers a failure the other skills cause: an agent reads
Android/Jetpack documentation, writes the coordinate and version it finds there,
and produces a project that either does not resolve, does not compile, or
silently pins a set that is older than what the project's Compose Multiplatform
release already ships.

## The problem

Compose Multiplatform is not a wrapper around Jetpack Compose — it is a
republication of it. Each Compose Multiplatform release is cut from a Jetpack
Compose release commit, stabilized across platforms, and shipped 1–3 months
later under different coordinates. Three consequences drive every rule in this
skill:

1. **The version numbers do not match.** Compose Multiplatform 1.11.1 is built
   on Jetpack Compose 1.11.2. Reading "1.11" off one and writing it on the other
   is wrong in both directions.
2. **The coordinates do not match.** `androidx.compose.material3:material3` is
   the Android artifact. Common code reaches the same API through the
   `compose.material3` Gradle accessor or, for the mirrored Jetpack libraries,
   through an `org.jetbrains.androidx.*` coordinate.
3. **The API surface lags.** An API documented on developer.android.com as
   "added in 1.12" does not exist in a project on Compose Multiplatform 1.11.1,
   no matter how the dependency is written.

The two failures the user reports are both downstream of this: versions that
conflict with each other, and versions pinned conservatively low so that
features already stable in the project's own Compose Multiplatform release
cannot be used.

## Stance

**The Dependencies section of the Compose Multiplatform release notes is the
single source of truth for a coordinated version set.** Jetpack and Android
documentation is the source for *how an API is used*, never for *whether it is
available* or *what version to pin*.

Every version in a Compose Multiplatform project is derived from one anchor —
the Compose Multiplatform release the project is on — not chosen per library.

## Scope

**In scope:**

- Coordinate translation: the three coordinate layers, and a decision procedure
  for classifying any Jetpack library into one of them (or as Android-only).
- Version locking: deriving the full coordinated set from a Compose
  Multiplatform release, the Kotlin floor rules, and the resulting
  `libs.versions.toml`.
- Conflict diagnosis and repair: telling a version problem from a coordinate
  problem, reading Gradle resolution, and the narrow cases for `strictly` and
  `resolutionStrategy`.
- API availability: deciding whether a documented API exists in the project's
  Compose Multiplatform release, and what to do when it does not.

**Out of scope** — owned by the planned build skill (`gradle-build`,
`ci-cd-distribution` upstream references): Gradle mechanics. Convention
plugins, target declaration, source-set wiring, packaging, signing,
distribution, CI. This skill decides *which coordinate and which version*; the
build skill decides *how the build is structured*.

Also out of scope: publishing your own multiplatform library to Maven Central.
That is a distribution concern, not a consumption concern.

## Skill structure

```
skills/compose-dependencies/
├── SKILL.md
└── references/
    ├── coordinates.md
    ├── version-lock.md
    ├── conflicts.md
    └── api-availability.md
```

### SKILL.md

Frontmatter `name: compose-dependencies`. `description:` starts with "Use
when …" and names the triggering symptoms explicitly, so the skill fires on
"add a library", "bump versions", "unresolved reference", "version conflict",
and "NoSuchMethodError" without the user naming the skill.

`<HARD-GATE>`:

- Never pin a version read from Android/Jetpack documentation or from a
  Jetpack release page. Derive it from the Compose Multiplatform release the
  project is on.
- Never write an `androidx.compose.*`, `androidx.navigation.*`,
  `androidx.lifecycle.*`, or `androidx.savedstate.*` coordinate in a
  `commonMain` dependency block.
- Never invent a version. Every pin traces to a Compose Multiplatform release
  page or to the artifact's `maven-metadata.xml`, and carries a
  `// verify latest` comment with the URL that was checked.

`## Checklist` — one todo per item, in order:

1. Determine the project's Compose Multiplatform version and Kotlin version.
2. Read that release's Dependencies section; write down the coordinated set.
3. Classify each library you need into a coordinate layer.
4. Confirm the Kotlin floor for the project's targets.
5. Write the version catalog with traceable pins.
6. Verify: Gradle sync, then the `dependencies` task on the resolved
   configuration.

`## Core Rules` — each ending in an inline contextual pointer to the reference
that carries the detail.

`## Red Flags — STOP` — smell/fix table. Rows include: a version number copied
from developer.android.com; an `androidx.compose` coordinate in `commonMain`;
two libraries in the catalog whose versions came from different Compose
Multiplatform releases; a pin with no `// verify latest`; `resolutionStrategy`
used to paper over a coordinate mistake; an `Unresolved reference` "fixed" by
downgrading an unrelated library.

### references/coordinates.md

Answers: *what is this library called in a Compose Multiplatform project?*

The three layers:

1. **Compose Gradle plugin accessors** — `compose.runtime`,
   `compose.foundation`, `compose.material3`, `compose.ui`, `compose.animation`,
   `compose.components.resources`, and the desktop accessors. The plugin
   resolves these per target through Gradle Module Metadata: the Android target
   gets `androidx.compose.material3:material3`, other targets get
   `org.jetbrains.compose.material3:material3`. No version is written by hand —
   the Compose Multiplatform plugin version supplies it. This is why an accessor
   is the correct default and an explicit Compose coordinate is a smell.
2. **JetBrains-mirrored Jetpack libraries** — the `org.jetbrains.androidx.*`
   group. Lifecycle, ViewModel, Navigation, Navigation 3, SavedState, Window
   Manager. Declared explicitly in the version catalog with a version taken from
   the Compose Multiplatform release notes. Platform artifacts carry target
   suffixes (`navigation-compose-uikitarm64`,
   `navigation-runtime-iossimulatorarm64`); the unifying coordinate
   (`org.jetbrains.androidx.navigation:navigation-compose`) is what common code
   depends on, and Gradle Module Metadata redirects the Android target back to
   Google's `androidx.navigation:navigation-compose`.
3. **Google-published multiplatform Jetpack libraries** — libraries Google ships
   as KMP artifacts under their original `androidx.*` coordinates. Room,
   DataStore, Paging, SQLite, Collection, Annotation. Here `androidx.*` in
   `commonMain` is correct, which is exactly why the blanket "never write
   androidx" heuristic fails and a classification procedure is needed.

Plus a fourth outcome: **Android-only**, with no common-code path — the library
belongs in `androidMain` behind an `expect`/`actual` or a DI-injected interface.

The classification procedure is a decision tree with a verifiable step at each
node, not a memorized list: check the Compose Multiplatform release notes, then
check for an `org.jetbrains.androidx` group on Maven Central, then check whether
Google's artifact publishes KMP Gradle Module Metadata (`.module` file listing
non-JVM variants), then conclude Android-only. Memorized lists go stale; the
procedure does not. Named examples are labeled as examples verified on a stated
date, not as the list.

### references/version-lock.md

Answers: *which version numbers go in the catalog?*

- The anchor: pick the Compose Multiplatform release first. Everything else is
  read off its release page's Dependencies section, which lists the coordinated
  set that release was tested against. For v1.11.1 that set is: Jetpack Compose
  base 1.11.2, Lifecycle 2.11.0-beta01, Navigation 2.9.2, Navigation3 1.1.1,
  Material3 1.11.0-alpha07, Material3 Adaptive 1.3.0-alpha07, SavedState 1.4.0,
  WindowManager Core 1.5.1. Shown as a worked example with its verification
  date, not as a table to trust.
- Pre-release versions in that set are not a mistake to be "cleaned up".
  `2.11.0-beta01` is what the release was built against; replacing it with
  `2.11.0` because it looks tidier is how conflicts are introduced.
- Kotlin floors. The compatibility page states: the latest Compose
  Multiplatform is always compatible with the latest Kotlin; since Compose
  Multiplatform 1.8.0 (full K2 transition) use at least Kotlin 2.1.0, depend
  only on libraries compiled against at least Kotlin 2.1.0, and upgrade to
  Kotlin 2.2.20 for targets with rapidly evolving support (iOS and web). The
  Compose Compiler Gradle plugin must be applied at the same version as the
  Kotlin Multiplatform plugin.
  **Implementation note:** these floors move with each release and a secondary
  source seen during design named higher figures for native and Wasm. The
  implementer must re-read the compatibility page and the target release's
  "What's new" page at write time and record what they actually say, with the
  date checked. Do not copy the numbers in this spec forward without that check.
- The resulting `libs.versions.toml`, written out in full: a `compose` version
  for the plugin, one version key per mirrored library, accessor usage in the
  build file for Compose artifacts, and a `// verify latest` comment carrying
  the exact URL checked for each pin.
- Verification commands: fetching `maven-metadata.xml` for a coordinate to
  confirm a version exists, and where each release page lives.
- Bumping: change the anchor, re-read the Dependencies section, move the whole
  set. Never bump one mirrored library alone.

### references/conflicts.md

Answers: *it is broken — what kind of broken?*

- The first fork: is this a coordinate problem or a version problem?
  `Unresolved reference` on an import in `commonMain` while the same import
  works in `androidMain` is a coordinate problem; adjusting versions cannot fix
  it. A Gradle message naming two versions of the same module is a version
  problem.
- Reading Gradle's resolution output: the `dependencies` task scoped to a
  resolvable configuration, and `dependencyInsight` to find who pulls in a
  conflicting version.
- Why Gradle's default conflict resolution (highest version wins) is dangerous
  in this setting: it can silently promote a mirrored Jetpack library past the
  version the project's Compose Multiplatform release was built against,
  producing a build that resolves and then fails at runtime.
- Runtime `NoSuchMethodError` / `NoClassDefFoundError` as the signature of a
  compile-time/runtime version skew, and how to confirm it.
- When `strictly` and `resolutionStrategy` are legitimate: pinning a transitive
  mirrored library back down to the coordinated set when a third-party library
  drags it forward. And when they are not: as a workaround for a wrong
  coordinate, or to force a version the Compose Multiplatform release never
  shipped against.

### references/api-availability.md

Answers: *does this function exist in my project's Compose Multiplatform release?*

- The Compose Multiplatform → Jetpack Compose mapping table, from the official
  compatibility page, presented explicitly as a snapshot with the date it was
  read and a pointer to the live page. Rows: 1.11.1→1.11.2, 1.10.3→1.10.5,
  1.9.3→1.9.4, 1.8.2→1.8.2, 1.7.3→1.7.6, 1.7.1→1.7.5, 1.7.0→1.7.1,
  1.6.11→1.6.7, 1.6.2→1.6.4, 1.5.12→1.5.4, 1.4.3→1.4.3, 1.3.1→1.3.3,
  1.2.1→1.2.1, 1.1.1→1.1.0, 1.0.1→1.1.0-beta02.
- The 1–3 month lag and the release process it comes from: Jetpack release
  commit as base, platform support added, stabilization, release. This is why
  "the Android docs say it exists" is not evidence.
- The procedure: map your Compose Multiplatform version to its Jetpack Compose
  base, then compare against the "added in" version in the Android API
  reference. If the API is newer than the base, it is not in your project.
- Two additional traps: an API can exist in the mirrored artifact but be
  Android-only inside it (annotated or actual-only on Android), and an API can
  exist on the Jetpack side but not be part of what JetBrains republished.
  Checking the Compose Multiplatform "What's new" page for the release settles
  both faster than reading source.
- What to do when it does not exist: wait for the next Compose Multiplatform
  release, move to a Compose Multiplatform dev build from the
  `compose-dev` repository (`https://redirector.kotlinlang.org/maven/compose-dev`,
  versions like `1.8.2+dev2544`) accepting the instability, or implement the
  behavior in common code. Recommendation order given explicitly.

## Implementation plan shape

Six tasks, one per deliverable file plus a repo audit. Each ends in acceptance
greps and a commit.

1. `SKILL.md`
2. `references/coordinates.md`
3. `references/version-lock.md`
4. `references/conflicts.md`
5. `references/api-availability.md`
6. **Repo audit.** Apply the new procedure to every version pin in the five
   shipped skills and correct what it flags. Known suspect:
   `skills/compose-navigation/references/nav3-core.md:51-52` pins
   `lifecycle = "2.11.0"` and `adaptive = "1.3.0-beta02"` while Compose
   Multiplatform 1.11.1 ships Lifecycle `2.11.0-beta01` and Material3 Adaptive
   `1.3.0-alpha07`. Also review the bare
   `androidx.compose.runtime:runtime-retain` pin at
   `skills/compose-navigation/references/results-scoping.md:279`. This task both
   fixes the repo and proves the procedure works. Update the README Skills table
   and the `start-session` skill's Coverage table in the same task.

Every task adapts from the official documentation and verifies each version and
coordinate against it. No task instructs copying anything verbatim except tables
and prose quoted from the official compatibility page.

## Acceptance checks

Per file:

```bash
head -1 <file>                                   # exact H1
grep -c '// verify latest' <file>                # every pin annotated
grep -oE '\]\([^)]+\.md[^)#]*' <file> | sed -E 's/\]\(//' \
  | grep -vE '^(coordinates|version-lock|conflicts|api-availability)\.md' \
  || echo "ALL LINKS IN-SKILL"
```

On `SKILL.md`:

```bash
grep -c '<HARD-GATE>' SKILL.md                   # 1 (opening tag)
grep -c '## Checklist' SKILL.md                  # 1
grep -c 'Red Flags' SKILL.md                     # 1
grep -c 'Quick Routing' SKILL.md                 # 0
grep -ic 'hilt\|mvvm' SKILL.md                   # 0
```

Repo-wide, in the final task: every markdown link in the new skill resolves to a
file inside the skill, and no cross-skill markdown link was introduced anywhere.

## Sources

- Compatibility and versions —
  <https://kotlinlang.org/docs/multiplatform/compose-compatibility-and-versioning.html>
- Relationship between Compose Multiplatform and Jetpack Compose —
  <https://kotlinlang.org/docs/multiplatform/compose-multiplatform-and-jetpack-compose.html>
- How multiplatform Jetpack libraries are packaged —
  <https://kotlinlang.org/docs/multiplatform/compose-multiplatform-jetpack-libraries.html>
- Compose Multiplatform releases —
  <https://github.com/JetBrains/compose-multiplatform/releases>
- What's new in Compose Multiplatform 1.11.1 —
  <https://kotlinlang.org/docs/multiplatform/whats-new-compose-111.html>

All version numbers in this spec were read on 2026-08-04 and are examples for
the implementer to re-verify, not values to copy forward.
