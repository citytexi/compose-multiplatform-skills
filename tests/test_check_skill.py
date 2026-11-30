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


README_FIXTURE = """\
# compose-multiplatform-skills

## Skills

| Skill | Purpose |
|---|---|
| [compose-async](skills/compose-async/SKILL.md) | Coroutines and Flow |

## Roadmap

Additional domains will be added as separate skills: unbuilt, UI, animation.
"""

COVERAGE_FIXTURE = """\
| Domain | Skill | Upstream references |
|---|---|---|
| Async | `compose-async` ✅ | coroutines-flow |
| Unbuilt | not built | room-database |
"""


class RepoCheckTest(unittest.TestCase):
    def test_listed_skill_passes_both_readme_checks(self):
        results = check_skill.check_readme("compose-async", README_FIXTURE)
        self.assertEqual(len(results), 2)
        self.assertTrue(all(r.ok for r in results))

    def test_unlisted_skill_fails_the_table_check(self):
        listed, _roadmap = check_skill.check_readme("compose-unbuilt", README_FIXTURE)
        self.assertFalse(listed.ok)

    def test_skill_still_named_in_the_roadmap_fails(self):
        _listed, roadmap = check_skill.check_readme("compose-unbuilt", README_FIXTURE)
        self.assertFalse(roadmap.ok)

    def test_coverage_table_hit_passes(self):
        self.assertTrue(check_skill.check_coverage("compose-async", COVERAGE_FIXTURE).ok)

    def test_coverage_table_row_without_the_check_mark_fails(self):
        self.assertFalse(check_skill.check_coverage("compose-unbuilt", COVERAGE_FIXTURE).ok)

    def test_a_section_after_roadmap_does_not_leak_into_it(self):
        readme = README_FIXTURE + "\n## Contributing\n\nRun the async suite first.\n"
        _listed, roadmap = check_skill.check_readme("compose-async", readme)
        self.assertTrue(roadmap.ok)

    def test_missing_roadmap_section_fails_instead_of_passing_vacuously(self):
        # Deleting the section leaves nothing to search. Passing on an empty
        # haystack would convert this gate into a permanent no-op.
        readme = README_FIXTURE.split("## Roadmap")[0]
        _listed, roadmap = check_skill.check_readme("compose-async", readme)
        self.assertFalse(roadmap.ok)
        self.assertIn("## Roadmap", roadmap.detail)

    def test_roadmap_match_is_case_insensitive(self):
        readme = README_FIXTURE.replace("unbuilt, UI, animation", "DI, UI, animation")
        _listed, roadmap = check_skill.check_readme("compose-di", readme)
        self.assertFalse(roadmap.ok)


class CorpusTest(unittest.TestCase):
    """The seven merged skills are the regression corpus. --all must be green."""

    def test_every_merged_skill_passes_every_check(self):
        self.assertEqual(check_skill.main(["--all"]), 0)


if __name__ == "__main__":
    unittest.main()
