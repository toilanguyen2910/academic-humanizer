#!/usr/bin/env python3
"""Validate academic-humanizer manifests, SKILL.md budget, links, and pattern parity."""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MAX_SKILL_WORDS = 3500


def _read_text(path: Path, errors: list[str]) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except OSError as exc:
        errors.append(f"Cannot read {path}: {exc}")
        return ""


def _load_json(path: Path, errors: list[str]) -> dict:
    raw = _read_text(path, errors)
    if not raw:
        return {}
    try:
        return json.loads(raw)
    except json.JSONDecodeError as exc:
        errors.append(f"Invalid JSON in {path.name}: {exc}")
        return {}


def validate_repo(root: Path = ROOT) -> list[str]:
    """Return a list of validation errors for the skill repository."""
    errors: list[str] = []
    skill_path = root / "SKILL.md"
    skill_files = {p.relative_to(root) for p in root.rglob("SKILL.md")}
    expected_skills = {Path("SKILL.md"), Path("skills/diagram-design/SKILL.md")}
    if skill_path.is_symlink() or skill_files != expected_skills:
        errors.append(f"Expected SKILL.md files {sorted(map(str, expected_skills))}; found {sorted(map(str, skill_files))}")
    if not (root / "skills" / "diagram-design" / "assets" / "template-motion.html").exists():
        errors.append("Missing skills/diagram-design/assets/template-motion.html required by diagram-design self_check.py.")

    skill = _read_text(skill_path, errors)
    readme = _read_text(root / "README.md", errors)
    changelog = _read_text(root / "CHANGELOG.md", errors)
    patterns_doc = _read_text(root / "references" / "humanizer-patterns.md", errors)
    plugin = _load_json(root / ".claude-plugin" / "plugin.json", errors)
    marketplace = _load_json(root / ".claude-plugin" / "marketplace.json", errors)
    cursor_plugin = _load_json(root / ".cursor-plugin" / "plugin.json", errors)
    pkg = _load_json(root / "package.json", errors)
    if not skill:
        return errors

    fm_match = re.match(r"\A---\r?\n(.*?)\r?\n---\r?\n", skill, re.DOTALL)
    if not fm_match:
        errors.append("SKILL.md must begin with valid YAML frontmatter.")
        return errors
    yaml_meta = fm_match.group(1)

    for bad_key in ("version:", "compatibility:", "allowed-tools:"):
        if re.search(rf"(?m)^{re.escape(bad_key)}", yaml_meta):
            errors.append(f"Remove unsupported YAML field '{bad_key[:-1]}' from SKILL.md.")

    ver_match = re.search(r'(?m)^\s+version:\s*["\']?([0-9]+\.[0-9]+\.[0-9]+)["\']?\s*$', yaml_meta)
    ch_match = re.search(r"(?m)^## ([0-9]+\.[0-9]+\.[0-9]+)\r?$", changelog)
    versions = {
        ver_match.group(1) if ver_match else "",
        ch_match.group(1) if ch_match else "",
        str(plugin.get("version", "")),
        str(cursor_plugin.get("version", "")),
    }
    if "" in versions or len(versions) != 1:
        errors.append(f"Version mismatch across SKILL.md/CHANGELOG/manifests: {sorted(versions)}")

    if plugin.get("skills") != ["./", "./skills/diagram-design"]:
        errors.append("Set .claude-plugin/plugin.json 'skills' to ['./', './skills/diagram-design'].")
    if "skills" in cursor_plugin:
        errors.append("Omit 'skills' from .cursor-plugin/plugin.json.")
    if "version" in pkg:
        errors.append("Omit 'version' from package.json (pi installs from git).")

    desc_match = re.search(r"(?m)^description: \|\r?\n((?:  .*\r?\n)+)", yaml_meta + "\n")
    if not desc_match:
        errors.append("Write SKILL.md description as a multi-line indented block (description: |).")
    else:
        skill_desc = " ".join(desc_match.group(1).split())
        manifest_descs = {
            str(plugin.get("description", "")),
            str(cursor_plugin.get("description", "")),
            str(pkg.get("description", "")),
            *(str(p.get("description", "")) for p in marketplace.get("plugins", [])),
        }
        if len(manifest_descs) != 1 or not skill_desc.startswith(next(iter(manifest_descs))):
            errors.append(f"Manifest descriptions must match first sentence of SKILL.md: {sorted(manifest_descs)}")

    word_count = len(skill.split())
    if word_count > MAX_SKILL_WORDS:
        errors.append(f"SKILL.md has {word_count} words; limit is {MAX_SKILL_WORDS:,} words.")

    for rel_path in sorted(set(re.findall(r"(?:references/[A-Za-z0-9._-]+|scripts/[A-Za-z0-9._-]+|skills/[A-Za-z0-9._/-]+)", skill))):
        if not (root / rel_path).exists():
            errors.append(f"Broken file reference in SKILL.md: {rel_path}")

    doc_patterns = {
        k: v.strip() for k, v in re.findall(r"(?m)^### (V?[0-9]+)\. (.+?)\r?$", patterns_doc)
    }
    expected_ids = [str(i) for i in range(1, 27)] + [f"V{i}" for i in range(1, 16)]
    if sorted(doc_patterns) != sorted(expected_ids):
        errors.append(f"Expected patterns 1..26 and V1..V15 in references/humanizer-patterns.md; got {sorted(doc_patterns)}")

    readme_patterns = {
        k: v.strip() for k, v in re.findall(r"(?m)^\| (V?[0-9]+) \| \*\*(.+?)\*\*", readme)
    }
    if readme_patterns != doc_patterns:
        diffs = [
            f"{k}: README={readme_patterns.get(k)!r} vs patterns={doc_patterns.get(k)!r}"
            for k in sorted(set(readme_patterns) | set(doc_patterns))
            if readme_patterns.get(k) != doc_patterns.get(k)
        ]
        errors.append("README.md pattern table mismatch: " + "; ".join(diffs))

    return errors


def main() -> int:
    errors = validate_repo(ROOT)
    if errors:
        for err in errors:
            print(f"ERROR: {err}", file=sys.stderr)
        return 1
    word_count = len((ROOT / "SKILL.md").read_text(encoding="utf-8").split())
    print(f"academic-humanizer package valid (SKILL.md: {word_count} words)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
