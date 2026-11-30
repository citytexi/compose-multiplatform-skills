# compose-dependencies Skill Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Author the sixth skill of the Compose Multiplatform skills library — `compose-dependencies` — which decides what a library is called and which version it gets in a Compose Multiplatform project, and repairs projects where that went wrong.

**Architecture:** One skill folder `skills/compose-dependencies/` with a strong-enforcement `SKILL.md` router plus four topic references split by the question each answers: what is it called (`coordinates.md`), which version (`version-lock.md`), why is it broken (`conflicts.md`), does the API even exist (`api-availability.md`). Unlike the five shipped skills there is no Meet-Miyani upstream source — content is derived from the official JetBrains/Kotlin documentation listed under Sources, verified at write time. A final task applies the new procedure to the version pins already in the repository.

**Tech Stack:** Markdown only. Kotlin/Gradle/TOML/shell appear in fenced code blocks. Verification is structural (frontmatter, grep, cross-link resolution) — no code tests.

## Global Constraints

- Skill folder: `skills/compose-dependencies/`. References: `skills/compose-dependencies/references/`.
- Exactly four references: `coordinates.md`, `version-lock.md`, `conflicts.md`, `api-availability.md`.
- `name` frontmatter equals folder name: `compose-dependencies`. `description` starts with `Use when `.
- SKILL.md strong enforcement: `<HARD-GATE>`, `## Checklist` (opening line "Create a todo for each item and complete them in order."), `## Core Rules` with inline `→ <what you get>: [references/x.md](references/x.md)` pointers, `## Red Flags — STOP` table. **No Quick Routing.**
- **All markdown `.md` links must resolve to one of the four in-skill files.** Cross-skill references are prose ("see the compose-navigation skill"), never `.md` links. External `http(s)` links to `kotlinlang.org`, `github.com/JetBrains`, `developer.android.com`, `central.sonatype.com`, and `repo1.maven.org` are encouraged.
- **No Hilt, no MVVM.** `grep -ic 'hilt\|mvvm'` returns 0 in every file of this skill.
- **Every version number written anywhere in this skill carries a `// verify latest` comment (in code blocks) or a "verified YYYY-MM-DD" note (in prose and tables) naming the URL that was checked.** This skill is about version staleness; an unannotated pin inside it is a self-contradiction.
- No placeholders — no "TBD", no "TODO", no "similar to the above".
- **Do not copy version numbers from this plan or from the spec into the deliverable without re-verifying them against the live source.** They were read on 2026-08-04 and are provided so the implementer knows what to look for, not what to write.

### The anchor example (must be identical across all four references)

Every worked example in this skill uses one project on **Compose Multiplatform 1.11.1**. The implementer re-reads <https://github.com/JetBrains/compose-multiplatform/releases/tag/v1.11.1> and uses the Dependencies section exactly as published there. Read on 2026-08-04 it stated:

| Item | Value read 2026-08-04 |
|---|---|
| Based on Jetpack Compose (runtime, ui, foundation, material) | `1.11.2` |
| Material3 | `1.11.0-alpha07` |
| Material3 based on Jetpack material3 | `1.5.0-alpha17` |
| Material3 Adaptive | `1.3.0-alpha07` |
| Lifecycle | `2.11.0-beta01` |
| Navigation | `2.9.2` |
| Navigation3 | `1.1.1` |
| SavedState | `1.4.0` |
| WindowManager Core | `1.5.1` |

If the live page now differs, **the live page wins** — update the table and every example that uses it, and say in the file which date it was read.

### Shared example names (must match exactly across all files)

Version catalog keys, used identically in every `libs.versions.toml` fragment:

```toml
compose        # the Compose Multiplatform Gradle plugin version — the anchor
kotlin
lifecycle
navigation3
savedstate
material3Adaptive
```

- The example Gradle module is `composeApp`.
- The example resolvable configuration named in shell commands is `androidDebugRuntimeClasspath` for Android and `iosArm64RuntimeClasspath` (native) / `jvmRuntimeClasspath` (desktop) when the point is a non-Android target.
- The four coordinate-layer names, used verbatim wherever a layer is named:
  **Plugin accessor**, **JetBrains mirror**, **Google KMP**, **Android-only**.

### Sources (re-verify each at write time; record the date read)

- Compatibility and versions — <https://kotlinlang.org/docs/multiplatform/compose-compatibility-and-versioning.html>
- Relationship between Compose Multiplatform and Jetpack Compose — <https://kotlinlang.org/docs/multiplatform/compose-multiplatform-and-jetpack-compose.html>
- How multiplatform Jetpack libraries are packaged — <https://kotlinlang.org/docs/multiplatform/compose-multiplatform-jetpack-libraries.html>
- Compose Multiplatform releases — <https://github.com/JetBrains/compose-multiplatform/releases>
- What's new in Compose Multiplatform 1.11.1 — <https://kotlinlang.org/docs/multiplatform/whats-new-compose-111.html>

---

## File Structure

| File | Responsibility |
|---|---|
| `skills/compose-dependencies/SKILL.md` | Router. Stance, hard gate, six-step checklist, core rules with inline pointers, red-flag table. Always in context — carries no reference detail of its own. |
| `references/coordinates.md` | Naming. The four coordinate layers and the decision procedure that classifies any library into one. |
| `references/version-lock.md` | Numbers. Deriving the coordinated set from a release, Kotlin floors, the catalog, bumping. |
| `references/conflicts.md` | Repair. Coordinate-problem vs version-problem fork, Gradle resolution reading, `strictly`/`resolutionStrategy` boundaries. |
| `references/api-availability.md` | Existence. Compose Multiplatform ↔ Jetpack mapping, the release lag, and what to do when an API is not there yet. |
| `README.md` (modify) | Skills table gains a row; Roadmap loses the corresponding entry. |
| `.claude/skills/start-session/SKILL.md` (modify) | Coverage table gains the new skill. |
| Five shipped skills (audit) | Version pins re-derived under the new procedure. |

---

### Task 1: `references/coordinates.md`

Written first because `SKILL.md` and the other three references all point at its four layer names, and those names must be fixed before anything cites them.

**Files:**
- Create: `skills/compose-dependencies/references/coordinates.md`

**Interfaces:**
- Consumes: nothing.
- Produces: the four layer names **Plugin accessor**, **JetBrains mirror**, **Google KMP**, **Android-only**; the section heading `## Classifying a library`; the anchor example table from Global Constraints.

- [ ] **Step 1: Verify the source facts**

Fetch all three kotlinlang.org pages in the Sources list. From them confirm, and note the date read:

- That adding `compose.material3` to dependencies resolves to `androidx.compose.material3:material3` on the Android target and `org.jetbrains.compose.material3:material3` on other targets, automatically, via Gradle Module Metadata.
- That JetBrains publishes mirrored Jetpack libraries under the `org.jetbrains.androidx` group, with platform artifacts carrying target suffixes (for example `org.jetbrains.androidx.navigation:navigation-compose-uikitarm64`, `navigation-runtime-iossimulatorarm64`) and a unifying coordinate (`org.jetbrains.androidx.navigation:navigation-compose`) for common code.

Then confirm the **Google KMP** layer independently — the kotlinlang pages do not cover it. For each of `androidx.room:room-runtime`, `androidx.datastore:datastore-preferences`, `androidx.paging:paging-common`, `androidx.sqlite:sqlite`, `androidx.collection:collection`, `androidx.annotation:annotation`, open the artifact on <https://central.sonatype.com> (or fetch its `.module` file from `repo1.maven.org`) and record whether it publishes non-JVM variants. **Write down only what you verified.** If one of these turns out not to be multiplatform, drop it from the examples rather than asserting it.

- [ ] **Step 2: Write the file**

H1 exactly:

```markdown
# Coordinates — what a library is called in Compose Multiplatform
```

Then, in order:

**Opening paragraph.** Compose Multiplatform republishes Jetpack. The same API can reach common code under three different coordinate shapes, and a fourth class of library cannot reach it at all. Writing the coordinate you found in Android documentation is correct roughly a third of the time, which is why it must be classified rather than guessed.

**`## The four layers`** — one subsection each:

1. `### Plugin accessor` — `compose.runtime`, `compose.foundation`, `compose.ui`, `compose.material3`, `compose.material`, `compose.animation`, `compose.components.resources`, `compose.components.uiToolingPreview`, and the `compose.desktop.*` accessors. Show a `build.gradle.kts` `commonMain.dependencies` block using them. State the rule: **no version is written by hand — the Compose Multiplatform Gradle plugin version supplies it**, and that is why an explicit `org.jetbrains.compose.*` or `androidx.compose.*` coordinate for a Compose artifact is a smell. Name the one legitimate exception the packaging page gives: depending directly on `org.jetbrains.compose.material3:material3` to take an EAP Material3 ahead of the plugin's, and mark it as an escape hatch that breaks the single-anchor rule.
2. `### JetBrains mirror` — group `org.jetbrains.androidx.*`. Lifecycle/ViewModel, Navigation, Navigation 3, SavedState, WindowManager. Declared explicitly in the version catalog; the version comes from the Compose Multiplatform release notes. Explain the redirect: common code depends on the unifying coordinate, and Gradle Module Metadata swaps the Android target back to Google's `androidx.*` artifact, so both publishers' classes share identical package names and only the Gradle coordinate differs. Include a catalog fragment using the shared keys.
3. `### Google KMP` — Google's own artifacts that already publish KMP variants, kept on their `androidx.*` coordinates. List only what Step 1 verified, with the date. State plainly: **here `androidx.*` in `commonMain` is correct**, which is why a blanket "never write androidx" rule is wrong and the classification procedure exists.
4. `### Android-only` — no common-code path. The library goes in `androidMain`, behind an `expect`/`actual` declaration or a DI-injected interface defined in `commonMain`. Show the two-line shape of that boundary in Kotlin. Reference the compose-di skill in prose for the injection side; **no link**.

**`## Classifying a library`** — a numbered decision procedure, each step verifiable:

1. Is it a Compose UI artifact (`androidx.compose.*`)? → Plugin accessor. Stop.
2. Does the Compose Multiplatform release notes' Dependencies section name it? → JetBrains mirror; the release notes also give the version. Stop.
3. Search `org.jetbrains.androidx` on Maven Central for the artifact name. Found? → JetBrains mirror. Stop.
4. Fetch the Google artifact's Gradle Module Metadata and look for non-JVM variants:
   ```bash
   curl -s https://repo1.maven.org/maven2/androidx/room/room-runtime/<version>/room-runtime-<version>.module \
     | grep -o '"org.jetbrains.kotlin.native.target": *"[^"]*"' | sort -u
   ```
   Any output → Google KMP. Empty → continue.
5. Otherwise → Android-only.

State explicitly that steps 2–4 are the load-bearing ones and that the example lists in this file are **examples verified on a date, not the list** — a library added to any layer after that date will only be found by running the procedure.

**`## Red flags`** — short table: an `androidx.compose.*` coordinate anywhere in `commonMain`; an `org.jetbrains.androidx` coordinate with a version that is not in the release notes; a library placed in `commonMain` because "the docs said it's multiplatform" with no `.module` check; an `androidx.*` coordinate deleted from `commonMain` on the assumption it was wrong, when it was Google KMP.

- [ ] **Step 3: Run the acceptance checks**

```bash
cd skills/compose-dependencies
head -1 references/coordinates.md
grep -c '^## The four layers$' references/coordinates.md
grep -c '^## Classifying a library$' references/coordinates.md
grep -c 'Plugin accessor' references/coordinates.md
grep -c 'JetBrains mirror' references/coordinates.md
grep -c 'Google KMP' references/coordinates.md
grep -c 'Android-only' references/coordinates.md
grep -ic 'hilt\|mvvm' references/coordinates.md
grep -c 'TBD\|TODO\|similar to the above' references/coordinates.md
grep -oE '\]\([^)]+\.md[^)#]*' references/coordinates.md | sed -E 's/\]\(//' \
  | grep -vE '^(coordinates|version-lock|conflicts|api-availability)\.md' \
  || echo "ALL LINKS IN-SKILL"
```

Expected: H1 is `# Coordinates — what a library is called in Compose Multiplatform`; the two heading counts are `1`; the four layer-name counts are each `≥ 2`; `hilt\|mvvm` is `0`; placeholders `0`; links print `ALL LINKS IN-SKILL`.

- [ ] **Step 4: Commit**

```bash
git add skills/compose-dependencies/references/coordinates.md
git commit -m "docs(compose-dependencies): add coordinates reference"
```

---

### Task 2: `references/version-lock.md`

**Files:**
- Create: `skills/compose-dependencies/references/version-lock.md`

**Interfaces:**
- Consumes: the four layer names and the anchor example table from Task 1.
- Produces: the phrase **the anchor** for the project's Compose Multiplatform version; the catalog keys `compose`, `kotlin`, `lifecycle`, `navigation3`, `savedstate`, `material3Adaptive`; the section heading `## Kotlin floors`.

- [ ] **Step 1: Verify the source facts**

Re-read the compatibility page and the 1.11.1 release page. Record the date read. Capture:

- The Kotlin compatibility paragraph in full. Read on 2026-08-04 it stated: the latest Compose Multiplatform is always compatible with the latest Kotlin; the Compose Compiler Gradle plugin must be applied at the same version as the Kotlin Multiplatform plugin; and since Compose Multiplatform 1.8.0 (full K2 transition) — use at least Kotlin 2.1.0, depend only on libraries compiled against at least Kotlin 2.1.0, and upgrade to Kotlin 2.2.20 for platforms with rapidly evolving support such as iOS and web.
- **A discrepancy to settle.** A secondary source seen during design named higher Kotlin floors (2.3.10 for native and web, 2.3.20 required for Kotlin/JS and Kotlin/Wasm). Check the compatibility page **and** the "What's new in Compose Multiplatform 1.11.1" page. Write what those two pages actually say today, with the date. Do not carry the numbers in this plan forward unverified — if they conflict, quote the page and say which page it came from.
- The full Dependencies section of the 1.11.1 release page (the Global Constraints table above).
- The dev-build repository URL and version shape (`https://redirector.kotlinlang.org/maven/compose-dev`, versions like `1.8.2+dev2544`).

- [ ] **Step 2: Write the file**

H1 exactly:

```markdown
# Version lock — deriving one coordinated set
```

Then, in order:

**`## The anchor`** — pick the Compose Multiplatform version first; every other version is read off that release, not chosen per library. Explain why: each Compose Multiplatform release is cut from a Jetpack Compose release commit and stabilized against a specific set of mirrored library versions, and that set is what was tested together.

**`## Reading a release`** — walk the 1.11.1 release page. Reproduce the Dependencies table from Step 1 with a "read on <date>" note and the release URL above it. Two rules stated explicitly:

- **Pre-release versions in the set are not a mistake.** `2.11.0-beta01` is what the release was built against. Replacing it with `2.11.0` because it looks tidier is a way to introduce a conflict, not remove one.
- **The set moves together.** A single mirrored library bumped on its own leaves the anchor.

**`## Kotlin floors`** — what Step 1 verified, quoted, dated, and attributed to the page it came from. Include the Compose Compiler Gradle plugin rule (same version as the Kotlin Multiplatform plugin). If the native/web/Wasm floors differ from the general floor, give them as their own rows with the page each came from.

**`## The catalog`** — a complete `libs.versions.toml` using the shared keys, plus the matching `build.gradle.kts` `commonMain.dependencies` block. Compose artifacts go through plugin accessors (no version); mirrored libraries get explicit coordinates with `version.ref`. Every `[versions]` entry carries a `// verify latest: <exact URL>` comment — for mirrored libraries that URL is the Compose Multiplatform release page, not the library's own release page, because the release page is what defines the coordinated set.

**`## Verifying a pin`** — how to confirm a version actually exists before writing it:

```bash
curl -s https://repo1.maven.org/maven2/org/jetbrains/androidx/lifecycle/lifecycle-viewmodel/maven-metadata.xml \
  | grep -oE '<version>[^<]+</version>' | tail -20
```

State the coordinate-to-path translation rule (dots in the group become slashes) so the reader can build this URL for any coordinate. Note that `maven-metadata.xml` proves a version exists — it does not prove it belongs to your anchor's set.

**`## Bumping`** — the procedure: change the anchor, re-read the new release's Dependencies section, move every mirrored version to match, re-check the Kotlin floor, then sync. Never bump one mirrored library alone. If a third-party library forces a newer mirrored version, that is a conflict, and it is handled in `conflicts.md`.

Inline pointer at the end of that last paragraph:
`→ diagnosing and pinning back a forced upgrade: [conflicts.md](conflicts.md)`

- [ ] **Step 3: Run the acceptance checks**

```bash
cd skills/compose-dependencies
head -1 references/version-lock.md
grep -c '^## The anchor$'      references/version-lock.md
grep -c '^## Kotlin floors$'   references/version-lock.md
grep -c '^## The catalog$'     references/version-lock.md
grep -c '^## Bumping$'         references/version-lock.md
grep -c 'verify latest'        references/version-lock.md
grep -ic 'hilt\|mvvm'          references/version-lock.md
grep -c 'TBD\|TODO\|similar to the above' references/version-lock.md
grep -oE '\]\([^)]+\.md[^)#]*' references/version-lock.md | sed -E 's/\]\(//' \
  | grep -vE '^(coordinates|version-lock|conflicts|api-availability)\.md' \
  || echo "ALL LINKS IN-SKILL"
```

Expected: H1 is `# Version lock — deriving one coordinated set`; each heading count is `1`; `verify latest` count equals the number of `[versions]` entries in the catalog and is `≥ 5`; `hilt\|mvvm` is `0`; placeholders `0`; links print `ALL LINKS IN-SKILL`.

Additionally, confirm by eye that every version number in the file appears either inside a code block with a `// verify latest` comment or in a table/paragraph carrying a "read on <date>" note.

- [ ] **Step 4: Commit**

```bash
git add skills/compose-dependencies/references/version-lock.md
git commit -m "docs(compose-dependencies): add version-lock reference"
```

---

### Task 3: `references/conflicts.md`

**Files:**
- Create: `skills/compose-dependencies/references/conflicts.md`

**Interfaces:**
- Consumes: the four layer names (Task 1); **the anchor** and the catalog keys (Task 2).
- Produces: the section heading `## Coordinate problem or version problem?`.

- [ ] **Step 1: Verify the Gradle commands**

Confirm the exact task syntax before writing it. `dependencies` and `dependencyInsight` are Gradle built-ins; check the flag spelling against <https://docs.gradle.org/current/userguide/viewing_debugging_dependencies.html> and note the date read. Do not write a command you have not confirmed exists.

- [ ] **Step 2: Write the file**

H1 exactly:

```markdown
# Conflicts — telling a coordinate problem from a version problem
```

Then, in order:

**`## Coordinate problem or version problem?`** — the first fork, as a table of symptom → class → where to go:

| Symptom | Class | Next |
|---|---|---|
| `Unresolved reference` on an import in `commonMain`, same import compiles in `androidMain` | Coordinate | classify the library again |
| `Could not find <group>:<artifact>:<version>` | Version — or a coordinate typo | check `maven-metadata.xml` first |
| Gradle names two versions of one module | Version | resolution, below |
| Compiles, fails at runtime with `NoSuchMethodError` / `NoClassDefFoundError` | Version skew | resolution, below |
| The API does not exist in any version you can find | Neither | availability |

Inline pointers on the rows: `→ re-classifying: [coordinates.md](coordinates.md)`, `→ does the API exist at all: [api-availability.md](api-availability.md)`.

**`## Reading resolution`** — the two commands with real invocations against the `composeApp` module and the named configurations, and what to look for in the output (Gradle's `->` promotion marker, and the requester chain in `dependencyInsight`):

```bash
./gradlew :composeApp:dependencies --configuration androidDebugRuntimeClasspath
./gradlew :composeApp:dependencyInsight \
  --configuration androidDebugRuntimeClasspath \
  --dependency org.jetbrains.androidx.lifecycle:lifecycle-viewmodel
```

Note that a KMP module has many resolvable configurations and that checking only the Android one hides target-specific problems; give the non-Android configuration names from Global Constraints.

**`## Why highest-wins hurts here`** — Gradle's default conflict resolution promotes to the highest requested version. For a mirrored Jetpack library that silently moves the project off its anchor: the build resolves, compiles, and then fails at runtime, because the Compose Multiplatform artifacts were built against the version the release notes named. This is the mechanism behind most `NoSuchMethodError` reports in Compose Multiplatform projects, and it is why the fix is to pin back to the anchor rather than to accept the promotion.

**`## Pinning back`** — the legitimate use. A third-party library drags a mirrored library forward; pin it to the anchor's version:

```kotlin
// build.gradle.kts — commonMain, pinning a transitive mirror back to the anchor
implementation(libs.androidx.lifecycle.viewmodel) {
    version { strictly(libs.versions.lifecycle.get()) }
}
```

and the project-wide form with `resolutionStrategy`. Then the boundary, stated as two prohibitions:

- Never use `strictly`/`resolutionStrategy` to make a wrong coordinate resolve. If the coordinate is wrong, forcing a version produces a build that resolves the wrong artifact.
- Never force a version the anchor release never shipped against. If the third-party library genuinely needs a newer mirrored library, the correct move is to raise the anchor.

**`## Red flags`** — table: `resolutionStrategy` blocks with no comment naming the library that forced them; a forced version that is not in any release's Dependencies section; an `Unresolved reference` resolved by downgrading an unrelated library; a `--configuration` check run only on Android for a bug reported on iOS.

- [ ] **Step 3: Run the acceptance checks**

```bash
cd skills/compose-dependencies
head -1 references/conflicts.md
grep -c '^## Coordinate problem or version problem?$' references/conflicts.md
grep -c 'dependencyInsight'  references/conflicts.md
grep -c 'strictly'           references/conflicts.md
grep -ic 'hilt\|mvvm'        references/conflicts.md
grep -c 'TBD\|TODO\|similar to the above' references/conflicts.md
grep -oE '\]\([^)]+\.md[^)#]*' references/conflicts.md | sed -E 's/\]\(//' \
  | grep -vE '^(coordinates|version-lock|conflicts|api-availability)\.md' \
  || echo "ALL LINKS IN-SKILL"
```

Expected: H1 is `# Conflicts — telling a coordinate problem from a version problem`; the heading count is `1`; `dependencyInsight` `≥ 1`; `strictly` `≥ 1`; `hilt\|mvvm` `0`; placeholders `0`; links print `ALL LINKS IN-SKILL`.

- [ ] **Step 4: Commit**

```bash
git add skills/compose-dependencies/references/conflicts.md
git commit -m "docs(compose-dependencies): add conflicts reference"
```

---

### Task 4: `references/api-availability.md`

**Files:**
- Create: `skills/compose-dependencies/references/api-availability.md`

**Interfaces:**
- Consumes: **the anchor** (Task 2).
- Produces: the section heading `## Compose Multiplatform to Jetpack Compose`.

- [ ] **Step 1: Verify the mapping table**

Re-read the compatibility page and copy its Compose Multiplatform → Jetpack Compose mapping table as published, with the date read. Read on 2026-08-04 it listed: 1.11.1→1.11.2, 1.10.3→1.10.5, 1.9.3→1.9.4, 1.8.2→1.8.2, 1.7.3→1.7.6, 1.7.1→1.7.5, 1.7.0→1.7.1, 1.6.11→1.6.7, 1.6.2→1.6.4, 1.5.12→1.5.4, 1.4.3→1.4.3, 1.3.1→1.3.3, 1.2.1→1.2.1, 1.1.1→1.1.0, 1.0.1→1.1.0-beta02. Verify each row; the page is the authority. Also confirm the stated release cadence (typical gap between a Compose Multiplatform release and the Jetpack Compose release it is based on) and the four-step release process.

- [ ] **Step 2: Write the file**

H1 exactly:

```markdown
# API availability — is this function in my release?
```

Then, in order:

**Opening paragraph.** The failure this file prevents: an API is found in the Android API reference, written into common code, and does not compile — not because the dependency is wrong, but because the Compose Multiplatform release the project is on predates it.

**`## Compose Multiplatform to Jetpack Compose`** — the verified table, introduced as a snapshot with the date read and the live page URL immediately above it, and a sentence telling the reader to check the live page rather than trust the table.

**`## Why there is a lag`** — the release process from Step 1: a Jetpack Compose release commit is taken as the base, platform support is added, all platforms are stabilized, then the release ships. Give the cadence figure the page states. Conclusion, stated flatly: **"the Android docs say it exists" is not evidence that it exists in your project.**

**`## The check`** — a numbered procedure:

1. Read the project's Compose Multiplatform plugin version — the anchor.
2. Map it through the table to its Jetpack Compose base version.
3. Find the API in the Android API reference and read its "added in" version.
4. Added-in version newer than the base → it is not in your project.

Work it through once with a concrete pair of numbers taken from the anchor.

**`## Two traps the check misses`**

- The API exists in the mirrored artifact but is Android-only inside it — present on the Android target and absent or non-functional elsewhere. The compose-navigation skill documents a live instance of this shape; refer to it **in prose**, no link.
- The API exists on the Jetpack side and was simply not part of what JetBrains republished for this release.

Both are settled faster by the release's "What's new" page than by reading source. Give the URL pattern for those pages.

**`## When it is not there`** — three options in recommendation order, each with its cost:

1. **Wait for the next Compose Multiplatform release.** Cheapest; costs calendar time. Give the cadence.
2. **Implement the behavior in common code yourself.** Costs maintenance, but stays on the anchor.
3. **Move to a Compose Multiplatform dev build.** Repository `https://redirector.kotlinlang.org/maven/compose-dev`, versions shaped like `1.8.2+dev2544`. Explicitly unstable; state that it moves the entire anchor, so the whole mirrored set must be re-derived, and that it should not be shipped.

Inline pointer after option 3: `→ re-deriving the set after moving the anchor: [version-lock.md](version-lock.md)`.

- [ ] **Step 3: Run the acceptance checks**

```bash
cd skills/compose-dependencies
head -1 references/api-availability.md
grep -c '^## Compose Multiplatform to Jetpack Compose$' references/api-availability.md
grep -c '^## The check$' references/api-availability.md
grep -c '1.11.1' references/api-availability.md
grep -ic 'hilt\|mvvm' references/api-availability.md
grep -c 'TBD\|TODO\|similar to the above' references/api-availability.md
grep -oE '\]\([^)]+\.md[^)#]*' references/api-availability.md | sed -E 's/\]\(//' \
  | grep -vE '^(coordinates|version-lock|conflicts|api-availability)\.md' \
  || echo "ALL LINKS IN-SKILL"
```

Expected: H1 is `# API availability — is this function in my release?`; heading counts `1`; `1.11.1` `≥ 1`; `hilt\|mvvm` `0`; placeholders `0`; links print `ALL LINKS IN-SKILL`.

- [ ] **Step 4: Commit**

```bash
git add skills/compose-dependencies/references/api-availability.md
git commit -m "docs(compose-dependencies): add api-availability reference"
```

---

### Task 5: `SKILL.md`

Written last of the skill files so every inline pointer targets a section that exists.

**Files:**
- Create: `skills/compose-dependencies/SKILL.md`

**Interfaces:**
- Consumes: all four references and their section headings.
- Produces: the skill's public entry point.

- [ ] **Step 1: Read a shipped router for shape**

Read `skills/compose-navigation/SKILL.md` end to end. Match its structure and tone. Do not copy its content.

- [ ] **Step 2: Write the file**

Frontmatter:

```yaml
---
name: compose-dependencies
description: Use when adding a library to a Compose Multiplatform project, writing or bumping libs.versions.toml, or debugging an unresolved reference, a Gradle version conflict, or a runtime NoSuchMethodError — pins every version from the Compose Multiplatform release notes and picks the right artifact coordinate for common code.
---
```

Then:

**H1 and stance paragraph.** `# Compose Multiplatform dependencies`. The stance in two sentences: the Dependencies section of the Compose Multiplatform release notes is the single source of truth for a coordinated version set; Jetpack and Android documentation is the source for how an API is used, never for whether it is available or what version to pin.

**`<HARD-GATE>`** — three rules, closed with `</HARD-GATE>`:

1. Never pin a version read from Android/Jetpack documentation or a Jetpack release page. Derive it from the Compose Multiplatform release the project is on.
2. Never write an `androidx.compose.*`, `androidx.navigation.*`, `androidx.lifecycle.*`, or `androidx.savedstate.*` coordinate in a `commonMain` dependency block.
3. Never invent a version. Every pin traces to a Compose Multiplatform release page or the artifact's `maven-metadata.xml`, and carries a `// verify latest` comment naming the URL checked.

**`## Checklist`** — opening line `Create a todo for each item and complete them in order.`, then six items matching the spec: determine the Compose Multiplatform and Kotlin versions; read that release's Dependencies section and write down the set; classify each library into a coordinate layer; confirm the Kotlin floor for the project's targets; write the catalog with traceable pins; verify with a Gradle sync and the `dependencies` task.

**`## Core Rules`** — each rule one short paragraph ending in an inline contextual pointer. At minimum:

- One anchor, one set. `→ deriving the set and the Kotlin floors: [references/version-lock.md](references/version-lock.md)`
- Classify before you write a coordinate. `→ the four layers and the decision procedure: [references/coordinates.md](references/coordinates.md)`
- Compose artifacts go through plugin accessors, never explicit coordinates. `→ the accessor list and its one exception: [references/coordinates.md](references/coordinates.md)`
- A broken build is a coordinate problem or a version problem — decide which before changing anything. `→ the fork and how to read Gradle resolution: [references/conflicts.md](references/conflicts.md)`
- Never force a version the anchor never shipped against. `→ when strictly and resolutionStrategy are legitimate: [references/conflicts.md](references/conflicts.md)`
- Android documentation proves an API's shape, not its presence. `→ mapping your release to its Jetpack base: [references/api-availability.md](references/api-availability.md)`

**`## Red Flags — STOP`** — a two-column smell/fix table with at least these rows: a version copied from developer.android.com; an `androidx.compose` coordinate in `commonMain`; two catalog entries whose versions came from different Compose Multiplatform releases; a pin with no `// verify latest`; a pre-release version "cleaned up" to its stable spelling; `resolutionStrategy` covering a coordinate mistake; an `Unresolved reference` fixed by downgrading an unrelated library; an API assumed present because the Android reference documents it.

- [ ] **Step 3: Run the acceptance checks**

```bash
cd skills/compose-dependencies
head -1 SKILL.md
grep -c '^name: compose-dependencies$' SKILL.md
grep -c '^description: Use when ' SKILL.md
grep -c '<HARD-GATE>'   SKILL.md
grep -c '## Checklist'  SKILL.md
grep -c 'Create a todo for each item and complete them in order.' SKILL.md
grep -c '## Core Rules' SKILL.md
grep -c 'Red Flags'     SKILL.md
grep -c 'Quick Routing' SKILL.md
grep -ic 'hilt\|mvvm'   SKILL.md
grep -c 'TBD\|TODO\|similar to the above' SKILL.md
grep -oE '\]\([^)]+\.md[^)#]*' SKILL.md | sed -E 's/\]\(//' \
  | grep -vE '^references/(coordinates|version-lock|conflicts|api-availability)\.md' \
  || echo "ALL LINKS IN-SKILL"
for f in references/*.md; do test -f "$f" && echo "exists: $f"; done
```

Expected: H1 is `# Compose Multiplatform dependencies`; `name`, `description`, `<HARD-GATE>`, `## Checklist`, the todo line, `## Core Rules`, and `Red Flags` are each `1`; `Quick Routing` is `0`; `hilt\|mvvm` is `0`; placeholders `0`; links print `ALL LINKS IN-SKILL`; all four reference files listed.

- [ ] **Step 4: Commit**

```bash
git add skills/compose-dependencies/SKILL.md
git commit -m "docs(compose-dependencies): add SKILL.md router"
```

---

### Task 6: Repo audit and housekeeping

Applies the new procedure to the pins already in the repository. This both fixes the repo and demonstrates that the procedure produces a decision.

**Files:**
- Modify: any file under `skills/compose-architecture/`, `skills/compose-async/`, `skills/compose-di/`, `skills/compose-navigation/`, `skills/compose-networking/` that the audit flags
- Modify: `README.md`
- Modify: `.claude/skills/start-session/SKILL.md`

**Interfaces:**
- Consumes: the classification procedure (Task 1), the anchor rule and verification commands (Task 2).

- [ ] **Step 1: Inventory every pin**

```bash
grep -rnoE '[a-z0-9_.-]+ *= *"[0-9][^"]*"' skills/*/references/*.md skills/*/SKILL.md
grep -rnoE '"[a-z0-9.-]+:[a-z0-9.-]+:[0-9][^"]*"' skills/*/references/*.md skills/*/SKILL.md
```

Record every hit as coordinate + version + file:line.

- [ ] **Step 2: Classify and verify each pin**

For each: run the Task 1 classification procedure to confirm the coordinate layer, then the Task 2 rules to confirm the version. A mirrored library's version must match a Compose Multiplatform release's Dependencies section; a Google KMP or third-party library's version must exist in its `maven-metadata.xml` and be current.

Two known suspects to resolve explicitly:

- `skills/compose-navigation/references/nav3-core.md:51-52` pins `lifecycle = "2.11.0"` and `adaptive = "1.3.0-beta02"`. Compose Multiplatform 1.11.1's Dependencies section, read 2026-08-04, gives Lifecycle `2.11.0-beta01` and Material3 Adaptive `1.3.0-alpha07`. Determine which is right: check whether a stable `2.11.0` and a `1.3.0-beta02` were published after 1.11.1 shipped, and whether any Compose Multiplatform release names them. If no release names them, correct the pins to the anchor's set and add the `// verify latest` URL pointing at the release page.
- `skills/compose-navigation/references/results-scoping.md:279` pins `androidx.compose.runtime:runtime-retain` at `1.11.4`. This is an `androidx.compose.*` coordinate written explicitly, which the new skill calls a smell. Run the classification procedure on it: if `runtime-retain` has no plugin accessor and no `org.jetbrains` mirror, the explicit coordinate is correct and the file must say why in one sentence; if a mirror exists, correct it.

**Fix what the procedure flags. Where the existing pin survives the procedure, leave it and add the missing `// verify latest` URL.** Do not change a pin because it looks old — change it because the procedure says so, and note in the commit body which rule fired.

- [ ] **Step 3: Housekeeping**

- `README.md`: add a `compose-dependencies` row to the Skills table matching the existing rows' format; remove any Roadmap entry it now covers.
- `.claude/skills/start-session/SKILL.md`: add a Dependencies row to the Coverage table. This skill has **no upstream Meet-Miyani reference** — record that explicitly in the Upstream column rather than leaving it blank, and leave the "18 consumed / 20 remaining" counts unchanged, since no upstream reference was consumed. Update the prose line above the table if it implies every skill maps to upstream files.

- [ ] **Step 4: Run the repo-wide acceptance checks**

```bash
# every in-skill markdown link resolves to a real file
for f in $(find skills -name '*.md'); do
  d=$(dirname "$f")
  grep -oE '\]\([^)]+\.md[^)#]*' "$f" | sed -E 's/\]\(//' | while read -r l; do
    case "$l" in http*) continue;; esac
    test -f "$d/$l" || echo "BROKEN: $f -> $l"
  done
done; echo "LINK CHECK DONE"

# no cross-skill markdown links anywhere
grep -rnoE '\]\(\.\./[^)]+\)' skills/ || echo "NO CROSS-SKILL LINKS"

# every pin annotated
grep -rnoE '[a-z0-9_.-]+ *= *"[0-9][^"]*"' skills/*/references/*.md \
  | while IFS=: read -r f n rest; do
      sed -n "${n}p" "$f" | grep -q 'verify latest' || echo "UNANNOTATED: $f:$n"
    done; echo "PIN CHECK DONE"

# README and coverage table updated
grep -c 'compose-dependencies' README.md
grep -c 'compose-dependencies' .claude/skills/start-session/SKILL.md
```

Expected: `LINK CHECK DONE` with no `BROKEN:` lines; `NO CROSS-SKILL LINKS`; `PIN CHECK DONE` with no `UNANNOTATED:` lines; both greps `≥ 1`.

If `UNANNOTATED:` lines appear for pins outside this skill that the audit did not otherwise touch, annotate them — that is the audit's job.

- [ ] **Step 5: Commit**

```bash
git add -A
git commit -m "docs: audit version pins under the compose-dependencies procedure

Re-derived every pinned version in the shipped skills from the Compose
Multiplatform release that defines its coordinated set, and annotated
each pin with the URL checked. Adds compose-dependencies to the README
Skills table and the start-session Coverage table."
```

---

## Self-Review

**Spec coverage.** Stance → Task 5 (`SKILL.md` stance paragraph and hard gate). Coordinate translation → Task 1. Version locking and Kotlin floors → Task 2. Conflict diagnosis and repair → Task 3. API availability → Task 4. The out-of-scope boundary against the future build skill is enforced negatively: no task writes about convention plugins, targets, packaging, signing, or CI. Repo audit and housekeeping → Task 6.

**Placeholders.** None. Every version number in this plan is labeled with the date it was read and paired with an instruction to re-verify; the one genuine unknown — the exact Kotlin floors for native, web, and Wasm — is written as a named discrepancy with two specific pages to check and an instruction to record what they say, not as a "TBD".

**Type consistency.** Layer names (**Plugin accessor**, **JetBrains mirror**, **Google KMP**, **Android-only**) are fixed in Task 1 and used unchanged in Tasks 3, 5, and 6. Catalog keys are fixed in Global Constraints and reused in Tasks 2, 3, and 6. Section headings that later tasks' acceptance checks grep for (`## Classifying a library`, `## The anchor`, `## Kotlin floors`, `## The catalog`, `## Bumping`, `## Coordinate problem or version problem?`, `## Compose Multiplatform to Jetpack Compose`, `## The check`) are each declared in the task that creates them and matched exactly by that task's grep. The term "the anchor" is introduced in Task 2 and used in Tasks 3, 4, and 6.
