from __future__ import annotations

import sys
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent.parent / "scripts"
FIXTURES_DIR = Path(__file__).resolve().parent / "fixtures"
sys.path.insert(0, str(SCRIPTS_DIR))

import sync_upstream as su  # noqa: E402


def test_parse_upstream_patterns_extracts_version_and_26_patterns() -> None:
    text = (FIXTURES_DIR / "upstream_skill_v4.md").read_text(encoding="utf-8")
    version, patterns = su.parse_upstream_patterns(text)
    assert version == "4.0.0"
    assert len(patterns) == 26
    assert patterns[1] == "Not X but Y"
    assert patterns[26] == "Re-explaining what the reader knows"


def test_diff_patterns_detects_added_removed_and_renamed() -> None:
    local = {1: "Not X but Y", 12: "Overused AI words", 26: "Re-explaining what the reader knows"}
    upstream = {1: "Not X but Y", 12: "Stock AI vocabulary", 27: "New Tell"}
    diff = su.diff_patterns(upstream, local)
    assert diff["added"] == [(27, "New Tell")]
    assert diff["removed"] == [(26, "Re-explaining what the reader knows")]
    assert diff["renamed"] == [(12, "Overused AI words", "Stock AI vocabulary")]
    assert su.diff_patterns(local, local) == {
        "added": [],
        "removed": [],
        "renamed": [],
        "body_changed": [],
    }


def test_body_drift_is_detected_even_when_titles_match() -> None:
    """An upstream rule whose content changed under an unchanged heading must surface."""
    upstream = "### 12. Overused AI words\nEliminate delve, tapestry, and integral.\n"
    local = "### 12. Overused AI words\nEliminate delve and tapestry.\n"
    diff = su.diff_patterns(
        su.parse_upstream_patterns(upstream)[1],
        su.parse_upstream_patterns(local)[1],
        su._extract_bodies(upstream),
        su._extract_bodies(local),
    )
    assert diff["body_changed"], "body drift must be reported"
    assert diff["body_changed"][0][0] == 12


def test_academic_overrides_do_not_count_as_drift() -> None:
    """Local Academic Override bullets are additions, not divergence from upstream."""
    upstream = "### 11. Passive voice\nUse active voice.\n"
    local = (
        "### 11. Passive voice\nUse active voice.\n"
        "- **Academic Override:** Keep passive in Methods.\n"
    )
    diff = su.diff_patterns(
        su.parse_upstream_patterns(upstream)[1],
        su.parse_upstream_patterns(local)[1],
        su._extract_bodies(upstream),
        su._extract_bodies(local),
    )
    assert diff["body_changed"] == []


def test_cli_checks_headings_by_default_and_bodies_on_flag(tmp_path: Path) -> None:
    up = tmp_path / "up.md"
    lo = tmp_path / "lo.md"
    up.write_text("---\nmetadata:\n  version: \"4.0.0\"\n---\n### 1. Not X but Y\nLong upstream body.\n", encoding="utf-8")
    lo.write_text("### 1. Not X but Y\nConcise local summary.\n", encoding="utf-8")
    assert su.main(["--source-file", str(up), "--local-file", str(lo)]) == 0
    assert su.main(["--source-file", str(up), "--local-file", str(lo), "--check-bodies"]) == 1
