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

<non-negotiables>
- Do the thing, because skipping it breaks the build.
</non-negotiables>

## Checklist

Create a todo for each item and complete them in order:

1. Before writing or reviewing code from a rule, open the reference its pointer names.

## Core Rules

### Rule one

Do the rule, because it matters.
→ When doing X, read [references/topic.md](references/topic.md) — the detail.

## Red Flags

| Smell | Do instead | Why |
|---|---|---|
| Bad thing | Good thing | It breaks |
"""

POINTER = "→ When doing X, read [references/topic.md](references/topic.md) — the detail."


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

    def test_all_markers_present_once_passes(self):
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
        ).replace("## Red Flags", "## Checklist")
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

    def test_run_skill_returns_seventeen_results(self):
        d = make_skill(self.root, "compose-thing", GOOD_SKILL.format(name="compose-thing"))
        self.assertEqual(len(check_skill.run_skill(d)), 17)

    def test_good_skill_passes_every_check(self):
        d = make_skill(self.root, "compose-thing", GOOD_SKILL.format(name="compose-thing"))
        self.assertEqual([r for r in check_skill.run_skill(d) if not r.ok], [])

    def test_old_hard_gate_marker_fails(self):
        bad = (
            GOOD_SKILL.format(name="compose-thing")
            .replace("<non-negotiables>", "<HARD-GATE>")
            .replace("</non-negotiables>", "</HARD-GATE>")
        )
        d = make_skill(self.root, "compose-thing", bad)
        self.assertFalse(check_skill.check_markers(d).ok)

    def test_old_red_flags_stop_heading_fails(self):
        bad = GOOD_SKILL.format(name="compose-thing").replace(
            "## Red Flags", "## Red Flags — STOP"
        )
        d = make_skill(self.root, "compose-thing", bad)
        result = check_skill.check_markers(d)
        self.assertFalse(result.ok)
        self.assertIn("Red Flags — STOP", result.detail)

    def _padded_bytes(self, total_bytes: int) -> str:
        md = GOOD_SKILL.format(name="compose-thing")
        return md + "\n" * (total_bytes - len(md.encode("utf-8")))

    def test_router_at_byte_budget_passes(self):
        md = self._padded_bytes(10240)
        self.assertEqual(len(md.encode("utf-8")), 10240)
        d = make_skill(self.root, "compose-thing", md)
        self.assertTrue(check_skill.check_router_budget(d).ok)

    def test_router_over_byte_budget_fails(self):
        md = self._padded_bytes(10241)
        self.assertEqual(len(md.encode("utf-8")), 10241)
        d = make_skill(self.root, "compose-thing", md)
        result = check_skill.check_router_budget(d)
        self.assertFalse(result.ok)
        self.assertIn("10241", result.detail)
        self.assertIn("10240", result.detail)

    def test_router_padded_by_joining_lines_still_fails_on_bytes(self):
        # The pilot failure mode: few physical lines, many bytes. Reflowing
        # cannot change the byte count, so the budget still catches it.
        md = GOOD_SKILL.format(name="compose-thing")
        md += "word " * ((10241 - len(md.encode("utf-8"))) // 5 + 1) + "\n"
        self.assertLess(len(md.splitlines()), 40)
        self.assertGreater(len(md.encode("utf-8")), 10240)
        d = make_skill(self.root, "compose-thing", md)
        self.assertFalse(check_skill.check_router_budget(d).ok)

    def test_byte_budget_counts_utf8_bytes_not_characters(self):
        md = GOOD_SKILL.format(name="compose-thing")
        # "→" is 3 bytes in UTF-8: fewer than 10240 characters, more than 10240 bytes.
        md += "→" * ((10241 - len(md.encode("utf-8"))) // 3 + 1)
        self.assertLessEqual(len(md), 10240)
        d = make_skill(self.root, "compose-thing", md)
        self.assertFalse(check_skill.check_router_budget(d).ok)

    def test_unreachable_reference_fails(self):
        d = make_skill(
            self.root,
            "compose-thing",
            GOOD_SKILL.format(name="compose-thing"),
            references={"topic.md": "# Topic\n", "orphan.md": "# Orphan\n"},
        )
        result = check_skill.check_reachability(d)
        self.assertFalse(result.ok)
        self.assertIn("orphan.md", result.detail)

    def test_reference_linked_only_from_checklist_is_unreachable(self):
        md = (
            GOOD_SKILL.format(name="compose-thing")
            .replace(POINTER + "\n", "")
            .replace(
                "1. " + check_skill.CHECKLIST_READ_STEP,
                "1. Read [references/topic.md](references/topic.md).",
            )
        )
        d = make_skill(self.root, "compose-thing", md)
        self.assertFalse(check_skill.check_reachability(d).ok)

    def test_ds_store_under_references_does_not_fail_reachability(self):
        d = make_skill(self.root, "compose-thing", GOOD_SKILL.format(name="compose-thing"))
        (d / "references" / ".DS_Store").write_bytes(b"\x00\x00\x00\x01Bud1")
        result = check_skill.check_reachability(d)
        self.assertTrue(result.ok, result.detail)
        self.assertIn("1 reachable", result.detail)

    def test_dot_slash_reference_pointer_passes(self):
        md = GOOD_SKILL.format(name="compose-thing").replace(
            "](references/topic.md)", "](./references/topic.md)"
        )
        d = make_skill(self.root, "compose-thing", md)
        self.assertTrue(check_skill.check_reachability(d).ok)
        self.assertTrue(check_skill.check_pointer_form(d).ok)

    def test_dot_slash_reference_link_off_a_pointer_line_fails(self):
        md = GOOD_SKILL.format(name="compose-thing") + "\nSee [x](./references/topic.md).\n"
        d = make_skill(self.root, "compose-thing", md)
        self.assertFalse(check_skill.check_pointer_form(d).ok)

    def test_pointer_without_when_prefix_fails(self):
        bad = GOOD_SKILL.format(name="compose-thing").replace(
            "→ When doing X, read", "→ the detail:"
        )
        d = make_skill(self.root, "compose-thing", bad)
        self.assertFalse(check_skill.check_pointer_form(d).ok)

    def test_link_on_continuation_line_fails(self):
        bad = GOOD_SKILL.format(name="compose-thing").replace(
            "→ When doing X, read [references/topic.md]",
            "→ When doing X, read\n[references/topic.md]",
        )
        d = make_skill(self.root, "compose-thing", bad)
        self.assertFalse(check_skill.check_pointer_form(d).ok)

    def test_two_links_on_one_pointer_line_pass(self):
        md = GOOD_SKILL.format(name="compose-thing").replace(
            POINTER,
            "→ When doing X, read [references/topic.md](references/topic.md) and "
            "[references/other.md](references/other.md) — the detail.",
        )
        d = make_skill(
            self.root,
            "compose-thing",
            md,
            references={"topic.md": "# Topic\n", "other.md": "# Other\n"},
        )
        self.assertTrue(check_skill.check_reachability(d).ok)
        self.assertTrue(check_skill.check_pointer_form(d).ok)

    def test_old_red_flags_header_fails(self):
        bad = GOOD_SKILL.format(name="compose-thing").replace(
            "| Smell | Do instead | Why |", "| Smell | Fix |"
        )
        d = make_skill(self.root, "compose-thing", bad)
        self.assertFalse(check_skill.check_red_flags_header(d).ok)

    def test_red_flags_header_above_the_section_does_not_count(self):
        md = (
            GOOD_SKILL.format(name="compose-thing")
            .replace("| Smell | Do instead | Why |", "| Smell | Fix |")
            .replace("## Checklist", "| Smell | Do instead | Why |\n\n## Checklist")
        )
        d = make_skill(self.root, "compose-thing", md)
        self.assertFalse(check_skill.check_red_flags_header(d).ok)

    def test_red_flags_header_only_in_a_later_section_fails(self):
        md = (
            GOOD_SKILL.format(name="compose-thing")
            .replace("| Smell | Do instead | Why |", "| Smell | Fix |")
            + "\n## Appendix\n\n| Smell | Do instead | Why |\n"
        )
        d = make_skill(self.root, "compose-thing", md)
        self.assertFalse(check_skill.check_red_flags_header(d).ok)

    # --- Red Flags non-negotiable references ---

    def _with_red_flag_why(self, why: str, name: str = "compose-thing") -> Path:
        md = GOOD_SKILL.format(name=name).replace("| Bad thing | Good thing | It breaks |",
                                                  f"| Bad thing | Good thing | {why} |")
        return make_skill(self.root, name, md)

    def test_red_flag_reference_to_an_existing_gate_passes(self):
        d = self._with_red_flag_why("Non-negotiable 1.")
        self.assertTrue(check_skill.check_red_flag_refs(d).ok)

    def test_red_flag_reference_to_gate_zero_fails(self):
        result = check_skill.check_red_flag_refs(self._with_red_flag_why("Non-negotiable 0."))
        self.assertFalse(result.ok)
        self.assertIn("0", result.detail)

    def test_red_flag_reference_past_the_last_gate_fails(self):
        # GOOD_SKILL has one gate, so 2 is gates + 1.
        result = check_skill.check_red_flag_refs(self._with_red_flag_why("Non-negotiable 2."))
        self.assertFalse(result.ok)
        self.assertIn("2", result.detail)

    def test_red_flag_reference_in_another_form_fails(self):
        # Only the exact `Non-negotiable N.` form is range-checked, so any other
        # spelling would slip past silently; reject it instead.
        for number, why in enumerate(("Non-negotiable 1 and 2.", "Non-negotiables 1.",
                                      "Non-negotiable 1", "non-negotiable 1.")):
            with self.subTest(why=why):
                result = check_skill.check_red_flag_refs(
                    self._with_red_flag_why(why, f"compose-thing{number}")
                )
                self.assertFalse(result.ok)

    def test_free_text_why_mentioning_a_gate_in_prose_passes(self):
        d = self._with_red_flag_why("It breaks the build the gate protects.")
        self.assertTrue(check_skill.check_red_flag_refs(d).ok)

    def _with_core_rule_line(self, line: str) -> Path:
        md = GOOD_SKILL.format(name="compose-thing").replace(
            "Do the rule, because it matters.", f"Do the rule, because it matters. {line}"
        )
        return make_skill(self.root, "compose-thing", md)

    def test_shouted_word_fails(self):
        result = check_skill.check_emphasis(self._with_core_rule_line("NEVER do that."))
        self.assertFalse(result.ok)
        self.assertIn("NEVER", result.detail)

    def test_unlisted_shout_fails(self):
        result = check_skill.check_emphasis(self._with_core_rule_line("Use it ONLY here."))
        self.assertFalse(result.ok)
        self.assertIn("ONLY", result.detail)

    def test_allowed_acronym_passes(self):
        d = self._with_core_rule_line("Use the DAO and MVI over JVM.")
        self.assertTrue(check_skill.check_emphasis(d).ok)

    def test_enum_name_in_backticks_passes(self):
        d = self._with_core_rule_line("Handle `REFRESH` and `APPEND`.")
        self.assertTrue(check_skill.check_emphasis(d).ok)

    def test_shout_inside_fenced_block_passes(self):
        d = self._with_core_rule_line("\n\n```\nNEVER\n```\n")
        self.assertTrue(check_skill.check_emphasis(d).ok)

    def test_cpu_is_an_allowed_acronym(self):
        d = self._with_core_rule_line("Move CPU-heavy work to Default.")
        self.assertTrue(check_skill.check_emphasis(d).ok)

    def test_no_shout_word_is_allowlisted(self):
        self.assertTrue(check_skill.SHOUT_WORDS.isdisjoint(check_skill.ALLOWED_CAPS))

    def test_link_inside_non_negotiables_fails(self):
        bad = GOOD_SKILL.format(name="compose-thing").replace(
            "breaks the build.",
            "breaks the build. See [references/topic.md](references/topic.md).",
        )
        d = make_skill(self.root, "compose-thing", bad)
        self.assertFalse(check_skill.check_gate_links(d).ok)

    # --- line width (C2) ---

    def _with_line(self, line: str) -> Path:
        md = GOOD_SKILL.format(name="compose-thing") + "\n" + line + "\n"
        return make_skill(self.root, "compose-thing", md)

    def test_prose_line_at_width_passes(self):
        self.assertTrue(check_skill.check_line_width(self._with_line("a" * 100)).ok)

    def test_prose_line_over_width_fails(self):
        result = check_skill.check_line_width(self._with_line("a" * 101))
        self.assertFalse(result.ok)
        self.assertIn("(101)", result.detail)

    def test_long_table_row_passes(self):
        row = "| " + "x" * 296 + " |"
        self.assertEqual(len(row), 300)
        self.assertTrue(check_skill.check_line_width(self._with_line(row)).ok)

    def test_long_pointer_line_passes(self):
        line = POINTER.replace("the detail.", "the detail, " + "and more " * 20 + ".")
        self.assertGreater(len(line), 100)
        self.assertTrue(check_skill.check_line_width(self._with_line(line)).ok)

    def test_long_fenced_code_line_passes(self):
        d = self._with_line("```kotlin\n" + "val x = 1 // " + "y" * 120 + "\n```")
        self.assertTrue(check_skill.check_line_width(d).ok)

    def test_long_frontmatter_line_passes(self):
        md = GOOD_SKILL.format(name="compose-thing").replace(
            "description: Use when doing the thing this skill covers.",
            "description: Use when doing the thing this skill covers, " + "and more " * 20,
        )
        d = make_skill(self.root, "compose-thing", md)
        self.assertTrue(check_skill.check_line_width(d).ok)

    def test_long_line_after_a_closed_fence_fails(self):
        d = self._with_line("```\ncode\n```\n" + "b" * 101)
        self.assertFalse(check_skill.check_line_width(d).ok)

    # --- Core Rule body length (C3) ---

    def _with_rule_body(self, lines: int) -> Path:
        body = "\n".join(f"Body line {n}, because reasons." for n in range(1, lines + 1))
        md = GOOD_SKILL.format(name="compose-thing").replace(
            "Do the rule, because it matters.", body
        )
        return make_skill(self.root, "compose-thing", md)

    def test_three_line_rule_body_passes(self):
        self.assertTrue(check_skill.check_rule_bodies(self._with_rule_body(3)).ok)

    def test_four_line_rule_body_fails(self):
        result = check_skill.check_rule_bodies(self._with_rule_body(4))
        self.assertFalse(result.ok)
        self.assertIn("Rule one", result.detail)

    def test_blank_lines_and_pointer_do_not_count_toward_rule_body(self):
        md = GOOD_SKILL.format(name="compose-thing").replace(
            "Do the rule, because it matters.",
            "Line one.\n\nLine two.\n\nLine three.\n",
        )
        d = make_skill(self.root, "compose-thing", md)
        self.assertTrue(check_skill.check_rule_bodies(d).ok)

    def test_long_block_outside_core_rules_is_not_a_rule_body(self):
        md = GOOD_SKILL.format(name="compose-thing").replace(
            "## Checklist",
            "### Intro block\n\none\ntwo\nthree\nfour\n\n## Checklist",
        )
        d = make_skill(self.root, "compose-thing", md)
        self.assertTrue(check_skill.check_rule_bodies(d).ok)

    # --- Checklist read step (C6) ---

    def test_checklist_step_with_number_prefix_passes(self):
        d = make_skill(self.root, "compose-thing", GOOD_SKILL.format(name="compose-thing"))
        self.assertTrue(check_skill.check_checklist_step(d).ok)

    def test_missing_checklist_step_fails(self):
        md = GOOD_SKILL.format(name="compose-thing").replace(
            check_skill.CHECKLIST_READ_STEP,
            "Open the reference a rule points at before writing code from it.",
        )
        d = make_skill(self.root, "compose-thing", md)
        self.assertFalse(check_skill.check_checklist_step(d).ok)

    def test_checklist_step_twice_fails(self):
        step = "1. " + check_skill.CHECKLIST_READ_STEP
        md = GOOD_SKILL.format(name="compose-thing").replace(
            step, step + "\n2. " + check_skill.CHECKLIST_READ_STEP
        )
        d = make_skill(self.root, "compose-thing", md)
        self.assertFalse(check_skill.check_checklist_step(d).ok)

    def test_checklist_step_outside_checklist_section_fails(self):
        step = "1. " + check_skill.CHECKLIST_READ_STEP
        md = (
            GOOD_SKILL.format(name="compose-thing")
            .replace(step, "1. Do the work.")
            .replace("Do the rule, because it matters.", check_skill.CHECKLIST_READ_STEP)
        )
        d = make_skill(self.root, "compose-thing", md)
        self.assertFalse(check_skill.check_checklist_step(d).ok)

    # --- non-negotiable openers (C7) ---

    def _with_gate_bullet(self, bullet: str, name: str = "compose-thing") -> Path:
        md = GOOD_SKILL.format(name=name).replace(
            "- Do the thing, because skipping it breaks the build.", bullet
        )
        return make_skill(self.root, name, md)

    def test_gate_bullet_starting_with_use_passes(self):
        d = self._with_gate_bullet("- Use a lifecycle scope, never `GlobalScope`, because it leaks.")
        self.assertTrue(check_skill.check_gate_openers(d).ok)

    def test_gate_bullet_starting_with_never_fails(self):
        result = check_skill.check_gate_openers(
            self._with_gate_bullet("- Never use `GlobalScope`, because it leaks.")
        )
        self.assertFalse(result.ok)
        self.assertIn("Never", result.detail)

    def test_every_forbidden_gate_opener_fails(self):
        for number, opener in enumerate(check_skill.GATE_FORBIDDEN_OPENERS):
            with self.subTest(opener=opener):
                d = self._with_gate_bullet(
                    f"- {opener} use `GlobalScope`, because it leaks.", f"compose-thing{number}"
                )
                self.assertFalse(check_skill.check_gate_openers(d).ok)

    def test_word_that_merely_begins_with_an_opener_passes(self):
        d = self._with_gate_bullet("- Avoidance of leaks needs a lifecycle scope, because of X.")
        self.assertTrue(check_skill.check_gate_openers(d).ok)

    def test_emphasised_or_alternate_bullet_openers_fail(self):
        bullets = (
            "- **Never** use `GlobalScope`, because it leaks.",
            "* Never use `GlobalScope`, because it leaks.",
            "+ _Avoid_ `GlobalScope`, because it leaks.",
            "- __Do not__ use `GlobalScope`, because it leaks.",
            "* *Don't* use `GlobalScope`, because it leaks.",
        )
        for number, bullet in enumerate(bullets):
            with self.subTest(bullet=bullet):
                d = self._with_gate_bullet(bullet, f"compose-thing{number}")
                self.assertFalse(check_skill.check_gate_openers(d).ok)

    def test_action_first_bullet_with_alternate_marker_passes(self):
        for number, marker in enumerate(("*", "+")):
            with self.subTest(marker=marker):
                d = self._with_gate_bullet(
                    f"{marker} **Use** a lifecycle scope, never `GlobalScope`, because it leaks.",
                    f"compose-thing{number}",
                )
                self.assertTrue(check_skill.check_gate_openers(d).ok)

    def test_indented_continuation_is_not_read_as_a_gate_bullet(self):
        # A wrapped gate continues with a two-space indent; a continuation that
        # happens to start with "+ " or "* " is prose, not a new gate, the same
        # way _gate_count reads it.
        d = self._with_gate_bullet(
            "- Use a lifecycle scope, because a leaked job outlives its screen\n"
            "  + Never mind the extra import, it is part of the reason."
        )
        self.assertTrue(check_skill.check_gate_openers(d).ok)

    def test_never_bullet_outside_the_gate_is_not_checked(self):
        md = GOOD_SKILL.format(name="compose-thing") + "\n- Never mind, this is not a gate.\n"
        d = make_skill(self.root, "compose-thing", md)
        self.assertTrue(check_skill.check_gate_openers(d).ok)

    def test_prose_text_strips_code_and_link_targets(self):
        out = check_skill.prose_text("a `NEVER` [x](NEVER.md)\n```\nSTOP\n```")
        self.assertNotIn("NEVER", out)
        self.assertNotIn("STOP", out)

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
