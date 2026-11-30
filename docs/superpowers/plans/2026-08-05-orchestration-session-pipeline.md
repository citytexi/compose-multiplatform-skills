# Orchestration Session Pipeline Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Ship the harness that turns one approved design spec into a finished skill across parallel Orca-coordinated worktrees — the entry-point skill `start-orchestration-session`, the structural checker `scripts/check_skill.py` it gates on, and the rename of `start-session` to `start-default-session`.

**Architecture:** Three deliverables. `scripts/check_skill.py` is real code and is built test-first with `unittest`; its regression corpus is the six merged skills, which must all pass. `.claude/skills/start-orchestration-session/SKILL.md` is a procedure document written in four passes, one per pipeline stage, each appending sections to the same file. `.claude/skills/start-default-session/` is a `git mv` of the existing `start-session` folder with only its frontmatter and title changed. `CLAUDE.md` gains routing between the two entry points and a revised acceptance-check convention.

**Tech Stack:** Python 3.9+ standard library only (`argparse`, `re`, `pathlib`, `typing.NamedTuple`, `unittest`, `tempfile`); Markdown; `orca` CLI 1.4.164 (`orchestration.contract.v1`) quoted in documentation but only ever invoked read-only during this plan.

## Global Constraints

- Spec of record: `docs/superpowers/specs/2026-08-05-orchestration-session-pipeline-design.md`. Where plan and spec disagree, the spec wins; tell the user before changing the spec.
- Branch: `orchestration-session-skill`, already created and holding the spec commit. Never commit to `main`.
- **Task commits run without asking; `git push` and `gh pr create` require user approval.** The branch is disposable, so a local commit is cheap to undo; publishing is not. (Decided 2026-08-05, superseding the stricter rule this plan was drafted with.)
- All shipped content is **English** — skill files, code, comments, commit messages. This matches every existing file in the repository.
- A skill directory name and its `SKILL.md` frontmatter `name` must be identical, or the skill does not load.
- **No local absolute paths in any shipped file.** This repository is public. `/tmp/compose_skill_check` is already documented in `CLAUDE.md` and is allowed; the repository's own path is read at runtime from `orca worktree list --json`.
- `orca` commands run during this plan are **read-only only**: `--help`, `status`, `repo list`, `worktree list`. Never run `run-create`, `task-create`, `worker-start`, `gate-create`, or `terminal create` — they create state, and the pipeline's first real run should be a real requirement.
- Python: standard library only. No pytest, no third-party packages. Tests run with `python3 -m unittest`.
- Repository root inside Python is `Path(__file__).resolve().parents[1]` from `scripts/`.
- `README.md` is not modified by this plan. Its Skills table lists Compose Multiplatform skills; this work is harness tooling.
- Measured 2026-08-05 and relied on below: Orca 1.4.164 with `orchestration.contract.v1`; `claude` is the only installed agent CLI; this repository is registered as an Orca repo at **two** paths, so repo selectors must be `--repo path:<path>`, never `--repo name:`.

### Facts about the corpus, measured 2026-08-05

The six merged skills are the checker's regression corpus. These were measured before this plan was written and the checker must reproduce them:

| Property | Value across all six skills |
|---|---|
| `<HARD-GATE>`, `## Checklist`, `## Core Rules`, `## Red Flags — STOP` | exactly 1 each |
| `Quick Routing` | 0 |
| `description:` prefix | `Use when` |
| Relative `.md` links resolving inside the same skill | all of them |
| Case-sensitive `TODO` / `TBD` / `FIXME` / `similar to the above` | 0 |

**Case sensitivity is not optional.** A case-insensitive placeholder scan produces false positives on real content: `toDomain()` in `skills/compose-networking/references/data-layer.md` contains `toDo`, and every `SKILL.md` carries the mandatory line "Create a todo for each item and complete them in order." Both must pass.

---

### Task 1: Rename `start-session` to `start-default-session`

**Files:**
- Rename: `.claude/skills/start-session/` → `.claude/skills/start-default-session/`
- Modify: `.claude/skills/start-default-session/SKILL.md` (frontmatter `name` and `description`, and the H1 line)

**Interfaces:**
- Consumes: nothing (first task)
- Produces: the directory path `.claude/skills/start-default-session/` and the skill name `start-default-session`. Task 3 reads this file's Coverage table at `.claude/skills/start-default-session/SKILL.md`; Task 8 references the name in `CLAUDE.md`.

- [ ] **Step 1: Find every current reference**

```bash
grep -rn "start-session" --include="*.md" . | grep -v "^./docs/superpowers/"
```

Expected: only `.claude/skills/start-session/SKILL.md` — its `name:` line, its `description:` line, and its H1 `# Start a Session in compose-multiplatform-skills`.

**`docs/superpowers/` is excluded on purpose and must not be edited.** Completed
specs and plans — including `2026-08-04-compose-dependencies-*` — record what the
skill was called when they were written. Rewriting them would falsify the record.
This plan and its spec mention both names by design.

If any file outside `docs/superpowers/` other than the one above appears, stop and
report it to the user before renaming.

- [ ] **Step 2: Rename the directory**

```bash
git mv .claude/skills/start-session .claude/skills/start-default-session
```

- [ ] **Step 3: Update the frontmatter and title**

Replace the first four lines of `.claude/skills/start-default-session/SKILL.md` with:

```markdown
---
name: start-default-session
description: Use when starting a session in the compose-multiplatform-skills repository and deciding what to build next — orienting in an unfamiliar state, picking the next skill domain, or explaining what this project is and how its skills are structured. For running one approved spec through the multi-agent pipeline instead, use start-orchestration-session.
---

# Start a Default Session in compose-multiplatform-skills
```

**Nothing else in this file changes.** Its Coverage table is the audit trail for which upstream references have been consumed, and Task 3's check 8 reads it.

- [ ] **Step 4: Verify the rename is complete**

```bash
test -f .claude/skills/start-default-session/SKILL.md && echo "OK file exists"
test -d .claude/skills/start-session && echo "FAIL old dir remains" || echo "OK old dir gone"
grep -m1 '^name: ' .claude/skills/start-default-session/SKILL.md
grep -c '✅' .claude/skills/start-default-session/SKILL.md
grep -rn "start-session" --include="*.md" .claude/ | grep -v "start-default-session" | grep -v "start-orchestration-session"
```

Expected: `OK file exists`, `OK old dir gone`, `name: start-default-session`, `6` (the Coverage table survived), and **no output** from the final grep.

- [ ] **Step 5: Commit**

```bash
git add -A .claude/skills
git commit -m "refactor(skills): rename start-session to start-default-session"
```

---

### Task 2: `scripts/check_skill.py` — skill-level checks

**Files:**
- Create: `scripts/check_skill.py`
- Create: `tests/test_check_skill.py`

**Interfaces:**
- Consumes: the renamed path from Task 1 (used by the module constant `COVERAGE_SKILL`, exercised in Task 3)
- Produces: module `check_skill` importable from `scripts/`, exporting `REPO_ROOT: Path`, `SKILLS_DIR: Path`, `README: Path`, `COVERAGE_SKILL: Path`, `MARKERS: tuple[str, ...]`, `PLACEHOLDERS: tuple[str, ...]`, `Result(NamedTuple)` with fields `name: str, ok: bool, detail: str`, and the functions `rel(path: Path) -> str`, `skill_files(skill_dir: Path) -> list[Path]`, `frontmatter(text: str) -> dict[str, str]`, `check_name(skill_dir: Path) -> Result`, `check_description(skill_dir: Path) -> Result`, `check_markers(skill_dir: Path) -> Result`, `check_no_quick_routing(skill_dir: Path) -> Result`, `check_links(skill_dir: Path) -> Result`, `check_placeholders(skill_dir: Path) -> Result`, `run_skill(skill_dir: Path) -> list[Result]`. Task 3 adds `check_readme`, `check_coverage`, and `main` to this same module.

- [ ] **Step 1: Write the failing tests**

Create `tests/test_check_skill.py`:

```python
"""Tests for scripts/check_skill.py. Standard library only."""

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import check_skill  # noqa: E402

GOOD_SKILL = """\
---
name: {name}
description: Use when doing the thing this skill covers.
---

# {name}

<HARD-GATE>
Do the thing.
</HARD-GATE>

## Checklist

Create a todo for each item and complete them in order:

1. Read [references/topic.md](references/topic.md)

## Core Rules

Rule one. → what you get: [references/topic.md](references/topic.md)

## Red Flags — STOP

| Smell | Fix |
|---|---|
| Bad thing | Good thing |
"""


def make_skill(root: Path, name: str, skill_md: str, references: dict = None) -> Path:
    skill_dir = root / name
    (skill_dir / "references").mkdir(parents=True)
    (skill_dir / "SKILL.md").write_text(skill_md, encoding="utf-8")
    for filename, body in (references or {"topic.md": "# Topic\n"}).items():
        (skill_dir / "references" / filename).write_text(body, encoding="utf-8")
    return skill_dir


class SkillCheckTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        self.addCleanup(self._tmp.cleanup)

    def test_name_matching_directory_passes(self):
        d = make_skill(self.root, "compose-thing", GOOD_SKILL.format(name="compose-thing"))
        self.assertTrue(check_skill.check_name(d).ok)

    def test_name_mismatching_directory_fails(self):
        d = make_skill(self.root, "compose-thing", GOOD_SKILL.format(name="compose-other"))
        self.assertFalse(check_skill.check_name(d).ok)

    def test_description_must_start_with_use_when(self):
        bad = GOOD_SKILL.format(name="compose-thing").replace(
            "description: Use when doing", "description: Helps with doing"
        )
        d = make_skill(self.root, "compose-thing", bad)
        self.assertFalse(check_skill.check_description(d).ok)

    def test_all_four_markers_present_once_passes(self):
        d = make_skill(self.root, "compose-thing", GOOD_SKILL.format(name="compose-thing"))
        self.assertTrue(check_skill.check_markers(d).ok)

    def test_missing_marker_fails(self):
        bad = GOOD_SKILL.format(name="compose-thing").replace("## Core Rules", "## Rules")
        d = make_skill(self.root, "compose-thing", bad)
        self.assertFalse(check_skill.check_markers(d).ok)

    def test_three_of_one_marker_and_none_of_the_others_fails(self):
        # The failure mode a single combined grep -c cannot see: the total line
        # count is still three, but two required markers are missing.
        bad = GOOD_SKILL.format(name="compose-thing").replace(
            "## Core Rules", "## Checklist"
        ).replace("## Red Flags — STOP", "## Checklist")
        d = make_skill(self.root, "compose-thing", bad)
        self.assertFalse(check_skill.check_markers(d).ok)

    def test_quick_routing_in_reference_fails(self):
        d = make_skill(
            self.root,
            "compose-thing",
            GOOD_SKILL.format(name="compose-thing"),
            references={"topic.md": "# Topic\n\n## Quick Routing\n"},
        )
        self.assertFalse(check_skill.check_no_quick_routing(d).ok)

    def test_resolving_links_pass_and_http_and_anchors_are_ignored(self):
        md = GOOD_SKILL.format(name="compose-thing") + (
            "\nSee <https://kotlinlang.org> and [docs](https://example.com/a.md) "
            "and [here](#core-rules) and [topic](references/topic.md#section).\n"
        )
        d = make_skill(self.root, "compose-thing", md)
        self.assertTrue(check_skill.check_links(d).ok)

    def test_link_to_missing_file_fails(self):
        md = GOOD_SKILL.format(name="compose-thing") + "\n[gone](references/gone.md)\n"
        d = make_skill(self.root, "compose-thing", md)
        self.assertFalse(check_skill.check_links(d).ok)

    def test_link_into_another_skill_fails(self):
        make_skill(self.root, "compose-other", GOOD_SKILL.format(name="compose-other"))
        md = GOOD_SKILL.format(name="compose-thing") + "\n[other](../compose-other/SKILL.md)\n"
        d = make_skill(self.root, "compose-thing", md)
        self.assertFalse(check_skill.check_links(d).ok)

    def test_placeholder_detected(self):
        md = GOOD_SKILL.format(name="compose-thing") + "\nTODO: write this section.\n"
        d = make_skill(self.root, "compose-thing", md)
        self.assertFalse(check_skill.check_placeholders(d).ok)

    def test_placeholder_scan_is_case_sensitive(self):
        # `toDomain()` contains "toDo" and every SKILL.md says "Create a todo
        # for each item". A case-insensitive scan flags both. Neither is a
        # placeholder.
        md = GOOD_SKILL.format(name="compose-thing") + "\n`fun ItemDto.toDomain() = Item()`\n"
        d = make_skill(self.root, "compose-thing", md)
        self.assertTrue(check_skill.check_placeholders(d).ok)

    def test_run_skill_returns_six_results(self):
        d = make_skill(self.root, "compose-thing", GOOD_SKILL.format(name="compose-thing"))
        self.assertEqual(len(check_skill.run_skill(d)), 6)

    def test_rel_falls_back_to_absolute_outside_the_repo(self):
        outside = self.root / "somewhere.md"
        self.assertEqual(check_skill.rel(outside), str(outside))


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run the tests and confirm they fail**

Run: `python3 -m unittest discover -s tests -v`

Expected: a collection error — `ModuleNotFoundError: No module named 'check_skill'`. That is the correct first failure; the module does not exist yet.

- [ ] **Step 3: Write `scripts/check_skill.py`**

```python
#!/usr/bin/env python3
"""Structural checks for the skill folders in this repository.

Usage:
    python3 scripts/check_skill.py <skill-name> [<skill-name> ...]
    python3 scripts/check_skill.py --all

Convention: standard library only. Repository root is resolved as
Path(__file__).resolve().parents[1].

This checker judges structure, never content. Expected counts of domain terms
(`hilt`, `mvvm`, and the like) differ per file by design and belong in the
implementation plan, not here.
"""

import re
from pathlib import Path
from typing import NamedTuple

REPO_ROOT = Path(__file__).resolve().parents[1]
SKILLS_DIR = REPO_ROOT / "skills"
README = REPO_ROOT / "README.md"
COVERAGE_SKILL = REPO_ROOT / ".claude" / "skills" / "start-default-session" / "SKILL.md"

MARKERS = ("<HARD-GATE>", "## Checklist", "## Core Rules", "## Red Flags — STOP")
PLACEHOLDERS = ("TBD", "TODO", "FIXME", "similar to the above")
LINK_RE = re.compile(r"\]\(([^)]+)\)")
FRONTMATTER_RE = re.compile(r"\A---\n(.*?)\n---", re.S)
FRONTMATTER_KEY_RE = re.compile(r"([A-Za-z0-9_-]+):\s*(.*)$")


class Result(NamedTuple):
    name: str
    ok: bool
    detail: str


def rel(path: Path) -> str:
    """Repo-relative path for display, absolute when the path is outside."""
    try:
        return str(path.relative_to(REPO_ROOT))
    except ValueError:
        return str(path)


def skill_files(skill_dir: Path) -> list:
    """SKILL.md plus every reference, in stable order."""
    files = [skill_dir / "SKILL.md"] + sorted((skill_dir / "references").glob("*.md"))
    return [f for f in files if f.is_file()]


def frontmatter(text: str) -> dict:
    """Top-level scalar keys of a leading YAML frontmatter block."""
    match = FRONTMATTER_RE.match(text)
    if not match:
        return {}
    out = {}
    for line in match.group(1).splitlines():
        key = FRONTMATTER_KEY_RE.match(line)
        if key:
            out[key.group(1)] = key.group(2).strip().strip("\"'")
    return out


def _router_text(skill_dir: Path) -> str:
    return (skill_dir / "SKILL.md").read_text(encoding="utf-8")


def check_name(skill_dir: Path) -> Result:
    got = frontmatter(_router_text(skill_dir)).get("name", "")
    return Result(
        "frontmatter name matches directory",
        got == skill_dir.name,
        f"name={got!r} dir={skill_dir.name!r}",
    )


def check_description(skill_dir: Path) -> Result:
    desc = frontmatter(_router_text(skill_dir)).get("description", "")
    return Result(
        "description starts with 'Use when'",
        desc.startswith("Use when"),
        desc[:60] or "(missing)",
    )


def check_markers(skill_dir: Path) -> Result:
    text = _router_text(skill_dir)
    wrong = {marker: text.count(marker) for marker in MARKERS if text.count(marker) != 1}
    return Result(
        "required markers occur exactly once",
        not wrong,
        "; ".join(f"{m}={c}" for m, c in wrong.items()) or "all four present once",
    )


def check_no_quick_routing(skill_dir: Path) -> Result:
    total = sum(f.read_text(encoding="utf-8").count("Quick Routing") for f in skill_files(skill_dir))
    return Result("no Quick Routing table", total == 0, f"{total} occurrence(s)")


def check_links(skill_dir: Path) -> Result:
    root = skill_dir.resolve()
    broken = []
    for path in skill_files(skill_dir):
        for target in LINK_RE.findall(path.read_text(encoding="utf-8")):
            if target.startswith(("http://", "https://", "mailto:", "#")):
                continue
            head = target.split("#", 1)[0].strip()
            if not head:
                continue
            resolved = (path.parent / head).resolve()
            if not resolved.is_file() or not resolved.is_relative_to(root):
                broken.append(f"{rel(path)} -> {target}")
    return Result(
        "every relative link resolves inside the skill",
        not broken,
        "; ".join(broken) or "all resolve",
    )


def check_placeholders(skill_dir: Path) -> Result:
    hits = []
    for path in skill_files(skill_dir):
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            for token in PLACEHOLDERS:
                if token in line:
                    hits.append(f"{rel(path)}:{number} {token}")
    return Result("no placeholders", not hits, "; ".join(hits) or "none")


def run_skill(skill_dir: Path) -> list:
    return [
        check_name(skill_dir),
        check_description(skill_dir),
        check_markers(skill_dir),
        check_no_quick_routing(skill_dir),
        check_links(skill_dir),
        check_placeholders(skill_dir),
    ]
```

- [ ] **Step 4: Run the tests and confirm they pass**

Run: `python3 -m unittest discover -s tests -v`

Expected: `OK`, 14 tests.

- [ ] **Step 5: Run the skill-level checks against the real corpus by hand**

```bash
python3 -c "
import sys; sys.path.insert(0, 'scripts')
from pathlib import Path
import check_skill
bad = 0
for d in sorted(check_skill.SKILLS_DIR.iterdir()):
    for r in check_skill.run_skill(d):
        if not r.ok:
            bad += 1
            print('FAIL', d.name, r.name, r.detail)
print('failures:', bad)
"
```

Expected: `failures: 0`. A failure here means either the checker is wrong or a merged skill has a real defect — investigate before continuing, and report which it was.

- [ ] **Step 6: Commit**

```bash
git add scripts/check_skill.py tests/test_check_skill.py
git commit -m "feat(scripts): add skill-level structural checks with tests"
```

---

### Task 3: `check_skill.py` — repo-level checks and the CLI

**Files:**
- Modify: `scripts/check_skill.py` (append `check_readme`, `check_coverage`, `main`)
- Modify: `tests/test_check_skill.py` (append `RepoCheckTest` and `CorpusTest`)

**Interfaces:**
- Consumes: everything Task 2 produced, plus `.claude/skills/start-default-session/SKILL.md` from Task 1
- Produces: `check_readme(name: str, readme_text: str) -> list[Result]`, `check_coverage(name: str, coverage_text: str) -> Result`, `main(argv=None) -> int`, and the command line `python3 scripts/check_skill.py --all`, which Task 7's integration section and Task 8's convention text both cite by name.

- [ ] **Step 1: Write the failing tests**

Append to `tests/test_check_skill.py`, before the `if __name__` block:

```python
README_FIXTURE = """\
# compose-multiplatform-skills

## Skills

| Skill | Purpose |
|---|---|
| [compose-async](skills/compose-async/SKILL.md) | Coroutines and Flow |

## Roadmap

Additional domains will be added as separate skills: persistence, UI, animation.
"""

COVERAGE_FIXTURE = """\
| Domain | Skill | Upstream references |
|---|---|---|
| Async | `compose-async` ✅ | coroutines-flow |
| Persistence | not built | room-database |
"""


class RepoCheckTest(unittest.TestCase):
    def test_listed_skill_passes_both_readme_checks(self):
        results = check_skill.check_readme("compose-async", README_FIXTURE)
        self.assertEqual(len(results), 2)
        self.assertTrue(all(r.ok for r in results))

    def test_unlisted_skill_fails_the_table_check(self):
        listed, _roadmap = check_skill.check_readme("compose-persistence", README_FIXTURE)
        self.assertFalse(listed.ok)

    def test_skill_still_named_in_the_roadmap_fails(self):
        _listed, roadmap = check_skill.check_readme("compose-persistence", README_FIXTURE)
        self.assertFalse(roadmap.ok)

    def test_coverage_table_hit_passes(self):
        self.assertTrue(check_skill.check_coverage("compose-async", COVERAGE_FIXTURE).ok)

    def test_coverage_table_row_without_the_check_mark_fails(self):
        self.assertFalse(check_skill.check_coverage("compose-persistence", COVERAGE_FIXTURE).ok)

    def test_a_section_after_roadmap_does_not_leak_into_it(self):
        readme = README_FIXTURE + "\n## Contributing\n\nRun the async suite first.\n"
        _listed, roadmap = check_skill.check_readme("compose-async", readme)
        self.assertTrue(roadmap.ok)

    def test_roadmap_match_is_case_insensitive(self):
        readme = README_FIXTURE.replace("persistence, UI, animation", "DI, UI, animation")
        _listed, roadmap = check_skill.check_readme("compose-di", readme)
        self.assertFalse(roadmap.ok)


class CorpusTest(unittest.TestCase):
    """The six merged skills are the regression corpus. --all must be green."""

    def test_every_merged_skill_passes_every_check(self):
        self.assertEqual(check_skill.main(["--all"]), 0)
```

- [ ] **Step 2: Run the tests and confirm they fail**

Run: `python3 -m unittest discover -s tests -v`

Expected: failures reading `AttributeError: module 'check_skill' has no attribute 'check_readme'` (and `check_coverage`, and `main`). The 14 tests from Task 2 still pass.

- [ ] **Step 3: Append the repo-level checks and the CLI**

Add to the imports at the top of `scripts/check_skill.py`:

```python
import argparse
import sys
```

Append to the end of `scripts/check_skill.py`:

```python
# Stops at the next h2 so a section added below Roadmap cannot leak into it.
ROADMAP_RE = re.compile(r"^## Roadmap\s*$(.*?)(?=^## |\Z)", re.S | re.M)


def check_readme(name: str, readme_text: str) -> list:
    """The skill is in the Skills table and its domain has left the Roadmap."""
    linked = f"](skills/{name}/SKILL.md)" in readme_text
    roadmap_match = ROADMAP_RE.search(readme_text)
    roadmap = roadmap_match.group(1) if roadmap_match else ""
    domain = name[len("compose-"):] if name.startswith("compose-") else name
    # Case-insensitive: a domain is commonly capitalized in prose ("DI", "UI"),
    # and missing it here would pass a skill whose Roadmap entry was never removed.
    still_listed = re.search(rf"\b{re.escape(domain)}\b", roadmap, re.I) is not None
    return [
        Result(f"README Skills table lists {name}", linked, "](skills/<name>/SKILL.md)"),
        Result(f"README Roadmap no longer names {domain}", not still_listed, "## Roadmap section"),
    ]


def check_coverage(name: str, coverage_text: str) -> Result:
    """start-default-session's Coverage table marks the skill as shipped."""
    hit = any(f"`{name}`" in line and "✅" in line for line in coverage_text.splitlines())
    return Result(f"Coverage table marks {name} shipped", hit, rel(COVERAGE_SKILL))


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Structural checks for skill folders")
    parser.add_argument("skills", nargs="*", help="skill folder names under skills/")
    parser.add_argument("--all", action="store_true", help="every skill plus repo-level checks")
    args = parser.parse_args(argv)

    if args.all:
        targets = [d for d in sorted(SKILLS_DIR.iterdir()) if (d / "SKILL.md").is_file()]
    elif args.skills:
        targets = [SKILLS_DIR / name for name in args.skills]
    else:
        parser.error("give one or more skill names, or --all")

    results = []
    for skill_dir in targets:
        if not (skill_dir / "SKILL.md").is_file():
            results.append(Result(f"{skill_dir.name}: SKILL.md exists", False, rel(skill_dir)))
            continue
        results += [r._replace(name=f"{skill_dir.name}: {r.name}") for r in run_skill(skill_dir)]

    if args.all:
        readme_text = README.read_text(encoding="utf-8")
        coverage_text = COVERAGE_SKILL.read_text(encoding="utf-8")
        for skill_dir in targets:
            results += check_readme(skill_dir.name, readme_text)
            results.append(check_coverage(skill_dir.name, coverage_text))

    for result in results:
        print(f"{'PASS' if result.ok else 'FAIL'}  {result.name}  — {result.detail}")
    failed = sum(1 for result in results if not result.ok)
    print(f"\n{len(results) - failed} passed, {failed} failed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
```

- [ ] **Step 4: Run the tests and confirm they pass**

Run: `python3 -m unittest discover -s tests -v`

Expected: `OK`, 22 tests.

- [ ] **Step 5: Run the CLI end to end**

```bash
python3 scripts/check_skill.py --all
echo "exit=$?"
python3 scripts/check_skill.py compose-async
echo "exit=$?"
python3 scripts/check_skill.py no-such-skill
echo "exit=$?"
```

Expected: the first prints `54 passed, 0 failed` — 6 skills × 6 skill checks = 36, plus 6 × 2 README checks = 12, plus 6 × 1 coverage check = 6 — and `exit=0`; the second prints `6 passed, 0 failed` and `exit=0`; the third reports the missing `SKILL.md` and `exit=1`.

- [ ] **Step 6: Ignore Python bytecode caches**

Task 2 introduced the first Python in this repository, and running the tests
creates `scripts/__pycache__/` and `tests/__pycache__/`. Append to `.gitignore`:

```
# Python bytecode
__pycache__/
```

Confirm nothing cached is tracked or pending:

```bash
git status --short | grep -c '__pycache__' ; git ls-files | grep -c '__pycache__'
```

Expected: `0` twice.

- [ ] **Step 7: Commit**

```bash
git add scripts/check_skill.py tests/test_check_skill.py .gitignore
git commit -m "feat(scripts): add repo-level checks and the check_skill CLI"
```

---

### Task 4: `start-orchestration-session` — frontmatter, preconditions, intake, Run

**Files:**
- Create: `.claude/skills/start-orchestration-session/SKILL.md`

**Interfaces:**
- Consumes: the name `start-default-session` from Task 1
- Produces: the file and its sections `## When not to use this` , `## Vocabulary`, `## 0. Preconditions`, `## 1. Intake`, `## 2. Create the Run`. Tasks 5–7 append sections to this same file and reuse the vocabulary defined here verbatim: `W1 planner`, `W2 plan-reviewer`, `wt-router`, `wt-ref-<topic>`, `wt-integrate`, gates `G0`/`G1`/`G2`, profiles `balanced`/`quality`/`economy`.

- [ ] **Step 1: Create the file with frontmatter, intro, and vocabulary**

```markdown
---
name: start-orchestration-session
description: Use when running one approved design spec through the multi-agent pipeline in this repository — planning, parallel per-file authoring, per-file review, integration, and final review across Orca-coordinated worktrees. For plain session onboarding, use start-default-session instead.
---

# start-orchestration-session — the multi-agent skill pipeline

Takes one **approved** design spec and drives the rest of this repository's
authoring workflow: plan → plan review → G1 → `SKILL.md` → reference files in
parallel → per-file review → integration → final review → G2 → PR.

Design of record: `docs/superpowers/specs/2026-08-05-orchestration-session-pipeline-design.md`.
Where this document and that spec disagree, the spec wins.

## When not to use this

- No approved spec yet → `superpowers:brainstorming`. Automation starts *after*
  G0, never before. `CLAUDE.md` calls the design gate non-skippable, and each
  skill's stance is an editorial decision that belongs to the repository owner.
- Orienting, picking the next domain, explaining the project → `start-default-session`.
- A one-file correction to a shipped skill → just make it. Worktree and
  coordination overhead exceeds the benefit.

## Vocabulary

| Term | Meaning |
|---|---|
| Coordinator | This session, in the main checkout on branch `<skill>-skill`. The only agent that talks to the human. |
| W1 planner | Writes `docs/superpowers/plans/`. Runs with `--worktree current`. |
| W2 plan-reviewer | Independent review of the plan. `--worktree current`. |
| wt-router | Child worktree that writes `SKILL.md`. Runs before every reference worker. |
| wt-ref-\<topic\> | Child worktree that writes one `references/<topic>.md`. |
| wt-integrate | Child worktree that merges, runs repo checks, and holds the final reviewer. |
| G0 / G1 / G2 | Human gates — spec approval / plan approval / final report and PR approval. |
| Profile | Model tiering: `balanced` (default), `quality`, `economy`. |
```

- [ ] **Step 2: Append `## 0. Preconditions`**

````markdown
## 0. Preconditions

Run all of these first. If any fails, report it and do not start the pipeline.

```bash
orca status --json
orca repo list --json
orca worktree list --json
git status --short
```

| Item | Passing condition |
|---|---|
| Runtime | `result.runtime.state == "ready"` |
| Orchestration | `result.runtime.capabilities` contains `orchestration.contract.v1` |
| Repo registered | `repo list` contains this repository's path |
| Working tree | `git status --short` is empty |
| Approved spec | The spec file named at intake exists under `docs/superpowers/specs/` |

**Select the repo by path, never by name.** `compose-multiplatform-skills` is
registered at more than one path, so `--repo name:compose-multiplatform-skills`
is ambiguous. Read this checkout's path from `orca worktree list --json` and use
`--repo path:<that path>`. Never hardcode it in this file — the repository is
public.

Refresh the upstream clone the reference workers read:

```bash
rm -rf /tmp/compose_skill_check
git clone --depth 1 https://github.com/Meet-Miyani/compose-skill.git /tmp/compose_skill_check
ls -1 /tmp/compose_skill_check/references/*.md | wc -l   # expect 40
```

`CLAUDE.md` warns not to assume this clone survived from a previous session.
````

- [ ] **Step 3: Append `## 1. Intake`**

````markdown
## 1. Intake

Collect four things. Where the human gives no answer, use the default and say so.

| Item | Default | Meaning |
|---|---|---|
| Spec path | — | Required. The approved spec under `docs/superpowers/specs/`. |
| Branch | `<skill>-skill` | The PR branch, per `CLAUDE.md`. Child branches derive from it. |
| Profile | `balanced` | Model tiering, below. |
| Mode | gated | `auto` skips G1. G0 and G2 are never skipped. |

Create and check out the branch in this checkout before anything else:

```bash
git checkout -b <skill>-skill
```

### Profiles

| Worker | balanced | quality | economy |
|---|---|---|---|
| Coordinator | Opus | Opus | Opus |
| W1 planner | Opus | Opus | Opus |
| W2 plan-reviewer | Opus | Opus | Opus |
| wt-router (`SKILL.md`) | Opus | Opus | Sonnet |
| Reference worker | the plan's `model:` field | Opus | Sonnet |
| Per-file reviewer | same tier as its author | Opus | same tier as its author |
| Integrator | Sonnet | Sonnet | Sonnet |
| Final reviewer | Opus | Opus | Opus |

Three principles decide anything the table does not cover:

1. **Failure cost rises upstream.** A wrong plan discards every parallel worker
   below it; a wrong reference file re-runs one worker.
2. **Lower the tier where judgment is constrained — but only where a check can
   catch the failure.** `check_skill.py` sees structure, not truth. A file whose
   subject matter appears in `CLAUDE.md`'s upstream-corrections list does not get
   a lower tier for being structurally simple.
3. **A reviewer is never below its author's tier.** Only one agent vendor is
   installed, so tier is the only independence available and it is not spent.

The final reviewer is Opus in every profile. What it misses reaches the human
unfiltered.

Pass the approved spec to workers **by path, unabridged**. Never summarize it —
W1 and W2 must read the same source independently or the review means nothing.
````

- [ ] **Step 4: Append `## 2. Create the Run`**

````markdown
## 2. Create the Run

```bash
orca orchestration run-create --objective "<skill name>: <one-line goal>" --json
```

The Run is the namespace for this one skill and the coordinator's mailbox. It
does not schedule anything — placement and concurrency are decided here.

Mark the start on the workspace card:

```bash
orca worktree set --worktree current \
  --comment "orchestration start: <skill> (profile=<balanced|quality|economy>)" \
  --workspace-status in-progress --json
```

Update the comment at each stage transition, move to `in-review` when the final
reviewer starts, and `completed` at G2. This is **decoration**. The authority on
progress is `orca orchestration task-list --json` and each worker's `worker_done`.
````

- [ ] **Step 5: Verify the skeleton**

```bash
f=.claude/skills/start-orchestration-session/SKILL.md
grep -m1 '^name: ' $f
grep -c '^## ' $f
grep -n 'TBD\|TODO\|FIXME' $f
grep -rn '/Users/' $f
orca orchestration run-create --help >/dev/null 2>&1 && echo "OK run-create"
orca worktree set --help 2>&1 | grep -q -- '--workspace-status' && echo "OK worktree set --workspace-status"
```

Expected: `name: start-orchestration-session`; `5` sections; no output from the two greps; both `OK` lines.

If either `orca` check fails, remove that command from the document and re-read the current syntax with `orca orchestration --help` before writing a replacement.

- [ ] **Step 6: Commit**

```bash
git add .claude/skills/start-orchestration-session/SKILL.md
git commit -m "feat(skills): add start-orchestration-session preconditions, intake, and Run setup"
```

---

### Task 5: `start-orchestration-session` — the planning stage

**Files:**
- Modify: `.claude/skills/start-orchestration-session/SKILL.md` (append `## 3. Planning`)

**Interfaces:**
- Consumes: Task 4's vocabulary and profile table
- Produces: the plan document contract that Task 6 depends on — every implementation task in the generated plan carries **one owned file**, its **responsibility**, its **acceptance checks**, its **upstream source file**, and a **`model:` field with a one-line justification**.

- [ ] **Step 1: Append the stage header and worker placement**

```markdown
## 3. Planning (W1 → W2 → G1)

Both workers run in this checkout — they write to `docs/` in this same
repository, so there is nothing to isolate.

| Worker | Placement | Model (balanced) | Output |
|---|---|---|---|
| W1 planner | `--worktree current` | Opus | `docs/superpowers/plans/YYYY-MM-DD-<skill>-skill.md` |
| W2 plan-reviewer | `--worktree current` | Opus | findings only, no files |

They run in sequence. The second reads the first's output.
```

- [ ] **Step 2: Append the W1 task spec**

````markdown
### W1 planner

```bash
orca orchestration task-create --task-title "plan <skill>" --spec "$(cat <<'SPEC'
[role] Write the implementation plan for one skill. You write no skill content.

[read]
- Approved spec: <absolute path to the spec>
- Conventions: CLAUDE.md (skill anatomy, hard conventions, the per-skill stance
  table, and "Corrections to the upstream source")
- An existing plan for shape: docs/superpowers/plans/2026-08-04-compose-dependencies-skill.md
- Upstream material: /tmp/compose_skill_check/references/

[do]
1. Load the superpowers:writing-plans skill.
2. Decide the reference split. Split by the question each file answers, not by
   upstream file boundaries. Shipped skills carry 4-7 references.
3. One task per file. Exactly one file is owned by exactly one task. If two
   tasks would touch one file, the split is wrong — redo it.
4. For every task record:
   - the owned file path
   - its responsibility in one sentence
   - the acceptance checks for it: the exact grep commands and their expected
     counts, including expected counts for domain terms such as hilt and mvvm
     where the stance requires them
   - the upstream source file it adapts, or "no upstream source"
   - model: opus | sonnet, with a one-line justification
     - opus: subject matter on CLAUDE.md's upstream-corrections list (coroutine
       dispatchers, Ktor auth, per-target API availability), many code examples,
       or per-target branching
     - sonnet: tables and procedures with nothing on that list
5. Write the plan to docs/superpowers/plans/YYYY-MM-DD-<skill>-skill.md.

[judge]
- If the files overlap so heavily that parallelism buys nothing, say so and plan
  a single worker. Record that decision and its reasoning in the plan.

[forbidden]
- Writing any file under skills/. You plan; you do not author.
- The word "verbatim" in any instruction about code. Write "adapt from the
  source, verify each API against the official docs, correct what is wrong".
  CLAUDE.md records that a verbatim instruction turned every reviewer catch into
  a plan conflict needing a ruling, three times in one skill.
- Placeholders: TBD, TODO, "similar to the above", "handle edge cases".

[report]
worker_done --outcome succeeded --files-modified "<plan path>"
Body: a table of file / responsibility / model / upstream source.
SPEC
)" --json
```

Start it:

```bash
orca orchestration worker-start --task <task_id> --worktree current --agent claude --json
```
````

- [ ] **Step 3: Append the W2 task spec and the rejection loop**

````markdown
### W2 plan-reviewer

The reviewer gets **the spec and the plan only** — never W1's conversation. That
is what makes "is this plan intelligible on its own?" a real question.

```bash
orca orchestration task-create --task-title "review plan <skill>" --spec "$(cat <<'SPEC'
[role] Independent review of an implementation plan. You did not write it.

[input]
- Spec: <absolute path>
- Plan: <absolute path>
- Conventions: CLAUDE.md

[reject on any of these]
1. A spec requirement no task implements.
2. Two tasks touching one file — a merge conflict announced in advance.
3. Acceptance checks that are not runnable: no command, or no expected count.
4. A missing or unjustified model: field.
5. A task entry with no one-sentence responsibility for its file.
6. A task entry that neither names an upstream source file nor says "none".
7. A task large enough that a reviewer could not gate it in one pass.
8. Placeholders, or an instruction to copy anything verbatim.
9. A stance violation against CLAUDE.md's per-skill stance table.

Reasons 1-6 together cover everything W1 was told to record. An entry missing any
of them cannot be turned into an implementation worker's task spec.

[forbidden]
- Editing any file. You return findings only.
- Style notes. The nine items above are the whole job.

[report]
Pass: worker_done --outcome succeeded, body's first line "PASS".
Reject: worker_done --outcome succeeded, body's first line "REJECT", then one
entry per finding: "reason number / which task / what is missing or wrong".
SPEC
)" --json
```

On `REJECT`, send the findings back to W1:

```bash
orca orchestration send --to dispatch:<W1_dispatch_id> \
  --subject "plan review rejected" --body "<findings verbatim>" --json
```

When W1 reports again, restart W2 the same way. **Cap: 2.** A third rejection is
an escalation — author and reviewer have failed to converge and will not converge
on their own.
````

- [ ] **Step 4: Append G1**

````markdown
### G1 — plan approval

Skipped in `auto` mode. Otherwise:

```bash
orca orchestration gate-create --task <plan_task_id> \
  --question "Plan ready: <plan path>. Start implementation?" \
  --options '["proceed","revise","stop"]' --json
orca orchestration check --wait --types decision_gate,question --timeout-ms 900000 --json
```

- `proceed` → section 4
- `revise` → relay the human's points to W1, then re-run W2 from the top
- `stop` → leave the Run in place and tell the human how to resume

A timeout is not a failure. The human has not looked yet. Keep waiting; do not
kill workers.
````

- [ ] **Step 5: Verify**

```bash
f=.claude/skills/start-orchestration-session/SKILL.md
grep -c '^## ' $f
grep -c '^### ' $f
grep -q 'Cap: 2' $f && echo "OK rejection cap"
grep -q 'verbatim' $f && echo "OK verbatim prohibition present"
grep -n 'TBD\|TODO\|FIXME' $f
orca orchestration task-create --help 2>&1 | grep -q -- '--task-title' && echo "OK task-title"
orca orchestration gate-create --help 2>&1 | grep -q -- '--options' && echo "OK gate options"
orca orchestration send --help 2>&1 | grep -q -- '--to' && echo "OK send --to"
```

Expected: `6` sections and `4` subsections — W1, W2, G1, plus the `### Profiles`
heading Task 4 wrote — and four `OK` lines. The placeholder grep is **not** silent
here: the document quotes `TBD` and `TODO` in the forbidden-word lists it hands to
workers. Confirm every hit is one of those quoted lists and nothing else.

- [ ] **Step 6: Commit**

```bash
git add .claude/skills/start-orchestration-session/SKILL.md
git commit -m "feat(skills): add the planning stage and gate G1"
```

---

### Task 6: `start-orchestration-session` — the implementation stage

**Files:**
- Modify: `.claude/skills/start-orchestration-session/SKILL.md` (append `## 4. Implementation`)

**Interfaces:**
- Consumes: Task 5's plan contract (owned file, responsibility, acceptance checks, upstream source, `model:`)
- Produces: the child branches `<skill>-skill-router` and `<skill>-skill-ref-<topic>`, which Task 7's integrator merges in that order; and the three-item evidence contract the integrator assumes has already been enforced.

- [ ] **Step 1: Append the ordering and dependency wiring**

````markdown
## 4. Implementation

One worker per file. `SKILL.md` goes first and every reference task declares it
as a dependency.

```bash
ROUTER=$(orca orchestration task-create --task-title "SKILL.md" \
  --spec "<router spec>" --json | jq -r '.result.task.id')
orca orchestration task-create --task-title "references/<topic>.md" \
  --spec "<reference spec>" --deps "[\"$ROUTER\"]" --json
```

The router is the contract: it fixes each reference file's responsibility and
the inline pointer that sends a reader there, and the parallel workers read it as
input. Without it, several workers write from the plan alone and overlap.

**This inverts the one precedent in this repository.** `compose-dependencies`
committed its references first and `SKILL.md` last. Router-first means the
pointers describe content that does not exist yet, and only the final reviewer
can catch a pointer that ends up not matching. Count those mismatches on the
first run; if there are more than a couple, invert the order and write the router
last from finished material.

### Branch naming

No slashes. `<skill>-skill` and `<skill>-skill/router` cannot coexist in git —
`refs/heads/x` and `refs/heads/x/y` are mutually exclusive. Use
`<skill>-skill-router` and `<skill>-skill-ref-<topic>`.
````

- [ ] **Step 2: Append worker startup with model selection**

````markdown
### Starting a worker with a chosen model

`worker-start --agent claude` cannot choose a model. To honour the plan's
`model:` field, create the worktree and the terminal first, then attach the task.

```bash
# 1) child worktree
orca worktree create --name wt-<worker> --repo path:<this checkout path> \
  --base-branch <skill>-skill --json

# 2) terminal with the model the plan chose
orca terminal create --worktree name:wt-<worker> \
  --command "claude --model <opus|sonnet>" --json

# 3) attach the task to that terminal
orca orchestration worker-start --task <task_id> --terminal <handle> --json
```

`<worker>` is `router` for the `SKILL.md` task and `ref-<topic>` for each
reference task, matching the Vocabulary table. The worktree name and its branch
stay in step: `wt-ref-networking` sits on `<skill>-skill-ref-networking`.

Attaching by `--terminal` preserves the task and dispatch lineage, the
`worker_done` permission, and the injected preamble.

Read the checkout path from `orca worktree list --json`; it is never written into
this file, because the repository is public.

If a repository setup policy ever requires `wait-for-setup`, this two-step path
cannot enforce it. Fall back to the single call below and tell the human the
plan's model choices were not honoured.

```bash
orca orchestration worker-start --task <task_id> --worktree new-child \
  --name wt-<worker> --agent claude --setup run --json
```

Each child worktree is a full checkout. This repository is Markdown-only and
small, so the cost is expected to be negligible — but it has not been measured.
Watch the first run.
````

- [ ] **Step 3: Append the worker task spec**

````markdown
### Implementation worker task spec

The same contract covers the router and every reference worker; only the owned
file changes.

```bash
orca orchestration task-create --task-title "<owned file>" --spec "$(cat <<'SPEC'
[role] Write exactly one file of this skill.

[input]
- Plan: <absolute path>
- The file you own: <path>
- Its responsibility, quoted from the plan: <one sentence>
- Acceptance checks from the plan: <commands and expected counts>
- Upstream source: /tmp/compose_skill_check/references/<file>.md, or "none"
- Conventions: CLAUDE.md — skill anatomy, hard conventions, the stance table,
  and "Corrections to the upstream source"

[do]
1. Read the plan entry for your file and CLAUDE.md in full.
2. Adapt from the upstream source. Verify every API you name against the
   official documentation and correct what is wrong. Do not copy code verbatim —
   the upstream has shipped defects that do not compile on Compose Multiplatform
   targets. Reserve verbatim for tables and prose.
3. Write the file.
4. Run the acceptance checks from the plan and keep the raw output.
5. Commit with a repo-conventional message.

[forbidden]
- Editing any file other than the one you own. Escalate instead.
- Placeholders: TBD, TODO, "similar to the above".
- A markdown .md link to anything outside this skill. Cross-skill references are
  prose ("see the compose-di skill"), never links. External http(s) links are fine.

[report — all three, or this task is rejected]
worker_done --outcome succeeded --files-modified "<your file>"
Body:
  1. Each acceptance check: the command and its raw output. Not a summary.
  2. Every library fact you wrote: a source URL and the date you checked it.
     Version pins carry a "// verify latest" comment.
  3. The entries in CLAUDE.md's "Corrections to the upstream source" that apply
     to your file, and how you handled each. If none apply, say "none apply"
     and name the section you checked.
If you did not finish, use --outcome failed. Do not describe failure in prose
under a succeeded outcome.
SPEC
)" --json
```
````

- [ ] **Step 4: Append the per-file reviewer and the evidence gate**

````markdown
### Per-file reviewer

A second terminal in the **same worktree** as the author, at the author's tier or
above. No write access.

```bash
orca terminal create --worktree name:wt-<worker> --command "claude --model <tier>" --json
orca orchestration worker-start --task <review_task_id> --terminal <handle> --json
```

```bash
orca orchestration task-create --task-title "review <owned file>" --spec "$(cat <<'SPEC'
[role] Independent review of one file. You did not write it.

[input]
- Plan: <absolute path>
- The file: <path>
- The author's report: <the three items, verbatim>
- Upstream source: /tmp/compose_skill_check/references/<file>.md, or "none"

[check]
1. Do the author's three report items actually hold? Re-run one acceptance check
   yourself and compare.
2. Do the plan's expected counts for domain terms hold in this file?
3. Does every .md link resolve inside this skill?
4. Any placeholders?
5. Any upstream defect from CLAUDE.md's corrections list reproduced here?
6. Any stance violation against CLAUDE.md's stance table?

[forbidden]
- Editing the file. Findings only.
- Style notes: wording, table alignment, heading polish.

[report]
Pass: worker_done --outcome succeeded, body's first line "PASS".
Findings: first line "FINDINGS", then one entry each:
"severity(Critical|Important|Minor) / file#section / what is wrong / how to fix".
SPEC
)" --json
```

### Evidence gate

When `worker_done` arrives, the coordinator checks the body before accepting.

| Check | Passing condition |
|---|---|
| Acceptance-check output | present, raw, one block per check the plan listed |
| Sources | a URL and a date for every library fact |
| Upstream corrections | each applicable entry named with its handling, or an explicit "none apply" |
| File scope | `--files-modified` names only the owned file |

Any miss is a rejection:

```bash
orca orchestration send --to dispatch:<dispatch_id> --subject "evidence missing" \
  --body "Re-report with all three items. This task is not accepted without them." --json
```

The three items exist because Markdown has no compiler. A grep passes against a
file that is structurally correct and factually wrong, so the only leverage left
is making the agent that had the source open declare what it did with it.

Retries go **one tier up**. The same model with the same prompt returns the same
answer. A second failure is an escalation.

### Waiting

```bash
orca orchestration check --wait --types worker_done,escalation,question --timeout-ms 900000 --json
orca orchestration check --ack <delivery_id> --wait --types worker_done,escalation,question --timeout-ms 900000 --json
```

Handle every message in a delivery before acknowledging it. A timeout or
`{count:0}` is a checkpoint, not a failure — do not kill or restart workers.
````

- [ ] **Step 5: Verify**

```bash
f=.claude/skills/start-orchestration-session/SKILL.md
grep -c '^## ' $f
grep -q 'refs/heads/x' $f && echo "OK branch naming rationale"
grep -q 'one tier up' $f && echo "OK retry tier rule"
grep -q 'none apply' $f && echo "OK corrections self-report"
grep -rn '/Users/' $f
grep -n 'TBD\|TODO\|FIXME' $f
orca orchestration worker-start --help 2>&1 | grep -q -- '--terminal' && echo "OK worker-start --terminal"
orca orchestration task-create --help 2>&1 | grep -q -- '--deps' && echo "OK task-create --deps"
orca terminal create --help 2>&1 | grep -q -- '--command' && echo "OK terminal create --command"
orca worktree create --help 2>&1 | grep -q -- '--base-branch' && echo "OK worktree create --base-branch"
orca orchestration send --help 2>&1 | grep -q -- '--to' && echo "OK send --to"
orca orchestration check --help 2>&1 | grep -q -- '--ack' && echo "OK check --ack"
```

Expected: `7` sections and nine `OK` lines — three greps over the prose and six
`--help` checks, one per `orca` command this section introduces. The `/Users/`
grep must be silent; the placeholder grep legitimately matches the `[forbidden]`
blocks that quote `TBD` and `TODO`, and nothing else.

- [ ] **Step 6: Commit**

```bash
git add .claude/skills/start-orchestration-session/SKILL.md
git commit -m "feat(skills): add the implementation stage and the evidence gate"
```

---

### Task 7: `start-orchestration-session` — integration, delivery, escalation

**Files:**
- Modify: `.claude/skills/start-orchestration-session/SKILL.md` (append `## 5. Integration and final review`, `## 6. Delivery`, `## 7. Escalation`, `## Checking progress`)

**Interfaces:**
- Consumes: Task 6's child branches and evidence contract; the CLI `python3 scripts/check_skill.py --all` from Task 3
- Produces: the finished skill document. After this task it is functionally complete; Task 8 only wires it into `CLAUDE.md`.

- [ ] **Step 1: Append integration**

````markdown
## 5. Integration and final review

Once every implementation worker has reported and passed the evidence gate:

```bash
orca worktree create --name wt-integrate --repo path:<this checkout path> \
  --base-branch <skill>-skill --json
orca terminal create --worktree name:wt-integrate --command "claude --model sonnet" --json
orca orchestration worker-start --task <integrate_task_id> --terminal <handle> --json
```

### integrator task spec

```bash
orca orchestration task-create --task-title "integrate <skill>" --spec "$(cat <<'SPEC'
[role] Merge the child branches and make the repository consistent.

[do]
1. Merge in this order: <skill>-skill-router first, then every
   <skill>-skill-ref-<topic> branch.
2. On a merge conflict, STOP and escalate. Do not resolve it. One worker owned
   each file, so a conflict means the plan's file split was wrong, and patching
   it here destroys the only signal that says so.
3. Run: python3 scripts/check_skill.py --all
4. Checks 7 and 8 fail until the repository is updated. Make those edits:
   - README.md: add the skill to the Skills table, remove its domain from the
     Roadmap paragraph
   - .claude/skills/start-default-session/SKILL.md: mark the skill shipped in the
     Coverage table with the upstream references it consumed, and update the
     consumed/excluded/remaining counts in the sentence above it
5. Re-run: python3 scripts/check_skill.py --all — it must exit 0.
6. Commit.

[report]
worker_done --outcome succeeded --files-modified "<files>"
Body: the full output of the final check_skill.py --all run, and the list of
branches merged.
SPEC
)" --json
```

### Final reviewer

A separate terminal in the same worktree, Opus in every profile. No write access.

```bash
orca terminal create --worktree name:wt-integrate --command "claude --model opus" --json
orca orchestration worker-start --task <review_task_id> --terminal <handle> --json
```

```bash
orca orchestration task-create --task-title "final review <skill>" --spec "$(cat <<'SPEC'
[role] Review the whole skill after integration. You wrote none of it.

[input]
- Spec: <absolute path>
- Plan: <absolute path>
- Diff: git diff <skill>-skill...HEAD

[check — these are the things no per-file reviewer could see]
1. Does every SKILL.md inline pointer match what its reference file actually
   says? Router-first ordering means the pointers were written before the
   content. This is the only place that mismatch is visible.
2. Duplicated material across reference files — the authors could not see each
   other.
3. Stance violations, against CLAUDE.md's per-skill stance table.
4. Changes outside the plan's file assignments.
5. Requirements in the spec that no file delivers.

[forbidden]
- Editing anything. Findings only.
- Style notes.

[report]
Pass: worker_done --outcome succeeded, body's first line "PASS".
Findings: first line "FINDINGS", then one entry each:
"severity(Critical|Important|Minor) / file#section / what is wrong / how to fix".
SPEC
)" --json
```

Relay findings to the integrator, who fixes them; then review again. **Cap: 2.**
The reviewer never edits, because a worker that reviews its own fix approves it.
````

- [ ] **Step 2: Append delivery and G2**

````markdown
## 6. Delivery

In the main checkout, on `<skill>-skill`:

```bash
git merge --no-ff <skill>-skill-integrate
python3 scripts/check_skill.py --all
```

The integration branch exists because git will not check out `<skill>-skill` in
two worktrees at once, and `<skill>-skill` is the PR branch this repository's
conventions require.

### G2 — final report

Never skipped, not even in `auto` mode. Report:

- files changed (`git status --short` and `git diff --stat main...HEAD`)
- the full `check_skill.py --all` output
- final review findings and their disposition: resolved, deferred, or disputed
- spec and plan paths
- child branch names
- anything the pipeline escalated and how it was settled

Then, **after human approval only**:

```bash
git push -u origin <skill>-skill
gh pr create --title "<skill> skill" --body "<summary>"
gh pr merge --merge --delete-branch
```

### Cleanup

**Child worktrees stay after the report.** The human may want the intermediate
history, and a follow-up request continues from there. Archive them only when
asked.
````

- [ ] **Step 3: Append escalation and progress**

````markdown
## 7. Escalation

| Condition | Action |
|---|---|
| Any of the three report items missing | Reject; require a re-report on the same dispatch |
| `check_skill.py` reports FAIL | Reject; return the output verbatim |
| A file outside the assignment was modified | Reject |
| Third rejection in any review loop | Call the human |
| Merge conflict | Call the human immediately — the plan's file split was wrong |
| Worker failed | One retry, one tier up |
| Same task failed three times | Orca circuit-breaks it; report and stop |
| `worker-start` failed | Read the receipt's `stage` and `effects`, retry once with `--retry-of`. Never loop |
| A skill's stance is genuinely unclear | Call the human. Stances are editorial decisions, not derivations |

## Checking progress

```bash
orca orchestration task-list --brief --json
orca orchestration dispatch-show --task <task_id> --json
orca orchestration worker-read --dispatch <dispatch_id> --limit 50 --json
```
````

- [ ] **Step 4: Verify the finished document**

```bash
f=.claude/skills/start-orchestration-session/SKILL.md
grep -c '^## ' $f
grep -q 'Do not resolve it' $f && echo "OK conflict escalation"
grep -q 'check_skill.py --all' $f && echo "OK checker wired in"
grep -q 'after human approval only' $f && echo "OK push gate"
grep -n 'TBD\|TODO\|FIXME' $f
grep -rn '/Users/' $f
orca orchestration worker-read --help >/dev/null 2>&1 && echo "OK worker-read"
orca orchestration dispatch-show --help >/dev/null 2>&1 && echo "OK dispatch-show"
```

Expected: `11` sections — When not to use this, Vocabulary, 0 Preconditions, 1 Intake, 2 Create the Run, 3 Planning, 4 Implementation, 5 Integration and final review, 6 Delivery, 7 Escalation, Checking progress — plus five `OK` lines. As in Task 5, the placeholder grep legitimately matches the
forbidden-word lists the document quotes — confirm every hit is one of those. A
different section count means a section is missing; find it and add it.

- [ ] **Step 5: Commit**

```bash
git add .claude/skills/start-orchestration-session/SKILL.md
git commit -m "feat(skills): add integration, delivery, and escalation stages"
```

---

### Task 8: `CLAUDE.md` routing and the acceptance-check convention

**Files:**
- Modify: `CLAUDE.md` (the "Workflow for a new skill" section and its "Acceptance checks are greps" subsection)

**Interfaces:**
- Consumes: `start-default-session` (Task 1), `start-orchestration-session` (Tasks 4–7), `scripts/check_skill.py` (Tasks 2–3)
- Produces: nothing (final task)

- [ ] **Step 1: Add entry-point routing**

In `CLAUDE.md`, directly under the `## Workflow for a new skill` heading and
before the numbered list, insert:

```markdown
> **Two session entry points.** For orientation, picking the next domain, or
> explaining the project: `start-default-session`. To run one **approved** spec
> through the multi-agent pipeline — plan, plan review, parallel per-file
> authoring, per-file review, integration, final review:
> `start-orchestration-session`. Automation begins after the spec is approved,
> never before; step 1 below is not skippable either way. Design of record:
> `docs/superpowers/specs/2026-08-05-orchestration-session-pipeline-design.md`.
```

- [ ] **Step 2: Revise the acceptance-check convention**

Replace the `### Acceptance checks are greps` heading and its opening paragraph
with:

````markdown
### Acceptance checks: structure by script, content by grep

The deliverable is Markdown, so a task's "tests" split in two.

**Structure is judged by `scripts/check_skill.py`** — frontmatter `name` against
the directory, the `Use when` description prefix, the four required markers
occurring exactly once each, no Quick Routing, every relative link resolving
inside the same skill, no placeholders, and repo-level consistency with the
README Skills table and the `start-default-session` Coverage table.

```bash
python3 scripts/check_skill.py <skill-name>   # one skill
python3 scripts/check_skill.py --all          # every skill plus repo consistency
```

Two of those checks cannot be written as inline greps at all. A single
`grep -c 'HARD-GATE\|## Checklist\|Red Flags — STOP'` counts lines matching *any*
of the three and cannot distinguish "one of each" from "three of one". And link
resolution as a grep requires listing each skill's in-skill filenames by hand,
which goes stale the moment a reference is added.

**Content expectations stay greps**, because their expected values differ per
file and no script can judge them. Every task states the command and the expected
count, and confirms them before committing:

```bash
head -1 <file>                                   # exact H1
grep -ic '<banned term>' <file>                  # expect 0  (e.g. mvvm, hilt)
```

Expected counts are per file, not global: `compose-navigation` says "Hilt is
Android-only and is out of scope for this library" on purpose, and that file's
expected count is 1, not 0.
````

- [ ] **Step 3: Verify repository-wide consistency**

```bash
for d in start-default-session start-orchestration-session; do
  n=$(grep -m1 '^name: ' .claude/skills/$d/SKILL.md | sed 's/^name: //')
  [ "$n" = "$d" ] && echo "OK: $d" || echo "FAIL: $d has name=$n"
done
grep -rn "start-session" --include="*.md" . | grep -v "start-default-session" | grep -v "start-orchestration-session"
grep -q 'start-orchestration-session' CLAUDE.md && echo "OK: CLAUDE.md routing"
grep -q 'check_skill.py' CLAUDE.md && echo "OK: CLAUDE.md checker convention"
grep -c 'Acceptance checks are greps' CLAUDE.md
python3 -m unittest discover -s tests -q
python3 scripts/check_skill.py --all
echo "exit=$?"
git status --short
```

Expected: both `OK: <name>` lines; **no output** from the `start-session` grep;
both `CLAUDE.md` `OK` lines; `0` for the old heading; `OK` from unittest;
`54 passed, 0 failed` and `exit=0` from the checker; a clean or expected
`git status`.

- [ ] **Step 4: Commit**

```bash
git add CLAUDE.md
git commit -m "docs: route the two session entry points and split acceptance checks"
```

- [ ] **Step 5: Report to the user**

Report:

- the three artifacts and what each does
- that the pipeline has **not been run** — no `run-create`, `task-create`, or
  `worker-start` was executed by this plan, by constraint
- the two things to watch on the first real run: how many `SKILL.md`
  pointer/content mismatches the final reviewer reports (more than a couple means
  invert to references-first), and whether per-file parallelism was worth its
  coordination overhead for that skill's reference count
- whether to open the PR

---

## Verification strategy

`scripts/check_skill.py` is code and is built test-first: 20 `unittest` cases plus
the six merged skills as a regression corpus. Everything else is Markdown, so its
tests are shell assertions.

| Check | Method | Why |
|---|---|---|
| Checker correctness | `python3 -m unittest discover -s tests` | It gates every future skill; a wrong checker is worse than none |
| Checker realism | `python3 scripts/check_skill.py --all` on the six merged skills | Synthetic fixtures can encode the same misunderstanding twice |
| Skill loadability | frontmatter `name` against the directory name | A mismatch means the skill never loads |
| Placeholder absence | `grep -n 'TBD\|TODO\|FIXME'` | The signature failure of a rushed document |
| CLI commands exist | every `orca` command in the document, checked with `--help` | Orca's syntax moves between releases; a dead command stalls the first real run |
| Stale references | `grep -rn "start-session"` excluding the two new names | Detects an incomplete rename |
| Public-repo hygiene | `grep -rn '/Users/'` in shipped files | Local absolute paths must not ship |

**Not verified here:** the pipeline itself. `run-create`, `task-create`,
`worker-start`, `gate-create`, and `terminal create` all create state, and the
first real run belongs to a real skill, not to this plan.
