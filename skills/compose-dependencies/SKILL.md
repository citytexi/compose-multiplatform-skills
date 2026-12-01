---
name: compose-dependencies
description: Use when adding a library to a Compose Multiplatform project, writing or bumping libs.versions.toml, or debugging an unresolved reference, a Gradle version conflict, or a runtime NoSuchMethodError — pins every version from the Compose Multiplatform release notes and picks the right artifact coordinate for common code.
---

# Compose Multiplatform dependencies

The Dependencies section of the Compose Multiplatform release notes is the single source of truth
for a coordinated version set, because that exact set is what JetBrains built and tested together.
Jetpack and Android documentation is the source for how an API is used, never for whether it is
available, or what version to pin.

<non-negotiables>
- Derive every coordinated (mirrored) version from the Compose Multiplatform release the project
  is on, never from Android/Jetpack documentation or a Jetpack release page, because a Jetpack page
  versions Jetpack's own artifacts, not the set JetBrains built and tested the anchor against.
- Use the `compose.*` plugin accessor in a `commonMain` dependency block for an artifact that has
  one, never its `androidx.compose.*` coordinate, and use the JetBrains-mirror coordinate there
  for Navigation, Lifecycle and SavedState, which always have one, never an
  `androidx.navigation.*`, `androidx.lifecycle.*` or `androidx.savedstate.*` coordinate, because
  the accessor or the mirror resolves per target to the artifact built for it. An
  `androidx.compose.*` artifact with no accessor (`androidx.compose.runtime:runtime-retain` is the
  worked example) is outside this rule; classify it under the coordinates reference's Google KMP
  layer.
- Trace every pin to a Compose Multiplatform release page or the artifact's `maven-metadata.xml`,
  never inventing a version, and give it a comment naming the URL checked (`// verify latest` in
  Kotlin DSL, `#` in a TOML version catalog, since TOML has no `//` syntax), because
  `maven-metadata.xml` proves only that a version was published, only the release page's
  Dependencies table proves it belongs to the anchor's set, and the comment names which to
  re-check.
</non-negotiables>

## Checklist

Create a todo for each item and complete them in order:

1. Determine the project's Compose Multiplatform version (the anchor) and its current Kotlin
   version.
2. Read that release's Dependencies section on the Compose Multiplatform release notes page and
   write down the full coordinated set, not a subset.
3. Apply the Core Rules below.
4. Before writing or reviewing code from a rule, open the reference its pointer names.
5. Classify each library you need (the four Jetpack/AndroidX coordinate layers, or the separate
   third-party procedure for a library that was never Jetpack) before writing a single dependency
   line.
6. Confirm the Kotlin floor for the project's actual targets: native and web carry a different
   floor than JVM-only.
7. Write the version catalog with every pin traceable to the release page or `maven-metadata.xml`.
8. Verify with a Gradle sync and the `dependencies` (or `dependencyInsight`) task before calling
   the work done.
9. Check the work against the non-negotiables and the Red Flags table.

## Core Rules

### One anchor, one set
The Compose Multiplatform version is the anchor; move the set only with it, re-reading every
mirrored version from the new release, because bumping one mirrored library alone recreates the
incompatibility matrix the anchor exists to remove.
→ When deriving the set, the Kotlin floors, or a bump, read [references/version-lock.md](references/version-lock.md) — the release table, the Kotlin floors, the bumping procedure, and common mistakes.

### Classify before you write a coordinate
Run the numbered classification procedure before typing any coordinate found in Android
documentation, because its four layers look alike from the Android side, so guessing is
unreliable. A library that was never Jetpack, a third-party KMP library, has its own, simpler check.
→ When adding a library, read [references/coordinates.md](references/coordinates.md) — the four layers, the third-party case, and the decision procedure.

### Compose artifacts take their version from the plugin
Write no version by hand for a `compose.*` accessor, and no explicit `org.jetbrains.compose.*` or
`androidx.compose.*` coordinate for an artifact it covers, because the plugin version supplies the
accessor's version and a second, hand-written number can drift from it.
→ When adding a Compose artifact, read [references/coordinates.md](references/coordinates.md) — the accessor list and its one exception.

### A broken build is a coordinate problem or a version problem
Decide which before changing anything, because a wrong coordinate fails at configuration time,
often as an `Unresolved reference` that compiles fine on `androidMain`, while a version collision
compiles and ships, then fails at runtime with `NoSuchMethodError` or `NoClassDefFoundError`.
→ When a build or a run breaks, read [references/conflicts.md](references/conflicts.md) — the fork and how to read Gradle resolution.

### Never force a version the anchor never shipped against
Use `strictly` and `resolutionStrategy` only to hold a transitive mirror at the anchor's pinned
version, and raise the anchor when a library needs a newer mirror, because forcing a version in no
anchor release's Dependencies section recreates the uncoordinated state the anchor prevents.
→ When a dependency drags a mirror forward, read [references/conflicts.md](references/conflicts.md) — when `strictly` and `resolutionStrategy` are legitimate.

### Android documentation proves an API's shape, not its presence
Map the anchor to its Jetpack Compose base and check the API's "Added in" version before calling
it in `commonMain`, because a Jetpack Compose release usually leads its Compose Multiplatform
release by 1–3 months, and a matching base doesn't mean every mirror moved the same day.
→ When calling an API found in Android documentation, read [references/api-availability.md](references/api-availability.md) — mapping your release to its Jetpack base, and common mistakes.

## Red Flags

| Smell | Do instead | Why |
|---|---|---|
| A version copied from developer.android.com | Read it from the Compose Multiplatform release notes' Dependencies section | Non-negotiable 1. |
| An `androidx.compose.*` coordinate in `commonMain` for an artifact that has a `compose.*` accessor | Use the matching accessor; `runtime-retain` has none and is correctly pinned directly as Google KMP | Non-negotiable 2. |
| A pin with no verify-latest comment naming the source checked (`// verify latest` in Kotlin DSL, `#` in TOML) | Add the comment naming the release page or `maven-metadata.xml` checked | Non-negotiable 3. |
| `resolutionStrategy` covering a coordinate mistake | Re-classify the library | Forcing a version onto a wrong coordinate ships the wrong artifact. |
| An `Unresolved reference` fixed by downgrading an unrelated library | Reclassify the failing import | That treats a coordinate problem as a version problem. |
