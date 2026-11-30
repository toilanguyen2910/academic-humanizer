from __future__ import annotations

import json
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
        "package.json",
        "references",
        "scripts",
        "skills",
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
        skill_path.read_text(encoding="utf-8") + "\nSee references/nonexistent.md.\n",
        encoding="utf-8",
    )
    errors = vp.validate_repo(repo)
    assert any("references/nonexistent.md" in err for err in errors)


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
