#!/usr/bin/env python3
"""Structural checks for the skill folders in this repository.

Usage:
    python3 scripts/check_skill.py <skill-name> [<skill-name> ...]
    python3 scripts/check_skill.py --all

Convention: standard library only. Repository root is resolved as
Path(__file__).resolve().parents[1].

Router (SKILL.md) conventions enforced, in addition to name, description,
links and placeholders:
- markers `<non-negotiables>`, `</non-negotiables>`, `## Checklist`,
  `## Core Rules`, `## Red Flags` occur exactly once; the old `<HARD-GATE>`,
  `</HARD-GATE>` and `Red Flags — STOP` occur zero times;
- at most ROUTER_MAX_BYTES bytes (UTF-8, whole file, frontmatter included);
- every `*.md` file under references/ is linked from a `→ When ` pointer line;
- every line that links a reference (`references/` or `./references/`) starts
  with `→ When `;
- the `## Red Flags` section carries the header `| Smell | Do instead | Why |`;
- no all-caps word outside code and link targets, except ALLOWED_CAPS;
- no link inside the `<non-negotiables>` block;
- no line wider than MAX_PROSE_WIDTH characters, except frontmatter, fenced
  code, table rows and `→ When ` pointer lines;
- every `###` block under `## Core Rules` has at most MAX_RULE_BODY_LINES
  non-blank lines, not counting its heading and its pointer line;
- the `## Checklist` section contains CHECKLIST_READ_STEP exactly once;
- no `<non-negotiables>` bullet starts with a GATE_FORBIDDEN_OPENERS word;
- every `Non-negotiable N.` cell in the Red Flags section names a gate that
  exists (1 <= N <= the number of `<non-negotiables>` bullets).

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

MARKERS = ("<non-negotiables>", "</non-negotiables>", "## Checklist", "## Core Rules", "## Red Flags")
OLD_MARKERS = ("<HARD-GATE>", "</HARD-GATE>", "Red Flags — STOP")
ROUTER_MAX_BYTES = 10240
MAX_PROSE_WIDTH = 100
MAX_RULE_BODY_LINES = 3
CHECKLIST_READ_STEP = "Before writing or reviewing code from a rule, open the reference its pointer names."
GATE_FORBIDDEN_OPENERS = ("Never", "Do not", "Don't", "Avoid")
POINTER_PREFIX = "→ When "
RED_FLAGS_HEADER = "| Smell | Do instead | Why |"
BULLET_RE = re.compile(r"^[-*+][ \t]+")
LEADING_EMPHASIS_RE = re.compile(r"^(?:\*\*|__|\*|_)+")
RED_FLAG_REF_RE = re.compile(r"Non-negotiable (\d+)\.")
# Real acronyms only. Extending this is a one-line change with a test.
ALLOWED_CAPS = frozenset({
    "AAR", "API", "CMP", "CPU", "DAO", "DI", "DSL", "DTO", "HTTP", "IO", "JS", "JSON", "JVM",
    "KMP", "KSP", "MVI", "SQL", "SSE", "TOML", "UI", "URI", "URL", "XML",
})
# Words that shout instead of naming an acronym. A guard test keeps every one of
# them out of ALLOWED_CAPS, so the allowlist cannot be used to whitelist shouting.
SHOUT_WORDS = frozenset({
    "NEVER", "NOT", "ONLY", "MUST", "ALWAYS", "ONE", "ONCE", "STOP", "AND", "REQUIRE",
    "DO", "DONT", "NO",
})
REFERENCE_LINK_PREFIXES = ("](references/", "](./references/")
PLACEHOLDERS = ("TBD", "TODO", "FIXME", "similar to the above")
LINK_RE = re.compile(r"\]\(([^)]+)\)")
FRONTMATTER_RE = re.compile(r"\A---\n(.*?)\n---", re.S)
FRONTMATTER_KEY_RE = re.compile(r"([A-Za-z0-9_-]+):\s*(.*)$")
FENCE_RE = re.compile(r"^[ \t]*```.*?^[ \t]*```[^\n]*$", re.S | re.M)
INLINE_CODE_RE = re.compile(r"`[^`\n]*`")
LINK_TARGET_RE = re.compile(r"\]\([^)]*\)")
CAPS_RE = re.compile(r"\b[A-Z][A-Z0-9]+\b")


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


def prose_text(text: str) -> str:
    """Text with frontmatter, fenced blocks, inline code and link targets removed."""
    text = FRONTMATTER_RE.sub("", text, count=1)
    text = FENCE_RE.sub("", text)
    text = INLINE_CODE_RE.sub("", text)
    return LINK_TARGET_RE.sub("]", text)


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
    old = {marker: text.count(marker) for marker in OLD_MARKERS if text.count(marker)}
    detail = "; ".join(
        [f"{m}={c}" for m, c in wrong.items()] + [f"old {m}={c}" for m, c in old.items()]
    )
    return Result(
        "required markers occur exactly once, old markers never",
        not wrong and not old,
        detail or "all present once, no old markers",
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


def check_router_budget(skill_dir: Path) -> Result:
    size = len((skill_dir / "SKILL.md").read_bytes())
    return Result(
        f"SKILL.md at most {ROUTER_MAX_BYTES} bytes",
        size <= ROUTER_MAX_BYTES,
        f"{size} bytes (limit {ROUTER_MAX_BYTES})",
    )


def _pointer_lines(text: str) -> list:
    return [line for line in text.splitlines() if line.lstrip().startswith(POINTER_PREFIX)]


def check_reachability(skill_dir: Path) -> Result:
    references = skill_dir / "references"
    linked = set()
    for line in _pointer_lines(_router_text(skill_dir)):
        for target in LINK_RE.findall(line):
            head = target.split("#", 1)[0].strip()
            if head:
                linked.add((skill_dir / head).resolve())
    files = sorted(f for f in references.glob("*.md") if f.is_file())
    orphans = [f.name for f in files if f.resolve() not in linked]
    return Result(
        f"every reference is linked from a '{POINTER_PREFIX.strip()}' pointer",
        not orphans,
        "unreachable: " + ", ".join(orphans) if orphans else f"{len(files)} reachable",
    )


def check_pointer_form(skill_dir: Path) -> Result:
    bad = [
        f"line {number}"
        for number, line in enumerate(_router_text(skill_dir).splitlines(), 1)
        if any(prefix in line for prefix in REFERENCE_LINK_PREFIXES)
        and not line.lstrip().startswith(POINTER_PREFIX)
    ]
    return Result(
        f"every reference link sits on a '{POINTER_PREFIX.strip()}' line",
        not bad,
        "; ".join(bad) or "all pointer lines well-formed",
    )


def check_red_flags_header(skill_dir: Path) -> Result:
    text = _router_text(skill_dir)
    found = "## Red Flags" in text
    ok = found and RED_FLAGS_HEADER in _section(text, "## Red Flags")
    return Result(
        "Red Flags table has the Smell | Do instead | Why header",
        ok,
        RED_FLAGS_HEADER if ok else f"missing {RED_FLAGS_HEADER!r} after '## Red Flags'",
    )


def check_emphasis(skill_dir: Path) -> Result:
    offenders = []
    for word in CAPS_RE.findall(prose_text(_router_text(skill_dir))):
        if word not in ALLOWED_CAPS and word not in offenders:
            offenders.append(word)
    return Result(
        "no all-caps words outside code (acronym allowlist)",
        not offenders,
        ", ".join(offenders) or "none",
    )


def check_gate_links(skill_dir: Path) -> Result:
    text = _router_text(skill_dir)
    _before, _open, rest = text.partition("<non-negotiables>")
    block, _close, _after = rest.partition("</non-negotiables>")
    count = block.count("](")
    return Result(
        "no links inside <non-negotiables>",
        count == 0,
        f"{count} link(s)",
    )


def _numbered_lines(text: str) -> list:
    """(number, line, exempt_from_width) for every line of the router.

    Frontmatter lines and fenced-code lines, fences included, are exempt.
    """
    lines = text.splitlines()
    out = []
    in_front = bool(lines) and lines[0] == "---"
    in_fence = False
    for number, line in enumerate(lines, 1):
        if in_front:
            out.append((number, line, True))
            if number > 1 and line == "---":
                in_front = False
            continue
        if line.lstrip().startswith("```"):
            out.append((number, line, True))
            in_fence = not in_fence
            continue
        out.append((number, line, in_fence))
    return out


def _section(text: str, heading: str) -> str:
    """Body of an h2 section, up to the next h2 or the end of the file."""
    _before, found, rest = text.partition(heading)
    if not found:
        return ""
    match = re.search(r"^## ", rest, re.M)
    return rest[: match.start()] if match else rest


def check_line_width(skill_dir: Path) -> Result:
    wide = []
    for number, line, exempt in _numbered_lines(_router_text(skill_dir)):
        stripped = line.lstrip()
        if exempt or stripped.startswith("|") or stripped.startswith(POINTER_PREFIX):
            continue
        if len(line) > MAX_PROSE_WIDTH:
            wide.append(f"line {number} ({len(line)})")
    return Result(
        f"prose lines at most {MAX_PROSE_WIDTH} characters",
        not wide,
        "; ".join(wide) or "all within width",
    )


def check_rule_bodies(skill_dir: Path) -> Result:
    blocks = []
    heading = None
    for line in _section(_router_text(skill_dir), "## Core Rules").splitlines():
        if line.startswith("### "):
            heading = line[4:].strip()
            blocks.append([heading, 0])
        elif heading is not None and line.strip() and not line.lstrip().startswith(POINTER_PREFIX):
            blocks[-1][1] += 1
    long = [f"{name!r} ({count})" for name, count in blocks if count > MAX_RULE_BODY_LINES]
    return Result(
        f"Core Rule bodies at most {MAX_RULE_BODY_LINES} lines",
        not long,
        "; ".join(long) or f"{len(blocks)} rule(s) within limit",
    )


def check_checklist_step(skill_dir: Path) -> Result:
    count = _section(_router_text(skill_dir), "## Checklist").count(CHECKLIST_READ_STEP)
    return Result(
        "Checklist contains the read-the-reference step once",
        count == 1,
        f"{count} occurrence(s) of {CHECKLIST_READ_STEP!r}",
    )


def check_gate_openers(skill_dir: Path) -> Result:
    _before, _open, rest = _router_text(skill_dir).partition("<non-negotiables>")
    block, _close, _after = rest.partition("</non-negotiables>")
    opener_re = re.compile(
        r"^(?:" + "|".join(re.escape(o) for o in GATE_FORBIDDEN_OPENERS) + r")(?![A-Za-z0-9])"
    )
    bad = []
    for line in block.splitlines():
        # Read bullets the way _gate_count does: an indented line is a
        # wrapped continuation of the gate above, not a new gate.
        stripped = line
        marker = BULLET_RE.match(stripped)
        if not marker:
            continue
        # Emphasis (`**Never**`, `_Avoid_`) and a typographic apostrophe
        # ("Don’t") must not slip an opener past the check.
        bullet = LEADING_EMPHASIS_RE.sub("", stripped[marker.end():])
        bullet = bullet.replace("\u2019", "'")
        match = opener_re.match(bullet)
        if match:
            bad.append(f"{match.group(0)!r}: {bullet[:40]}")
    return Result(
        "no non-negotiable opens with a prohibition",
        not bad,
        "; ".join(bad) or "all open with what to do",
    )


def _gate_count(text: str) -> int:
    _before, _open, rest = text.partition("<non-negotiables>")
    block, _close, _after = rest.partition("</non-negotiables>")
    return sum(1 for line in block.splitlines() if BULLET_RE.match(line))


def check_red_flag_refs(skill_dir: Path) -> Result:
    text = _router_text(skill_dir)
    gates = _gate_count(text)
    numbers, malformed = [], []
    for line in _section(text, "## Red Flags").splitlines():
        if not line.lstrip().startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        why = cells[-1]
        if "non-negotiable" not in why.lower():
            continue
        # Any other spelling ("Non-negotiables 1.", "Non-negotiable 1 and 3.")
        # would escape the range check, so it is rejected, not skipped.
        match = RED_FLAG_REF_RE.fullmatch(why)
        if match:
            numbers.append(int(match.group(1)))
        else:
            malformed.append(repr(why))
    bad = [str(n) for n in numbers if not 1 <= n <= gates]
    problems = []
    if bad:
        problems.append(f"out of range 1..{gates}: {', '.join(bad)}")
    if malformed:
        problems.append(f"not in the form 'Non-negotiable N.': {', '.join(malformed)}")
    return Result(
        "Red Flags 'Non-negotiable N.' cells name an existing gate",
        not problems,
        "; ".join(problems) or f"{len(numbers)} reference(s) within 1..{gates}",
    )


def run_skill(skill_dir: Path) -> list:
    return [
        check_name(skill_dir),
        check_description(skill_dir),
        check_markers(skill_dir),
        check_no_quick_routing(skill_dir),
        check_links(skill_dir),
        check_placeholders(skill_dir),
        check_router_budget(skill_dir),
        check_reachability(skill_dir),
        check_pointer_form(skill_dir),
        check_red_flags_header(skill_dir),
        check_emphasis(skill_dir),
        check_gate_links(skill_dir),
        check_line_width(skill_dir),
        check_rule_bodies(skill_dir),
        check_checklist_step(skill_dir),
        check_gate_openers(skill_dir),
        check_red_flag_refs(skill_dir),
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
