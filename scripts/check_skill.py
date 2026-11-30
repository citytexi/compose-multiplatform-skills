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

import argparse
import re
import sys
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


# Stops at the next h2 so a section added below Roadmap cannot leak into it.
ROADMAP_RE = re.compile(r"^## Roadmap\s*$(.*?)(?=^## |\Z)", re.S | re.M)


def check_readme(name: str, readme_text: str) -> list:
    """The skill is in the Skills table and its domain has left the Roadmap."""
    linked = f"](skills/{name}/SKILL.md)" in readme_text
    domain = name[len("compose-"):] if name.startswith("compose-") else name
    roadmap_match = ROADMAP_RE.search(readme_text)
    if roadmap_match is None:
        # An absent section would leave an empty haystack, which no domain name
        # can match — the check would pass unconditionally and a README edit
        # would silently turn a gate into a no-op. Absence is a failure.
        roadmap_result = Result(
            f"README Roadmap no longer names {domain}",
            False,
            f"no '## Roadmap' section in {rel(README)} — the check cannot run",
        )
    else:
        # Case-insensitive: a domain is commonly capitalized in prose ("DI",
        # "UI"), and missing it here would pass a skill whose Roadmap entry was
        # never removed.
        still_listed = (
            re.search(rf"\b{re.escape(domain)}\b", roadmap_match.group(1), re.I) is not None
        )
        roadmap_result = Result(
            f"README Roadmap no longer names {domain}", not still_listed, "## Roadmap section"
        )
    return [
        Result(f"README Skills table lists {name}", linked, "](skills/<name>/SKILL.md)"),
        roadmap_result,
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
