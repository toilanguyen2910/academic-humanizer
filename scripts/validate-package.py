#!/usr/bin/env python3
"""Validate academic-humanizer manifests, SKILL.md budget, links, and pattern parity."""

from __future__ import annotations

import ast
import importlib.util
import json
import re
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MAX_SKILL_WORDS = 3500

# Modules that may legitimately be imported inside skills/ (third-party, optional).
_ALLOWED_THIRD_PARTY_BY_SKILL: dict[str, set[str]] = {
    "skills/diagram-design": {"playwright"},
}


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


def _check_stdlib_only(root: Path, errors: list[str]) -> None:
    """Every script outside the allowlist must import stdlib only.

    AGENTS.md states this rule; nothing enforced it, which is how Playwright ended up in
    a package advertised as zero-dependency.
    """
    stdlib = set(sys.stdlib_module_names)
    for py in sorted(root.rglob("*.py")):
        rel = py.relative_to(root).as_posix()
        if rel.startswith("tests/"):
            continue
        allowed = set()
        for prefix, mods in _ALLOWED_THIRD_PARTY_BY_SKILL.items():
            if rel.startswith(prefix):
                allowed |= mods
        # validate-package.py itself needs no imports of its own to be checked.
        if rel == "scripts/validate-package.py":
            continue
        try:
            tree = ast.parse(py.read_text(encoding="utf-8"))
        except SyntaxError as exc:
            errors.append(f"Syntax error in {rel}: {exc}")
            continue
        for node in ast.walk(tree):
            mods: list[str] = []
            if isinstance(node, ast.Import):
                mods = [a.name.split(".")[0] for a in node.names]
            elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                mods = [node.module.split(".")[0]]
            for mod in mods:
                if mod and mod not in stdlib and mod not in allowed:
                    errors.append(
                        f"Non-stdlib import '{mod}' in {rel}:{node.lineno} — "
                        f"declare it or allowlist it per-skill."
                    )


def _check_cli_flag_drift(root: Path, docs: dict[str, str], errors: list[str]) -> None:
    """Every `--flag` mentioned in docs must exist in the parser it documents."""
    script = root / "scripts" / "stylometry_audit.py"
    text = _read_text(script, errors)
    if not text:
        return
    declared = set(re.findall(r'add_argument\(\s*"(--[a-z0-9-]+)"', text))
    # Flags that belong to the package installer, not to this script.
    external = {"--agent", "--skill", "--global", "--full-depth", "--list", "--yes"}
    for doc_name, doc in docs.items():
        for flag in set(re.findall(r"--[a-z][a-z0-9-]+", doc)):
            if flag in external:
                continue
            if flag not in declared:
                errors.append(f"{doc_name} documents {flag}, which stylometry_audit.py does not define.")


def _check_openai_manifest(root: Path, skill_desc: str, errors: list[str]) -> None:
    """agents/openai.yaml is a distribution channel and was never compared to anything."""
    path = root / "agents" / "openai.yaml"
    if not path.exists():
        return
    raw = _read_text(path, errors)
    short = re.search(r'(?m)^\s*short_description:\s*"?(.+?)"?\s*$', raw)
    if not short:
        errors.append("agents/openai.yaml must declare short_description.")
        return
    value = short.group(1).strip()
    first = skill_desc.split(".")[0].strip()
    if not (first.startswith(value[:40]) or value[:40] in first):
        errors.append(
            "agents/openai.yaml short_description must agree with the SKILL.md description: "
            f"{value[:60]!r}"
        )
    if not re.search(r"(?m)^\s*license:", raw):
        errors.append("agents/openai.yaml should declare the licence.")


def _check_doc_links(root: Path, skill: str, readme: str, errors: list[str]) -> None:
    for doc_name, doc in (("SKILL.md", skill), ("README.md", readme)):
        for link in set(re.findall(r"\]\(([^)#][^)]*?)\)", doc)):
            if link.startswith(("http://", "https://", "mailto:")):
                continue
            target = (root / link).resolve()
            if not target.exists():
                errors.append(f"Broken link in {doc_name}: {link}")


def _check_pattern_parity(root: Path, errors: list[str]) -> None:
    """The catalogue, the code, and the README must partition the same pattern set.

    Previously only headings were checked, so 15 of the 26 English patterns could be
    documented but unimplemented while every gate stayed green.
    """
    patterns_doc = _read_text(root / "references" / "humanizer-patterns.md", errors)
    readme = _read_text(root / "README.md", errors)
    engine = _read_text(root / "scripts" / "stylometry_audit.py", errors)
    if not patterns_doc or not engine:
        return

    documented = {
        k: v.strip() for k, v in re.findall(r"(?m)^### ((?:V?[0-9]+[ab]?))\. (.+?)\r?$", patterns_doc)
    }
    readme_patterns = {
        k: v.strip() for k, v in re.findall(r"(?m)^\| (V?[0-9]+[ab]?) \| \*\*(.+?)\*\*", readme)
    }
    # Parse the rule tuple instead of scraping lines: entries take three source
    # layouts (id on its own line, id+category inline, id+category+scope inline).
    implemented = set(
        re.findall(r'\(\s*"((?:V?[0-9]+[ab]?))"\s*,\s*"[A-Z]', engine)
    ) | set(re.findall(r'^\s+"((?:V?[0-9]+[ab]?))",\s*$', engine, flags=re.MULTILINE))
    manual = re.search(r"MANUAL_REVIEW_IDS: tuple\[str, \.\.\.\] = \(((?:.|[\r\n])*?)\n\)", engine)
    manual_ids = set(re.findall(r'"([0-9]+)"', manual.group(1))) if manual else set()

    # A split id such as V13a/V13b is implemented as two entries while the catalogue
    # documents one parent heading (§V13). Normalise both sides before comparing.
    def normalise(ids: set[str]) -> set[str]:
        # Use a slicing cut rather than a lookbehind: a lookbehind plus `$` behaves
        # inconsistently across re versions and silently failed to strip the suffix.
        out: set[str] = set()
        for i in ids:
            if len(i) > 2 and i[0] == "V" and i[-1] in "ab" and i[1:-1].isdigit():
                out.add(i[:-1])
            else:
                out.add(i)
        return out
    implemented_n = normalise(implemented)
    manual_n = normalise(manual_ids)

    if not implemented:
        errors.append("Could not parse IMPLEMENTED tell ids from scripts/stylometry_audit.py.")
        return
    if not manual:
        errors.append("Could not parse MANUAL_REVIEW_IDS from scripts/stylometry_audit.py.")
        return

    doc_ids = set(documented)
    doc_n = normalise(doc_ids)

    def _fmt(ids: set[str]) -> str:
        return ", ".join(sorted(ids, key=lambda s: (s[:1] == "V", int(re.sub(r"\D", "", s) or 0), s)))

    missing_from_impl = doc_n - implemented_n - manual_n
    # A rule may declare itself an engine-enforced input rule rather than a prose tell.
    input_rule_declared = "input-normalisation rule enforced by the engine" in patterns_doc
    if missing_from_impl:
        unresolved = {
            i for i in missing_from_impl
            if not (input_rule_declared and f"### {i}." in patterns_doc and "NFC" in patterns_doc)
        }
        if unresolved:
            errors.append(
                "Patterns documented but neither implemented nor listed in MANUAL_REVIEW_IDS: "
                + _fmt(unresolved)
            )
    orphan_impl = implemented_n - doc_n
    if orphan_impl:
        errors.append(
            "Patterns implemented in code but undocumented: " + _fmt(orphan_impl)
        )
    if implemented_n & manual_n:
        errors.append(
            "A pattern cannot be both implemented and manual-review-only: "
            + _fmt(implemented_n & manual_n)
        )
    if readme_patterns != documented:
        diffs = [
            f"{k}: README={readme_patterns.get(k)!r} vs patterns={documented.get(k)!r}"
            for k in sorted(set(readme_patterns) | set(documented))
            if readme_patterns.get(k) != documented.get(k)
        ]
        errors.append("README.md pattern table mismatch: " + "; ".join(diffs))


def _check_range_strings(root: Path, errors: list[str]) -> None:
    """Any `§V1–§Vn` claim must match the highest VI id the catalogue actually defines."""
    patterns_doc = _read_text(root / "references" / "humanizer-patterns.md", errors)
    vi_ids = [int(k) for k in re.findall(r"(?m)^### V([0-9]+)[ab]?\. ", patterns_doc)]
    if not vi_ids:
        return
    top = max(vi_ids)
    for rel in (
        "references/humanizer-patterns.md",
        "references/turnitin-calibration.md",
        "AGENTS.md",
        "SKILL.md",
        "README.md",
    ):
        path = root / rel
        if not path.exists():
            continue
        body = _read_text(path, errors)
        for m in re.finditer(r"§V1[–-]§V([0-9]+)\b", body):
            if int(m.group(1)) != top:
                errors.append(
                    f"{rel} claims §V1–§V{m.group(1)} but the catalogue defines §V1–§V{top}."
                )


def _check_architecture_diagram(root: Path, errors: list[str]) -> None:
    """docs/architecture.svg must be derivable from docs/architecture.html.

    The two files carry the same diagram. Maintaining both by hand let the SVG drift
    two major versions behind, so the SVG is generated and checked here instead.
    """
    html_path = root / "docs" / "architecture.html"
    svg_path = root / "docs" / "architecture.svg"
    if not html_path.exists() or not svg_path.exists():
        errors.append("docs/architecture.html and docs/architecture.svg must both exist.")
        return

    try:
        spec = importlib.util.spec_from_file_location(
            "build_architecture_diagram",
            root / "scripts" / "build-architecture-diagram.py",
        )
        if spec is None or spec.loader is None:
            errors.append("Cannot load scripts/build-architecture-diagram.py.")
            return
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
    except Exception as exc:  # noqa: BLE001 - report any load failure as a validation error
        errors.append(f"Cannot load the diagram builder: {exc}")
        return

    expected = module.build_svg(html_path.read_text(encoding="utf-8"))
    actual = svg_path.read_text(encoding="utf-8")
    collapse = lambda s: re.sub(r"\s+", " ", s).strip()  # noqa: E731
    if collapse(expected) != collapse(actual):
        errors.append(
            "docs/architecture.svg is stale relative to docs/architecture.html — "
            "run python scripts/build-architecture-diagram.py"
        )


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
    plugin = _load_json(root / ".claude-plugin" / "plugin.json", errors)
    marketplace = _load_json(root / ".claude-plugin" / "marketplace.json", errors)
    cursor_plugin = _load_json(root / ".cursor-plugin" / "plugin.json", errors)
    pkg = _load_json(root / "package.json", errors)
    pyproject_raw = _read_text(root / "pyproject.toml", errors)
    py_ver = ""
    if pyproject_raw:
        try:
            py_ver = str(tomllib.loads(pyproject_raw).get("project", {}).get("version", ""))
        except tomllib.TOMLDecodeError as exc:
            errors.append(f"Invalid TOML in pyproject.toml: {exc}")
    openai = _read_text(root / "agents" / "openai.yaml", errors)
    if not skill:
        return errors

    fm_match = re.match(r"\A---\r?\n(.*?)\r?\n---\r?\n", skill, re.DOTALL)
    if not fm_match:
        errors.append("SKILL.md must begin with valid YAML frontmatter.")
        return errors
    yaml_meta = fm_match.group(1)

    for bad_key in ("compatibility:", "allowed-tools:"):
        if re.search(rf"(?m)^{re.escape(bad_key)}", yaml_meta):
            errors.append(f"Remove unsupported YAML field '{bad_key[:-1]}' from SKILL.md.")

    ver_match = re.search(r'(?m)^\s+version:\s*["\']?([0-9]+\.[0-9]+\.[0-9]+)["\']?\s*$', yaml_meta)
    ch_match = re.search(r"(?m)^## ([0-9]+\.[0-9]+\.[0-9]+)\r?$", changelog)
    versions = {
        ver_match.group(1) if ver_match else "",
        ch_match.group(1) if ch_match else "",
        str(plugin.get("version", "")),
        str(cursor_plugin.get("version", "")),
        str(pkg.get("version", "")),
        py_ver,
    }
    if "" in versions or len(versions) != 1:
        errors.append(
            f"Version mismatch across SKILL.md/CHANGELOG/manifests/package.json/pyproject.toml: {sorted(versions)}"
        )

    if plugin.get("skills") != ["./", "./skills/diagram-design"]:
        errors.append("Set .claude-plugin/plugin.json 'skills' to ['./', './skills/diagram-design'].")
    if "skills" in cursor_plugin:
        errors.append("Omit 'skills' from .cursor-plugin/plugin.json.")

    desc_match = re.search(r"(?m)^description: \|\r?\n((?:  .*\r?\n)+)", yaml_meta + "\n")
    skill_desc = ""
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

    _check_doc_links(root, skill, readme, errors)
    _check_pattern_parity(root, errors)
    _check_range_strings(root, errors)
    _check_openai_manifest(root, skill_desc, errors)
    _check_stdlib_only(root, errors)
    _check_architecture_diagram(root, errors)
    _check_cli_flag_drift(
        root,
        {"SKILL.md": skill, "README.md": readme},
        errors,
    )

    for required in (
        "pyproject.toml",
        ".github/workflows/ci.yml",
        "tests/fixtures/vi_human_sample.md",
        "tests/fixtures/golden_essay.md",
    ):
        if not (root / required).exists():
            errors.append(f"Missing required file: {required}")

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
