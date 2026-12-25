from __future__ import annotations

import json
import re
import shutil
import sys
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent.parent / "scripts"
REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SCRIPTS_DIR))

import importlib.util

_SPEC = importlib.util.spec_from_file_location(
    "validate_package", SCRIPTS_DIR / "validate-package.py"
)
assert _SPEC and _SPEC.loader
vp = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(vp)  # type: ignore[union-attr]


def _clone_minimal_repo(dest: Path) -> Path:
    dest.mkdir(parents=True, exist_ok=True)
    for item in (
        "SKILL.md",
        "README.md",
        "CHANGELOG.md",
        "AGENTS.md",
        "NOTICE",
        "LICENSE",
        "package.json",
        "pyproject.toml",
        "references",
        "scripts",
        "skills",
        "docs",
        ".claude-plugin",
        ".cursor-plugin",
        "agents",
    ):
        src = REPO_ROOT / item
        dst = dest / item
        if src.is_dir():
            shutil.copytree(src, dst)
        else:
            shutil.copy2(src, dst)
    return dest


def test_real_repo_passes_validation() -> None:
    assert vp.validate_repo(REPO_ROOT) == []


def test_version_mismatch_fails(tmp_path: Path) -> None:
    repo = _clone_minimal_repo(tmp_path / "repo")
    cursor_path = repo / ".cursor-plugin" / "plugin.json"
    data = json.loads(cursor_path.read_text(encoding="utf-8"))
    data["version"] = "0.9.0"
    cursor_path.write_text(json.dumps(data), encoding="utf-8")

    errors = vp.validate_repo(repo)
    assert any("version" in err.lower() for err in errors)


def test_broken_reference_link_fails(tmp_path: Path) -> None:
    repo = _clone_minimal_repo(tmp_path / "repo")
    skill_path = repo / "SKILL.md"
    skill_path.write_text(
        skill_path.read_text(encoding="utf-8")
        + "\nSee [the missing reference](references/nonexistent.md).\n",
        encoding="utf-8",
    )
    errors = vp.validate_repo(repo)
    assert any("references/nonexistent.md" in err for err in errors)


def test_undocumented_pattern_implementation_fails(tmp_path: Path) -> None:
    """A tell in the code but not in the catalogue must break the build."""
    repo = _clone_minimal_repo(tmp_path / "repo")
    engine = repo / "scripts" / "stylometry_audit.py"
    engine.write_text(
        engine.read_text(encoding="utf-8").replace(
            '    (\n        "3",\n        "Sayings that sound deep",',
            '    (\n        "99",\n        "Sayings that sound deep",',
            1,
        ),
        encoding="utf-8",
    )
    errors = vp.validate_repo(repo)
    assert any("99" in err for err in errors)


def test_stale_vi_range_string_fails(tmp_path: Path) -> None:
    repo = _clone_minimal_repo(tmp_path / "repo")
    agents = repo / "AGENTS.md"
    agents.write_text(
        re.sub(r"§V1–§V\d+", "§V1–§V8", agents.read_text(encoding="utf-8")),
        encoding="utf-8",
    )
    errors = vp.validate_repo(repo)
    assert any("§V1–§V8" in err for err in errors)


def test_third_party_import_outside_allowlist_fails(tmp_path: Path) -> None:
    repo = _clone_minimal_repo(tmp_path / "repo")
    stray = repo / "scripts" / "stray.py"
    stray.write_text("import requests\n", encoding="utf-8")
    errors = vp.validate_repo(repo)
    assert any("requests" in err for err in errors)


def test_stale_architecture_svg_fails(tmp_path: Path) -> None:
    """The generated SVG must match the HTML it is derived from.

    The two files drifted two major versions apart when maintained by hand, so the
    validator now recomputes the SVG and fails when it is stale.
    """
    repo = _clone_minimal_repo(tmp_path / "repo")
    svg_path = repo / "docs" / "architecture.svg"
    svg_path.write_text(
        re.sub(r"v\d+\.\d+\.\d+", "v9.9.9", svg_path.read_text(encoding="utf-8")),
        encoding="utf-8",
    )
    errors = vp.validate_repo(repo)
    assert any("architecture.svg is stale" in err for err in errors)


def test_in_sync_architecture_svg_passes(tmp_path: Path) -> None:
    repo = _clone_minimal_repo(tmp_path / "repo")
    errors = vp.validate_repo(repo)
    assert not any("architecture" in err.lower() for err in errors)


def test_undocumented_cli_flag_fails(tmp_path: Path) -> None:
    repo = _clone_minimal_repo(tmp_path / "repo")
    readme = repo / "README.md"
    readme.write_text(
        readme.read_text(encoding="utf-8") + "\n`--nonexistent-flag`\n", encoding="utf-8"
    )
    errors = vp.validate_repo(repo)
    assert any("--nonexistent-flag" in err for err in errors)


def test_word_budget_exceeded_fails(tmp_path: Path) -> None:
    repo = _clone_minimal_repo(tmp_path / "repo")
    skill_path = repo / "SKILL.md"
    skill_path.write_text(
        skill_path.read_text(encoding="utf-8") + (" word" * 3600),
        encoding="utf-8",
    )
    errors = vp.validate_repo(repo)
    assert any("3,500" in err or "words" in err.lower() for err in errors)


def test_unsupported_yaml_field_fails(tmp_path: Path) -> None:
    repo = _clone_minimal_repo(tmp_path / "repo")
    skill_path = repo / "SKILL.md"
    text = skill_path.read_text(encoding="utf-8").replace(
        "license: MIT", "license: MIT\nallowed-tools: Bash", 1
    )
    skill_path.write_text(text, encoding="utf-8")
    errors = vp.validate_repo(repo)
    assert any("allowed-tools" in err for err in errors)


def test_pyproject_version_mismatch_fails(tmp_path: Path) -> None:
    repo = _clone_minimal_repo(tmp_path / "repo")
    py_path = repo / "pyproject.toml"
    py_path.write_text(
        re.sub(r'version = "[0-9.]+"', 'version = "0.1.0"', py_path.read_text(encoding="utf-8"), count=1),
        encoding="utf-8",
    )
    errors = vp.validate_repo(repo)
    assert any("version" in err.lower() for err in errors)
